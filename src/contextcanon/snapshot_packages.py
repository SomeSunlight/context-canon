"""ContextCanon package adapter for immutable Snapshot Engine material.

The generic byte store knows nothing about Node semantics or acceptance.
This adapter validates package content with the existing package validator,
then checks the caller's full reviewed identity on every resolution.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import json
from typing import Mapping
from pathlib import Path

from .model import CompiledPackage, PackageDependency, ParentRef, SourceRef
from .package import load_package_files, PACKAGE_MANIFEST_PATH, load_package
from .snapshot_engine import LocalObjectStore, ObjectRef, SnapshotError, capture, restore


@dataclass(frozen=True)
class PackageBinding:
    node_id: str
    version: str
    normalized_digest: str
    package_digest: str

    @classmethod
    def of(cls, package: CompiledPackage) -> PackageBinding:
        return cls(package.metadata.id, package.metadata.version,
                   package.normalized_digest, package.package_digest)


def _verified(files: dict[str, bytes], expected: PackageBinding) -> CompiledPackage:
    package = load_package_files(files)
    if PackageBinding.of(package) != expected:
        raise SnapshotError("Snapshot package does not match the exact required binding")
    return package


def seal_package(store: LocalObjectStore, files: Mapping[str, bytes],
                 expected: PackageBinding) -> ObjectRef:
    """Seal a verified package; this is not acceptance or publication."""
    exact = dict(files)
    _verified(exact, expected)
    return capture(store, exact)


def resolve_package(store: LocalObjectStore, revision: ObjectRef,
                    expected: PackageBinding) -> tuple[CompiledPackage, dict[str, bytes]]:
    """Resolve exactly the supplied snapshot and binding, never a substitute."""
    files = restore(store, revision)
    return _verified(files, expected), files


PRESENTATION_SCHEMA = "contextcanon/package-presentation/v1"


def _presentation_bytes(binding, permutations, token=None):
    carrier = {} if token is None else {"carrier_token": token}
    return (json.dumps({"schema": PRESENTATION_SCHEMA, "binding": asdict(binding),
                        "target_order": permutations, **carrier}, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":")) + "\n").encode("utf-8")


def seal_presentation(store: LocalObjectStore, package: CompiledPackage,
                      observed: CompiledPackage, *, consumer: Path | None = None) -> ObjectRef:
    """Capture the verified Topic order and optional historical carrier link spelling.

    Legacy package manifests canonicalize target order. A live legacy Parent
    can retain authored order in memory although its exact serialized package
    has sorted targets. Preserve the actual accepted presentation separately;
    never relax semantic or byte verification, invent a missing order, or
    change the original package.
    """
    if len(package.topics) != len(observed.topics):
        raise SnapshotError("Observed package presentation differs from sealed Topics")
    permutations = []
    for canonical, presented in zip(package.topics, observed.topics):
        if replace(presented, targets=canonical.targets) != canonical:
            raise SnapshotError("Observed package Topic differs from sealed semantics")
        remaining = list(enumerate(canonical.targets))
        order = []
        for target in presented.targets:
            match = next((i for i, (_, value) in enumerate(remaining) if value == target), None)
            if match is None:
                raise SnapshotError("Observed Topic target is not in sealed package")
            index, _ = remaining.pop(match)
            order.append(index)
        if remaining:
            raise SnapshotError("Observed package presentation omitted a Topic target")
        permutations.append(order)
    if replace(observed, topics=package.topics) != package:
        raise SnapshotError("Observed package differs beyond Topic target presentation")
    token = None
    if consumer is not None:
        from .version_store import version_path
        legacy = consumer / ".context/sources" / package.package_digest
        token = "legacy" if legacy.is_dir() else version_path(consumer, package).name
    return store.put(_presentation_bytes(PackageBinding.of(package), permutations, token))


def resolve_presentation(store: LocalObjectStore, revision: ObjectRef,
                         package: CompiledPackage) -> CompiledPackage:
    return _presentation(store, revision, package)[0]


def _presentation(store, revision, package):
    """Validate view data separately from the immutable package record."""
    content = store.read(revision)
    binding = PackageBinding.of(package)
    try:
        raw = json.loads(content)
        order = raw["target_order"]
        token = raw.get("carrier_token")
        if token is not None and token != "legacy":
            from .version_store import TOKEN_LENGTHS, package_key
            if not isinstance(token, str) or len(token) not in TOKEN_LENGTHS or not package_key(package).startswith(token):
                raise ValueError("invalid historical carrier token")
        if (not isinstance(order, list) or len(order) != len(package.topics)
                or _presentation_bytes(binding, order, token) != content):
            raise ValueError("wrong presentation schema, package binding or encoding")
        topics = []
        for topic, indices in zip(package.topics, order):
            if (not isinstance(indices, list) or any(type(i) is not int for i in indices)
                    or sorted(indices) != list(range(len(topic.targets)))):
                raise ValueError("target order is not an exact permutation")
            topics.append(replace(topic, targets=tuple(topic.targets[i] for i in indices)))
        return replace(package, topics=tuple(topics)), token
    except (TypeError, ValueError, KeyError, UnicodeError) as exc:
        raise SnapshotError(f"Invalid sealed package presentation: {exc}") from exc


class SnapshotPackageResolver:
    """Explicit consumer-scoped revision index, not an acceptance mechanism."""

    def __init__(self, store: LocalObjectStore,
                 revisions: Mapping[tuple[Path, PackageBinding], ObjectRef], *,
                 presentations: Mapping[tuple[Path, PackageBinding], ObjectRef] | None = None):
        self.store = store
        self.carrier_tokens: dict[Path, dict[str, str]] = {}
        self._revisions = {(path.resolve(), binding): revision
                           for (path, binding), revision in revisions.items()}
        if len(self._revisions) != len(revisions):
            raise SnapshotError("Aliased consumer roots in package snapshot index")
        self._presentations = {(path.resolve(), binding): revision
                               for (path, binding), revision in (presentations or {}).items()}
        if (len(self._presentations) != len(presentations or {})
                or not self._presentations.keys() <= self._revisions.keys()):
            raise SnapshotError("Invalid consumer-scoped presentation registration")

    def __call__(self, consumer: Path, dependency: PackageDependency | SourceRef | ParentRef):
        if dependency.normalized_digest is None or dependency.package_digest is None:
            raise SnapshotError("Snapshot resolution requires an exact dependency binding")
        binding = PackageBinding(dependency.id, dependency.version,
                                 dependency.normalized_digest, dependency.package_digest)
        revision = self._revisions.get((consumer.resolve(), binding))
        if revision is None:
            raise SnapshotError(f"No sealed package revision for consumer {consumer}: {binding.node_id}")
        package, files = resolve_package(self.store, revision, binding)
        presentation = self._presentations.get((consumer.resolve(), binding))
        if presentation is not None:
            package, token = _presentation(self.store, presentation, package)
            if token is not None:
                from .version_store import package_key
                self.carrier_tokens.setdefault(consumer.resolve(), {})[package_key(package)] = token
        return package, files


def seal_package_directory(store: LocalObjectStore, root: Path,
                           binding: PackageBinding) -> ObjectRef:
    """Capture an existing exact package without publishing or accepting it."""
    package = load_package(root)
    if PackageBinding.of(package) != binding:
        raise SnapshotError("Package directory does not match required binding")
    files = {path: (root / path).read_bytes()
             for path in (PACKAGE_MANIFEST_PATH, *(f.path for f in package.files))}
    return seal_package(store, files, binding)
