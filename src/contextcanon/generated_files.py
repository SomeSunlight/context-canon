"""Maintain verified official outputs for personal editing. No adapter takeover."""
from contextlib import nullcontext
import hashlib
import json
import os
from uuid import uuid4

from .durable_workspace import _load_checkpoint, _observe_locked, _project_lock, _pending_guard
from .package import PACKAGE_MANIFEST_PATH
from .resource_layout import ORIGINS_PATH
from .typed_layout import _parents
from .typed_nodes import TypedNodeError
from .typed_workspace import _canonical, _kind, _read, _remove, _write

FIXED = {"CONTEXT.md", ".context/context.yaml", PACKAGE_MANIFEST_PATH, ORIGINS_PATH}


def _hash(value):
    return hashlib.sha256(value).hexdigest() if value is not None else None


def _files(w, compiled):
    authored = {w.repo / item.repo_path for node in compiled.values()
                for item in node.resource_origins.values() if item.node_id == node.metadata.id}
    authored.difference_update(root / "CONTEXT.md" for root in compiled)
    result = {}
    for root, node in compiled.items():
        files = {"CONTEXT.md": node.official_markdown.encode(),
                 ".context/context.yaml": node.machine_yaml.encode(),
                 PACKAGE_MANIFEST_PATH: node.package_manifest.encode(), **node.resources}
        for key, value in files.items():
            path = root / key
            name = path.relative_to(w.repo).as_posix()
            if not _eligible(root, path) or path in authored or name in result:
                raise TypedNodeError("Unsafe or overlapping generated path: " + name)
            result[name] = value
    return result, authored


def _eligible(root, path):
    if not path.is_relative_to(root) or ".." in path.parts:
        return False
    rel = path.relative_to(root).as_posix()
    return rel in FIXED or rel.startswith("CONTEXT/")


def maintain(w, home, *, publish=False, reviewed=None, adopt=False):
    """Reconcile exact expected bytes against the last successful private inventory."""
    state = home / ("generated-" + _hash(str(w.repo).encode()) + ".json")
    with w._locked(), (_project_lock(w.repo) if publish else nullcontext()):
        _pending_guard(w.repo, w.control)
        index, snapshot, _, _, receipt = _load_checkpoint(w.repo)
        if _observe_locked(w) != snapshot["observed"]:
            raise TypedNodeError("Refresh the changed project before updating generated files.")
        authorities, _, registry = w._active_inputs(receipt)
        compiled = w._compile(authorities, registry)
        expected, authored = _files(w, compiled)
        raw = _read(state)
        previous = json.loads(raw or b"{}")
        hashes = {name: _hash(data) for name, data in expected.items()}
        changes, drift, unknown = {}, [], []
        for name in sorted(set(previous) | set(expected)):
            path = w.repo / name
            if (name.startswith("/") or "\\" in name or ":" in name or path in authored
                    or any(part in ("", ".", "..", ".git") for part in name.lower().split("/"))):
                raise TypedNodeError("Invalid generated file path")
            if not any(_eligible(root, path) for root in compiled):
                raise TypedNodeError("Review changed Node layout before generating files: " + name)
            _parents(w.repo, path)
            before = _read(path)
            if before == expected.get(name):
                continue
            changes[name] = before
            if name not in previous and before is not None:
                unknown.append(name)
            elif _hash(before) != previous.get(name):
                drift.append(name)
        revision = _hash(_canonical([_hash(index), _hash(raw), hashes,
                                     {name: _hash(data) for name, data in changes.items()}]))
        report = dict(first=raw is None, files=sorted(expected), revision=revision, changes=list(changes), drift=drift, unknown=unknown)
        if reviewed is not None and revision != reviewed:
            raise TypedNodeError("Files changed again. Review the current list.")
        if not publish or (unknown and not (adopt and reviewed)) or (drift and not reviewed):
            return report
        # Retain all displaced external bytes before the first replacement.
        if drift or unknown:
            folder = home / ("external-" + uuid4().hex)
            folder.mkdir(mode=0o700)
            for name in drift + unknown:
                if changes[name] is not None:
                    dest = folder / name
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    _write(dest, None, changes[name])
                    if _read(dest) != changes[name]:
                        raise TypedNodeError("Unable to verify backup for " + name)
            report["backup"] = str(folder)
        for name, before in changes.items():
            path = w.repo / name
            after = expected.get(name)
            _parents(w.repo, path, create=after is not None)
            if after is None:
                _remove(path, before)
            else:
                _write(path, before, after)
                if os.name == "posix" and _kind(path):
                    path.chmod(path.stat().st_mode & 0o555)
        if any(_read(w.repo / name) != value for name, value in expected.items()):
            raise TypedNodeError("Generated files changed during verification. Review again.")
        _write(state, raw, _canonical(hashes))
        return {**report, "changes": [], "drift": [], "unknown": [], "first": False}
