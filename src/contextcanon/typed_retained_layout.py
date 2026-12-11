"""Reviewed physical layout of exact historical packages in a wholly typed disposable checkout."""
from dataclasses import asdict
import json
import re
import subprocess

from .compiler import discover_nodes
from .durable_workspace import (
    _controls, _directory, _load_checkpoint, _observe_locked, _project_lock,
    _put_object, _read_object, _ref, _root_dir, MAX_COUNT, MAX_OBJECT, MAX_TOTAL,
)
from .onboarding_closure import _files
from .package import load_package_files, PACKAGE_MANIFEST_PATH
from .snapshot_engine import ObjectRef, _logical_path
from .typed_layout import _parents
from .typed_nodes import TypedNodeError
from .typed_workspace import _canonical, _kind, _read, _remove, _write
from .version_store import TOKEN_LENGTHS, package_key

SCHEMA = "contextcanon/retained-layout/v1"
ATTRIBUTES = b"objects/** -text -diff -filter -ident -working-tree-encoding\nindex.json text eol=lf\n"


def _require_exclusive_scope(w, nodes):
    declared = set(discover_nodes(w.repo))
    # discover_nodes uses legacy inputs. A previously compacted typed sibling
    # also owns this repository's shared version library.
    for path in w.repo.rglob("CONTEXT.node.yaml"):
        if not {".context", ".git", "CONTEXT"}.intersection(path.relative_to(w.repo).parts):
            declared.add(path.parent)
    if declared - nodes:
        raise TypedNodeError("Shared history requires all project Nodes in the authorized scope")
    for root in nodes | {w.repo}:
        for name in ("onboarding", "onboarding-migrations", "handoffs"):
            directory = root / ".context" / name
            _parents(w.repo, directory)
            if _kind(directory, directory=True):
                if name == "onboarding":
                    active = any(directory.rglob("manifest.json")) or any(directory.rglob("inventory-acceptance.json"))
                else:
                    active = bool(_files(directory))
                if active:
                    raise TypedNodeError("Active onboarding needs the expanded version library")


def _entries(w, stores, *, selected=None):
    entries = {}
    total = 0
    count = 0
    for store in sorted(stores):
        _parents(w.repo, store)
        if not _kind(store, directory=True):
            continue
        for carrier in sorted(store.iterdir()):
            if selected is not None and carrier.relative_to(w.repo).as_posix() not in selected:
                continue
            if carrier.is_file() and _kind(carrier):
                continue  # Library-level documentation stays with its owner.
            if not _kind(carrier, directory=True) or not re.fullmatch(r"[0-9a-f]{16,64}", carrier.name):
                raise TypedNodeError(f"Unrecognized retained package locator: {carrier}")
            files = _files(carrier)
            sizes = [p.stat().st_size for p in files]
            total += sum(sizes)
            count += len(sizes)
            if any(size > MAX_OBJECT for size in sizes) or total > MAX_TOTAL or count > MAX_COUNT:
                raise TypedNodeError("Excessive retained package inventory")
            if files:
                entries[carrier.relative_to(w.repo).as_posix()] = {
                    p.relative_to(carrier).as_posix(): _read(p) for p in sorted(files)}
    return entries


def _verify(w, stores, packages):
    if sum(len(files) for files in packages.values()) > MAX_COUNT:
        raise TypedNodeError("Retained archive exceeds the supported file count")
    total = 0
    for key, files in packages.items():
        carrier = w.repo / _logical_path(key)
        if carrier.parent not in stores:
            raise TypedNodeError("Archived package outside the authorized stores")
        for rel, data in files.items():
            _logical_path(rel)
            if rel not in (PACKAGE_MANIFEST_PATH, ".context/resource-origins.json", "CONTEXT.md") and not rel.startswith("CONTEXT/"):
                raise TypedNodeError(f"Unrecognized retained package file: {carrier / rel}")
            if data is None or len(data) > MAX_OBJECT:
                raise TypedNodeError("Excessive retained package file")
            total += len(data)
        package = load_package_files(files)
        if carrier.parent.name == "sources":
            valid = carrier.name == package.package_digest
        else:
            valid = len(carrier.name) in TOKEN_LENGTHS and package_key(package).startswith(carrier.name)
        if not valid:
            raise TypedNodeError("Retained locator differs from authenticated package identity")
    if total > MAX_TOTAL:
        raise TypedNodeError("Excessive retained archive size")


