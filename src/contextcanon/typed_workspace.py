"""Explicit, disposable I1 workspace activation and recovery.

One receipt, one activation marker, decentralized authored YAML. No discovery,
network, publication or automatic live migration. The authorized repository and
control/store roots are trusted cooperative local filesystem boundaries. The
marker commits the input mode, not a multi-file filesystem transaction.
"""
from __future__ import annotations

from contextlib import contextmanager, nullcontext
from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path, PurePosixPath
import stat
import tempfile
from typing import Iterable

from .compiler import Compiler
from .snapshot_engine import LocalObjectStore, ObjectRef, restore
from .snapshot_packages import (PackageBinding, SnapshotPackageResolver,
                                seal_package_directory, resolve_package, seal_presentation)
from .typed_nodes import NODE_FILE, NodeAuthority, TypedNodeError, convert_legacy
from .typed_projection import render_legacy_source, MARKER
from .version_store import accepted_package_path

SCHEMA = "contextcanon/conversion-receipt/v1"
LEGACY = "CONTEXT.src.md"
RECEIPT = "conversion.json"
ACTIVE = "active.json"
LOCK = "workspace.lock"
RESOURCE_PENDING = "resource-move.pending.json"


def _canonical(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":")) + "\n").encode("utf-8")


def _kind(path: Path, *, directory=False) -> bool:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    if (stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400
            or not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode))):
        raise TypedNodeError(f"Redirected or unexpected workspace path: {path}")
    return True


def _root(path: Path) -> Path:
    if not _kind(path, directory=True):
        raise TypedNodeError(f"Explicit workspace directory required: {path}")
    return path.resolve(strict=True)


def _relative(value: str) -> str:
    if value == ".":
        return value
    if (not isinstance(value, str) or not value or "\\" in value or ":" in value
            or "\0" in value or value.startswith("/")
            or any(p.casefold() in {"", ".", "..", ".git", ".context", "context",
                                    ".contextcanon-handoff"} for p in value.split("/"))
            or PurePosixPath(value).as_posix() != value):
        raise TypedNodeError(f"Invalid authorized Node path: {value!r}")
    return value


def _read(path: Path) -> bytes | None:
    return path.read_bytes() if _kind(path) else None


