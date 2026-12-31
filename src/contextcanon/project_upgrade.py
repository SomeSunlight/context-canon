"""Reviewed local conversion. Only publish verified ContextCanon files."""
import base64
import hashlib
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from .dependency_core import GraphError
from .durable_workspace import DIRECTORY, INDEX, PROJECT_LOCK, _pending_guard, _project_lock, restore_checkpoint
from .fs_cleanup import remove_empty_directory
from .typed_nodes import NODE_FILE
from .typed_workspace import LEGACY, _canonical, _kind, _read, _relative, _remove, _root, _write


def digest(data):
    return None if data is None else hashlib.sha256(data).hexdigest()


def backup(home, root):
    return home / ("upgrade-" + digest(str(root).encode()) + ".json")


def _path(root, name, *, create=False):
    # The profile is not authority to write arbitrary paths.
    path = Path(name)
    if name.startswith(DIRECTORY + "/"):
        if not re.fullmatch(r"\.context/durable/(?:\.gitattributes|checkpoint\.json|objects/[a-f0-9]{2}/[a-f0-9]{62}\.cco)", name):
            raise GraphError("Unexpected checkpoint file: " + name)
    elif path.name not in (LEGACY, NODE_FILE) or path.as_posix() != name:
        raise GraphError("Unexpected project file: " + name)
    else:
        _relative(path.parent.as_posix())
    parent = root
    for part in path.parent.parts:
        parent = parent / part
        if not _kind(parent, directory=True):
            if not name.startswith(DIRECTORY + "/"):
                raise GraphError("Missing Node folder: " + str(parent))
            if create:
                parent.mkdir()
    return parent / path.name


def review_files(review):
    root, stage = review["root"], review["repo"]
    names = [(Path(node) / file).as_posix() for node in review["nodes"]
             for file in (LEGACY, NODE_FILE)]
    names += sorted(p.relative_to(stage).as_posix() for p in (stage / DIRECTORY).rglob("*") if p.is_file())
    names.remove(DIRECTORY + "/" + INDEX)
    names.append(DIRECTORY + "/" + INDEX)
    files = {}
    for name in names:
        before = _read(_path(root, name))
        if name in review["baseline"] or before is not None:
            if Path(name).name != LEGACY or digest(before) != review["baseline"].get(name):
                raise GraphError("Project changed or destination exists: " + name)
        after = _read(_path(stage, name))
        if after is None:
            raise GraphError("Missing prepared file: " + name)
        files[name] = {"before": digest(before), "after": digest(after)}
    review["files"] = files
    return [{"path": name, "action": "Update" if row["before"] else "Add"} for name, row in files.items()]


def _load(home, root):
    if _root(root) != root:
        raise GraphError("Project path changed. Verify the original folder.")
    raw = _read(backup(home, root))
    if not raw:
        raise GraphError("No upgrade backup in this profile.")
    data = json.loads(raw)
    if (not isinstance(data, dict) or data.get("root") != str(root)
            or not isinstance(data.get("complete"), bool) or not isinstance(data.get("new_context"), bool)
            or not isinstance(data.get("files"), dict) or not data["files"]
            or data.get("checksum") != digest(_canonical(data["files"]))):
        raise GraphError("Invalid upgrade backup. Preserve this profile.")
    return raw, data


def _preflight(root, data):
    _pending_guard(root)
    changes = []
    for name, row in data["files"].items():
        path = _path(root, name)
        before = base64.b64decode(row["original"], validate=True) if row["original"] is not None else None
        if digest(before) != row["before"] or (before is not None) != (path.name == LEGACY):
            raise GraphError("Backup failed verification: " + name)
        current = _read(path)
        if digest(current) == row["after"]:
            changes.append((path, current, before))
        elif data["complete"] or current != before:
            raise GraphError("File changed since the update. Preserve your edits: " + name)
    return changes


def recovery_review(home, root):
    raw, data = _load(home, root)
    changes = _preflight(root, data)
    return {"revision": digest(raw), "changes": [
        ("Restore " if before is not None else "Remove ") + path.relative_to(root).as_posix()
        for path, _, before in changes]}


def _rollback(home, root, raw, data):
    changes = _preflight(root, data)
    if data["complete"]:
        data["complete"] = False
        _write(backup(home, root), raw, _canonical(data))
        raw = _canonical(data)
    # Withdraw the checkpoint first. Never overwrite an intervening edit.
    for path, current, before in sorted(changes, key=lambda item: item[0].name != INDEX):
        if before is None:
            _remove(path, current)
        else:
            _write(path, current, before)
    if _preflight(root, data):
        raise GraphError("Original files could not be verified. Preserve this profile.")
    _remove(backup(home, root), raw)
    return data


def _tidy(root, data):
    dirs = {parent for name in data["files"] if name.startswith(DIRECTORY + "/")
            for parent in (root / name).parents if parent.is_relative_to(root / DIRECTORY)}
    if data["new_context"]:
        dirs.add(root / ".context")
    for directory in sorted(dirs, key=lambda p: -len(p.parts)):
        remove_empty_directory(directory)


def recover(home, root, revision):
    raw, data = _load(home, root)
    if digest(raw) != revision:
        raise GraphError("Review restoration again.")
    with _project_lock(root):
        if _read(backup(home, root)) != raw:
            raise GraphError("Backup changed. Review restoration again.")
        _rollback(home, root, raw, data)
    _tidy(root, data)


def apply(profile, review):
    from .personal import mirror
    root = _root(review["root"])
    if root != review["root"] or _read(profile.file) != profile.before:
        raise GraphError("Registration changed. Refresh and review again.")
    if mirror(root, None) != review["baseline"]:
        raise GraphError("Project changed. Preview the update again.")
    journal = backup(profile.home, root)
    files = {}
    for name, row in review["files"].items():
        original = _read(_path(root, name))
        if digest(original) != row["before"] or digest(_read(_path(review["repo"], name))) != row["after"]:
            raise GraphError("Review is stale: " + name)
        files[name] = {**row, "original": base64.b64encode(original).decode() if original is not None else None}
    data = {"root": str(root), "files": files, "complete": False,
            "new_context": not _kind(root / ".context", directory=True), "checksum": digest(_canonical(files))}
    raw = _canonical(data)
    rolled_back = False
    try:
        with _project_lock(root):
            if any(p.name != PROJECT_LOCK for p in (root / DIRECTORY).iterdir()):
                raise GraphError("Existing project history detected. Refresh and review again.")
            _write(journal, None, raw)
            if _load(profile.home, root)[0] != raw or _preflight(root, data):
                raise GraphError("Upgrade backup could not be verified.")
            try:
                for name, row in files.items():
                    after = _read(_path(review["repo"], name))
                    if digest(after) != row["after"]:
                        raise GraphError("Prepared files changed. Review again.")
                    before = base64.b64decode(row["original"]) if row["original"] is not None else None
                    _write(_path(root, name, create=True), before, after)
                with TemporaryDirectory(dir=profile.runtime.name) as tmp:
                    restore_checkpoint(root, Path(tmp) / "verification")
                final = {**data, "complete": True}
                _preflight(root, final)
                _write(journal, raw, _canonical(final))
            except (Exception, KeyboardInterrupt):
                _rollback(profile.home, root, raw, data)
                rolled_back = True
                raise
    finally:
        if rolled_back:
            _tidy(root, data)