def retained_layout(w, mode, *, expected=None):
    if mode not in ("compact", "expanded"):
        raise TypedNodeError("Unknown retained package layout")
    _root_dir(w.repo)
    with w._locked(), _project_lock(w.repo):
        index, state, controls, _, _ = _load_checkpoint(w.repo)
        if _observe_locked(w) != state["observed"] or _controls(w) != controls:
            raise TypedNodeError("A matching durable checkpoint is required")
        nodes = {w._node(p) for p in w.paths}
        if mode == "compact":
            _require_exclusive_scope(w, nodes)
        stores = {w.repo / ".context/versions", *(p / ".context/sources" for p in nodes)}
        directory = w.repo / ".context/retained"
        _parents(w.repo, directory)
        exists = _kind(directory, directory=True)
        attrs = _read(directory / ".gitattributes")
        saved_path = directory / "index.json"
        if _kind(saved_path) and saved_path.stat().st_size > 32 * 1024 * 1024:
            raise TypedNodeError("Excessive retained archive index")
        saved = _read(saved_path)
        children = {p.name for p in directory.iterdir()} if exists else set()
        if children and (attrs != ATTRIBUTES or children - {".gitattributes", "index.json", "objects"}):
            raise TypedNodeError("Unowned retained archive destination")
        packages = {}
        if saved is not None:
            try:
                record = json.loads(saved)
                if (record.get("schema") != SCHEMA or record.get("nodes") != list(w.paths)
                        or set(record) != {"schema", "nodes", "packages"} or saved != _canonical(record)):
                    raise ValueError("invalid archive index")
                refs = [_ref(ref) for rows in record["packages"].values() for ref in rows.values()]
                if len(refs) > MAX_COUNT or sum(ref.size for ref in refs) > MAX_TOTAL:
                    raise ValueError("excessive indexed archive")
                packages = {key: {rel: _read_object(directory, _ref(ref)) for rel, ref in rows.items()}
                            for key, rows in record["packages"].items()}
            except (KeyError, TypeError, AttributeError, ValueError) as exc:
                raise TypedNodeError("Invalid retained archive") from exc
        live = _entries(w, stores, selected=packages if mode == "expanded" else None)
        if mode == "compact":
            packages.update({key: files for key, files in live.items() if key not in packages})
        _verify(w, stores, packages)
        rows = {k: {r: asdict(ObjectRef.of(data)) for r, data in files.items()} for k, files in packages.items()}
        manifest = _canonical({"schema": SCHEMA, "nodes": list(w.paths), "packages": rows})
        changes = []
        for key, files in live.items():
            for rel, data in files.items():
                if packages.get(key, {}).get(rel) != data:
                    raise TypedNodeError(f"Unknown or changed retained bytes: {key}/{rel}")
        for key, files in sorted(packages.items()):
            for rel, data in sorted(files.items()):
                present = rel in live.get(key, {})
                if present == (mode == "compact"):
                    changes.append((key + "/" + rel, data))
        revision = ObjectRef.of(_canonical([mode, asdict(ObjectRef.of(index)), asdict(ObjectRef.of(manifest))])).sha256
        result = {"mode": mode, "revision": revision, "packages": len(rows),
                  "changes": [name for name, _ in changes], "applied": False}
        if mode == "compact" and changes:
            # A recoverable local staging directory is insufficient if Git would
            # omit it from the ordinary checkout. Never override the user's rules.
            archive_paths = {".context/retained/.gitattributes", ".context/retained/index.json"}
            for files in rows.values():
                for ref in files.values():
                    digest = ref["sha256"]
                    archive_paths.add(f".context/retained/objects/{digest[:2]}/{digest[2:]}.cco")
            args = ["git", "-C", str(w.repo), "check-ignore", "--no-index", "-z", "--stdin"]
            check = subprocess.run(args, input=b"\0".join(p.encode() for p in sorted(archive_paths)) + b"\0",
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if check.returncode != 1 or check.stdout:
                raise TypedNodeError("Retained archive visibility is unavailable or excluded by Git policy")
        if expected is None:
            return result
        if expected != revision:
            raise TypedNodeError("Retained layout requires the exact reviewed revision")
        if mode == "compact" and changes and saved != manifest:
            _directory(directory)
            _write(directory / ".gitattributes", attrs, ATTRIBUTES)
            for files in packages.values():
                for content in files.values():
                    _put_object(directory, ObjectRef.of(content), content)
            _write(directory / "index.json", saved, manifest)
        for name, content in changes:
            path = w.repo / name
            _parents(w.repo, path, create=mode == "expanded")
            if mode == "compact":
                _remove(path, content)
            else:
                _write(path, None, content)
        if _observe_locked(w) != state["observed"]:
            raise TypedNodeError("Review the retained layout before resuming")
        return dict(result, applied=True)