def _write(path: Path, expected: bytes | None, content: bytes) -> None:
    """Same-directory staged write with exact-byte precondition and no clobber on create."""
    if _read(path) != expected:
        raise TypedNodeError(f"Stale workspace revision: {path}")
    if expected == content:
        return
    fd, name = tempfile.mkstemp(prefix=".cc-stage-", dir=path.parent)
    stage = Path(name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        if stage.read_bytes() != content:
            raise TypedNodeError("Staged workspace file verification failed")
        if _read(path) != expected:
            raise TypedNodeError(f"Stale workspace revision: {path}")
        if expected is not None:
            os.chmod(stage, stat.S_IMODE(path.stat().st_mode))
        if expected is None:
            os.link(stage, path)
        else:
            os.replace(stage, path)
    finally:
        stage.unlink(missing_ok=True)


def _remove(path: Path, expected: bytes) -> None:
    if _read(path) != expected:
        raise TypedNodeError(f"Refusing to remove changed workspace file: {path}")
    path.unlink()


def _bindings(node: NodeAuthority):
    return (*node.parents, *(s for s in node.sources if s.is_pinned), *node.accepted_local)


def _binding(dep) -> PackageBinding:
    return PackageBinding(dep.id, dep.version, dep.normalized_digest, dep.package_digest)


@dataclass(frozen=True)
class NodeReceipt:
    path: str
    node_id: str
    original: ObjectRef
    authority: ObjectRef
    projection: ObjectRef
    warnings: tuple[str, ...]


@dataclass(frozen=True)
class PackageReceipt:
    consumer: str
    binding: PackageBinding
    revision: ObjectRef
    presentation: ObjectRef


@dataclass(frozen=True)
class ConversionReceipt:
    nodes: tuple[NodeReceipt, ...]
    packages: tuple[PackageReceipt, ...]

    def encode(self) -> bytes:
        return _canonical({"schema": SCHEMA, **asdict(self)})

    @classmethod
    def decode(cls, content: bytes) -> ConversionReceipt:
        try:
            raw = json.loads(content)
            if set(raw) != {"schema", "nodes", "packages"} or raw["schema"] != SCHEMA:
                raise ValueError("unsupported receipt schema")
            nodes = tuple(NodeReceipt(_relative(n["path"]), n["node_id"],
                                      ObjectRef(**n["original"]), ObjectRef(**n["authority"]),
                                      ObjectRef(**n["projection"]), tuple(n["warnings"]))
                          for n in raw["nodes"])
            packages = tuple(PackageReceipt(_relative(p["consumer"]),
                                            PackageBinding(**p["binding"]),
                                            ObjectRef(**p["revision"]),
                                            ObjectRef(**p["presentation"]))
                             for p in raw["packages"])
            result = cls(nodes, packages)
            if result.encode() != content:
                raise ValueError("noncanonical or unknown receipt fields")
            if (any(not isinstance(n.node_id, str) or not n.node_id for n in nodes)
                    or any(not isinstance(w, str) for n in nodes for w in n.warnings)):
                raise ValueError("invalid receipt Node identity or warning")
            return result
        except (TypeError, KeyError, AttributeError, ValueError, UnicodeError) as exc:
            raise TypedNodeError(f"Invalid conversion receipt: {exc}") from exc


@dataclass(frozen=True)
class EditReceipt:
    path: str
    previous: ObjectRef
    replacement: ObjectRef
    record: ObjectRef


class TypedWorkspace:
    """I1 opt-in boundary. Callers authorize exact Node paths in a disposable copy.

    Control and object storage are outside the checkout. Scope is explicit on
    every reopen. Never infer a mode from the presence of a YAML file alone.
    A crashed lock is not automatically broken; inspect ownership and recover
    explicitly. External editors do not participate in the advisory lock.
    """

    def __init__(self, repo: Path, control: Path, store: LocalObjectStore,
                 *, node_paths: Iterable[str]):
        self.repo = _root(repo)
        self.control = _root(control)
        self.store = store
        # Only an observation of the last successful durable operation;
        # reconstruct from current inputs after reopen, never an authority.
        self.last_local_invalidation = None
        if (self.control.is_relative_to(self.repo) or self.repo.is_relative_to(self.control)
                or store.root.is_relative_to(self.repo) or self.repo.is_relative_to(store.root)):
            raise TypedNodeError("I1 control/store must be separate from the disposable checkout")
        paths = tuple(_relative(p) for p in node_paths)
        if not paths or len(paths) != len(set(paths)):
            raise TypedNodeError("Explicit unique nonempty Node scope required")
        self.paths = tuple(sorted(paths))
        if len({self._node(p).resolve() for p in self.paths}) != len(self.paths):
            raise TypedNodeError("Aliased authorized Node paths")

    def _node(self, path: str) -> Path:
        if path not in self.paths:
            raise TypedNodeError(f"Node outside authorized scope: {path}")
        current = self.repo
        if not _kind(current, directory=True):
            raise TypedNodeError("Workspace root unavailable")
        for part in PurePosixPath(path).parts:
            current = current / part
            if not _kind(current, directory=True):
                raise TypedNodeError(f"Missing authorized Node directory: {current}")
        return current

    @contextmanager
    def _locked(self, *, recovery=False, write_through=False, transition=None):
        if not _kind(self.control, directory=True):
            raise TypedNodeError("Workspace control directory unavailable")
        lock = self.control / LOCK
        try:
            lock.mkdir()
        except FileExistsError as exc:
            raise TypedNodeError("Workspace is locked; inspect owner/interruption before recovery") from exc
        try:
            if not recovery:
                from .durable_workspace import _pending_guard
                _pending_guard(self.repo, self.control)
            if recovery and write_through:
                raise TypedNodeError("Recovery cannot start a new durable transaction")
            from .durable_transaction import durable_mutation
            with durable_mutation(self, transition=transition) if write_through else nullcontext():
                yield
        finally:
            lock.rmdir()

    def _check_fixture(self):
        # Legacy resolution is authorized only inside this disposable repository.
        # Reject redirects before using its existing parser/package loader.
        def failed(exc):
            raise TypedNodeError(f"Cannot inspect authorized fixture: {exc}") from exc

        for directory, dirs, files in os.walk(self.repo, followlinks=False, onerror=failed):
            root = Path(directory)
            if root == self.repo and ".git" in dirs:
                dirs.remove(".git")
                _kind(root / ".git", directory=True)
            for name in dirs:
                _kind(root / name, directory=True)
            for name in files:
                _kind(root / name)

    def _receipt(self) -> ConversionReceipt:
        content = _read(self.control / RECEIPT)
        if content is None:
            raise TypedNodeError("No prepared conversion receipt")
        if self.store.read(ObjectRef.of(content)) != content:
            raise TypedNodeError("Receipt is not sealed")
        receipt = ConversionReceipt.decode(content)
        if tuple(n.path for n in receipt.nodes) != self.paths:
            raise TypedNodeError("Receipt differs from authorized Node scope")
        if len({n.node_id for n in receipt.nodes}) != len(receipt.nodes):
            raise TypedNodeError("Duplicate Node identity in conversion receipt")
        expected = set()
        for n in receipt.nodes:
            authority = self._initial(n)
            if authority.metadata.id != n.node_id:
                raise TypedNodeError("Receipt Node identity mismatch")
            expected.update((n.path, _binding(d)) for d in _bindings(authority))
        actual = [(p.consumer, p.binding) for p in receipt.packages]
        if len(set(actual)) != len(actual) or set(actual) != expected:
            raise TypedNodeError("Missing, extra or duplicate sealed package registration")
        return receipt

    def _initial(self, entry: NodeReceipt) -> NodeAuthority:
        return NodeAuthority.decode(self.store.read(entry.authority))

    def _original(self, entry: NodeReceipt) -> bytes:
        files = restore(self.store, entry.original)
        if set(files) != {LEGACY}:
            raise TypedNodeError("Unexpected original-source snapshot")
        return files[LEGACY]

    def _marker(self, receipt: ConversionReceipt) -> bytes:
        return _canonical({"receipt": asdict(ObjectRef.of(receipt.encode()))})

    def _active(self, receipt: ConversionReceipt, *, required=True) -> bytes | None:
        actual = _read(self.control / ACTIVE)
        if actual is None and not required:
            return None
        if actual != self._marker(receipt):
            raise TypedNodeError("Workspace is not active or activation receipt differs")
        return actual

    def _resolver(self, receipt: ConversionReceipt) -> SnapshotPackageResolver:
        return SnapshotPackageResolver(self.store, {
            (self._node(p.consumer), p.binding): p.revision for p in receipt.packages
        }, presentations={
            (self._node(p.consumer), p.binding): p.presentation for p in receipt.packages
        })

    def _compile(self, authorities, receipt, *, file_overrides=None):
        resolver = self._resolver(receipt)
        compiler = Compiler(self.repo, node_authorities=authorities, package_resolver=resolver,
                            carrier_tokens=resolver.carrier_tokens, file_overrides=file_overrides)
        return {p: compiler.compile(p) for p in authorities}

    def prepare(self) -> ConversionReceipt:
        """Seal exact inputs, verify typed compilation, persist receipt; no Node writes."""
        with self._locked():
            if _read(self.control / RECEIPT) is not None or _read(self.control / ACTIVE) is not None:
                raise TypedNodeError("Conversion already prepared; use explicit recovery/activation")
            self._check_fixture()
            entries, registrations, authorities = [], [], {}
            for rel in self.paths:
                path = self._node(rel)
                if _read(path / NODE_FILE) is not None:
                    raise TypedNodeError(f"Existing typed authority destination: {path}")
                source = _read(path / LEGACY)
                if source is None or source.startswith(MARKER.encode()):
                    raise TypedNodeError(f"Original legacy source required: {path}")
                conversion = convert_legacy(path, self.repo, self.store)
                if restore(self.store, conversion.original) != {LEGACY: source}:
                    raise TypedNodeError("Original source changed during preparation")
                authority = conversion.authority
                authorities[path] = authority
                entries.append(NodeReceipt(rel, authority.metadata.id, conversion.original,
                                           self.store.put(authority.encode()),
                                           self.store.put(render_legacy_source(authority)),
                                           conversion.warnings))
                for dep in _bindings(authority):
                    binding = _binding(dep)
                    carrier = accepted_package_path(path, dep)
                    if not carrier.exists():
                        ref = next((s for s in authority.sources
                                    if s.id == dep.id and not s.is_pinned), None)
                        if ref is None:
                            raise TypedNodeError(f"Missing exact accepted package: {dep.id}")
                        carrier = (path / ref.locator).resolve()
                        if carrier.name == "CONTEXT.md":
                            carrier = carrier.parent
                    if not carrier.resolve().is_relative_to(self.repo):
                        raise TypedNodeError("Legacy carrier escapes authorized repository")
                    revision = seal_package_directory(self.store, carrier, binding)
                    registrations.append((rel, binding, revision))
            # A serialized legacy manifest sorts targets, whereas an accepted
            # local live provider can preserve authored order. Capture the
            # prior compiler input presentation only during conversion; the
            # normal typed build below resolves all imports from sealed data.
            preview = Compiler(self.repo, node_authorities=authorities)
            observed = {path: preview.compile(path) for path in authorities}
            packages = []
            for rel, binding, revision in registrations:
                node = observed[self._node(rel)]
                matches = [p for p in (*node.parent_packages, *node.source_packages)
                           if PackageBinding.of(p) == binding]
                if len(matches) != 1:
                    raise TypedNodeError(f"Ambiguous or missing observed binding: {rel}/{binding.node_id}")
                canonical, _ = resolve_package(self.store, revision, binding)
                presentation = seal_presentation(self.store, canonical, matches[0], consumer=self._node(rel))
                packages.append(PackageReceipt(rel, binding, revision, presentation))
            receipt = ConversionReceipt(tuple(entries), tuple(packages))
            if len({e.node_id for e in entries}) != len(entries):
                raise TypedNodeError("Duplicate Node identity in conversion")
            compiled = self._compile(authorities, receipt)
            from .typed_resource_history import seal_baseline, set_baseline
            baseline = seal_baseline(self, receipt, compiled)
            for entry in entries:
                if _read(self._node(entry.path) / LEGACY) != self._original(entry):
                    raise TypedNodeError("Legacy source changed during preparation")
            content = receipt.encode()
            self.store.put(content)
            set_baseline(self, receipt, baseline)
            _write(self.control / RECEIPT, None, content)
            return receipt

    def _activation_files(self, receipt):
        """Preflight all known bytes before touching any Node."""
        files = []
        for entry in receipt.nodes:
            node = self._node(entry.path)
            original = self._original(entry)
            typed = self.store.read(entry.authority)
            projection = self.store.read(entry.projection)
            current = _read(node / NODE_FILE)
            legacy = _read(node / LEGACY)
            if current not in (None, typed) or legacy not in (original, projection):
                raise TypedNodeError(f"Changed or unknown activation bytes at {node}; recover explicitly")
            files.append((node, original, typed, projection, current, legacy))
        return files

    def activate(self) -> None:
        """Idempotent resume after partial preparation; commit marker last."""
        with self._locked():
            receipt = self._receipt()
            from .typed_acceptance import require_pristine_activation
            require_pristine_activation(self)
            active = self._active(receipt, required=False)
            files = self._activation_files(receipt)
            resolver = self._resolver(receipt)
            for entry in receipt.nodes:
                for dep in _bindings(self._initial(entry)):
                    resolver(self._node(entry.path), dep)
            self._compile({self._node(e.path): self._initial(e) for e in receipt.nodes}, receipt)
            for node, original, typed, projection, current, legacy in files:
                _write(node / NODE_FILE, current, typed)
                _write(node / LEGACY, legacy, projection)
            _write(self.control / ACTIVE, active, self._marker(receipt))

    def rollback_activation(self) -> None:
        """Restore exact legacy bytes; refuse unknown or edited YAML; retain receipt."""
        with self._locked():
            receipt = self._receipt()
            from .typed_acceptance import require_pristine_activation
            require_pristine_activation(self)
            active = self._active(receipt, required=False)
            files = self._activation_files(receipt)
            # Remove the active-mode marker first. An interruption can only be
            # resumed explicitly; it cannot accidentally open a partial typed view.
            if active is not None:
                _remove(self.control / ACTIVE, active)
            for node, original, typed, projection, current, legacy in files:
                _write(node / LEGACY, legacy, original)
                if current is not None:
                    _remove(node / NODE_FILE, typed)

    def _load(self, receipt, approved=None):
        self._active(receipt)
        if _read(self.control / RESOURCE_PENDING) is not None:
            raise TypedNodeError("Resource move pending; explicit recovery or cancellation required")
        if approved is None:
            from .typed_acceptance import accepted_state
            approved, _ = accepted_state(self, receipt)
        authorities, revisions = {}, {}
        for entry in receipt.nodes:
            path = self._node(entry.path)
            content = _read(path / NODE_FILE)
            if content is None:
                raise TypedNodeError(f"Missing active typed authority: {path}")
            node = NodeAuthority.decode(content)
            baseline = approved[entry.path]
            self._check_edit(baseline, node)
            authorities[path] = node
            revisions[path] = ObjectRef.of(content)
        return authorities, revisions

    @staticmethod
    def _check_edit(baseline, node):
        if not set(baseline.short_ids).issubset(node.short_ids):
            raise TypedNodeError("Keep existing short IDs reserved, including removed items")
        if node.metadata.id != baseline.metadata.id:
            raise TypedNodeError("Ordinary authoring cannot change Node identity")
        if (node.sources, node.parents, node.accepted_local) != (
                baseline.sources, baseline.parents, baseline.accepted_local):
            raise TypedNodeError("Dependency acceptance requires a separate reviewed operation")

    def read_authorities(self):
        """Fresh bounded load; direct file edits enter through the same checks."""
        with self._locked():
            receipt = self._receipt()
            return self._load(receipt)

    def _active_inputs(self, receipt):
        from .typed_acceptance import accepted_state
        approved, registry = accepted_state(self, receipt)
        authorities, revisions = self._load(receipt, approved)
        return authorities, revisions, registry

    def observe(self, *, include_packages=False, include_authorities=False):
        """One bounded read for shared graph/API projections; no publication.

        Reject authority edits during compilation instead of labeling a mixed
        observation as current. External Resource edits remain subject to the
        cooperative filesystem boundary, not a whole-repository transaction.
        """
        with self._locked():
            receipt = self._receipt()
            authorities, revisions, registry = self._active_inputs(receipt)
            compiled = self._compile(authorities, registry)
            _, after = self._load(receipt)
            if revisions != after:
                raise TypedNodeError("Authority changed during observation; refresh explicitly")
            if include_packages:
                # Read the same exact consumer-scoped registrations while the
                # observation lock is held. Never read a live provider carrier.
                packages = {}
                for path, node in compiled.items():
                    for dep in (*node.parsed.parents, *node.parsed.sources):
                        # Local imports may be unpinned in the parsed legacy
                        # representation. Use the actual verified binding.
                        matches = [p for p in (*node.parent_packages, *node.source_packages)
                                   if p.metadata.id == dep.id]
                        if len(matches) != 1:
                            raise TypedNodeError("Observation package identity mismatch")
                        from .snapshot_packages import PackageBinding
                        binding = PackageBinding.of(matches[0])
                        registration = next((p for p in registry.packages
                            if self._node(p.consumer) == path and p.binding == binding), None)
                        if registration is None:
                            raise TypedNodeError("Missing exact observation package registration")
                        from .snapshot_packages import resolve_package
                        _, content = resolve_package(self.store, registration.revision, binding)
                        packages[path, dep.id] = content
                if self._load(receipt)[1] != revisions:
                    raise TypedNodeError("Authority changed during document observation; refresh explicitly")
                return (compiled, revisions, packages, authorities) if include_authorities else (compiled, revisions, packages)
            return (compiled, revisions, authorities) if include_authorities else (compiled, revisions)

    def build(self):
        """Read active typed authority and compile using sealed dependencies only."""
        with self._locked():
            receipt = self._receipt()
            authorities, _, registry = self._active_inputs(receipt)
            return self._compile(authorities, registry)

    def edit(self, path: str, *, expected: ObjectRef, content: bytes, project_owned=False) -> EditReceipt:
        """Validate scope, revision and complete composition before atomic write.

        Keep both byte revisions and a durable *attempt* receipt before replacing
        the file. The current exact file revision, not receipt presence, proves
        which write took effect. No generated output publication.
        """
        from .durable_transaction import durable_mutation
        with self._locked(), (durable_mutation(self) if project_owned else nullcontext()):
            receipt = self._receipt()
            root = self._node(path)
            authorities, revisions, registry = self._active_inputs(receipt)
            if revisions[root] != expected:
                raise TypedNodeError(f"Stale typed authority revision: {path}")
            before = _read(root / NODE_FILE)
            if before is None or ObjectRef.of(before) != expected:
                raise TypedNodeError(f"Stale typed authority revision: {path}")
            node = NodeAuthority.decode(content)
            self._check_edit(authorities[root], node)
            authorities[root] = node
            self._compile(authorities, registry)
            previous = self.store.put(before)
            replacement = self.store.put(content)
            data = _canonical({"schema": "contextcanon/edit-attempt/v1",
                               "conversion": asdict(ObjectRef.of(receipt.encode())),
                               "path": path, "previous": asdict(previous),
                               "replacement": asdict(replacement)})
            record = self.store.put(data)
            destination = self.control / ("edit-" + record.sha256 + ".json")
            existing = _read(destination)
            if existing not in (None, data):
                raise TypedNodeError("Edit receipt collision")
            _write(destination, existing, data)
            _write(root / NODE_FILE, before, content)
            return EditReceipt(path, previous, replacement, record)

    def restore_edit(self, path: str, *, expected: ObjectRef, revision: ObjectRef) -> EditReceipt:
        """Explicit recovery of a sealed byte revision; same edit validation."""
        return self.edit(path, expected=expected, content=self.store.read(revision))
