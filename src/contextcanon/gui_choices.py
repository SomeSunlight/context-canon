"""Local chooser operations. Never follow redirects or silently replace files."""
import base64
import os
from pathlib import Path, PureWindowsPath
import re
from .dependency_core import GraphError
from .typed_workspace import _kind, _root, _write


def folders(location):
    path = Path(location) if location else Path.home()
    if not path.is_absolute() or str(path).startswith(("//", "\\\\")):
        raise GraphError("Use an absolute local directory")
    root = _root(path)
    items = []
    with os.scandir(root) as entries:
        for i, entry in enumerate(entries):
            if i >= 20000:
                raise GraphError("Large directory. Enter a more specific path.")
            if not entry.name.startswith(".") and entry.is_dir(follow_symlinks=False):
                if _kind(Path(entry.path), directory=True):
                    items.append(entry.name)
    return dict(root=str(root), parent=str(root.parent), items=sorted(items, key=str.casefold), separator=os.sep)


def choices(workspace, owner, contexts):
    root = workspace._node(owner)
    if contexts:
        return sorted(os.path.relpath(workspace._node(p), root).replace(os.sep, "/") + "/"
                      for p in workspace.paths if p != owner)
    items = []
    count = 0
    for folder, dirs, files in os.walk(root):
        count += len(dirs) + len(files)
        if count > 20000:
            raise GraphError("More than 20000 entries. Enter the relative path directly.")
        dirs[:] = [d for d in dirs if not d.startswith(".") and d.casefold() not in
                   ("node_modules", "__pycache__", "context") and not (Path(folder)/d).is_symlink()
                   and _kind(Path(folder)/d, directory=True)]
        for name in files:
            path = Path(folder)/name
            if name.startswith(".") or name.startswith("CONTEXT.") or path.is_symlink():
                continue
            if _kind(path):
                items.append(path.relative_to(root).as_posix())
    return sorted(items, key=str.casefold)


def import_document(workspace, owner, name, encoded):
    if (not re.fullmatch(r"[\w -][\w .()-]{0,170}\.(?:md|txt|pdf|csv|png|jpe?g|docx|xlsx)", name, re.I)
            or PureWindowsPath(name).is_reserved()):
        raise GraphError("Choose a document with a simple filename and supported extension.")
    data = base64.b64decode(encoded, validate=True)
    root = workspace._node(owner)
    dest = root / "reference-files"
    if not _kind(dest, directory=True):
        dest.mkdir()
    _write(dest / name, None, data)
    return "reference-files/" + name
