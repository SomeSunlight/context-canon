"""Explicit one-file repair of a retained package from an exact donor (#133)."""

from __future__ import annotations

import hashlib
from pathlib import Path, PurePosixPath

from .package import PACKAGE_MANIFEST_PATH, load_package, load_package_files
from .parser import ContextCanonError, find_repo_root
from .typed_workspace import _canonical, _kind, _read, _write
from .version_store import TOKEN_LENGTHS, library_root, package_key


def _regular(path):
    for parent in reversed(path.absolute().parents):
        _kind(parent, directory=True)
    value = _read(path)
    if value is None:
        raise ContextCanonError(f"Missing recovery input: {path}")
    return value


def _identity(data):
    return {"sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}


def recover_file(root, relative, donor, *, apply=False, expected=None):
    """Verify the entire proposed package before replacing the one reviewed preimage."""
    manifest = _regular(root / PACKAGE_MANIFEST_PATH)
    root = root.resolve()
    repository = find_repo_root(root)
    if root.parent != library_root(repository) or len(root.name) not in TOKEN_LENGTHS:
        raise ContextCanonError("Select one retained package in this repository's version library")
    path = PurePosixPath(relative)
    if (not path.parts or path.is_absolute() or relative != path.as_posix()
            or any(part in {".", ".."} for part in path.parts) or "\\" in relative or ":" in relative
            or relative == PACKAGE_MANIFEST_PATH):
        raise ContextCanonError("Select a manifest-bound package artifact")
    contents = {}
    def collect(directory):
        _kind(directory, directory=True)
        for child in directory.iterdir():
            if child.is_dir():
                collect(child)
            else:
                contents[child.relative_to(root).as_posix()] = _regular(child)
    collect(root)
    if relative not in contents:
        raise ContextCanonError("Selected retained artifact is missing")
    before = contents[relative]
    replacement = _regular(Path(donor))
    contents[relative] = replacement
    package = load_package_files(contents)
    if not package_key(package).startswith(root.name):
        raise ContextCanonError("Verified package identity differs from the retained locator")
    plan = {"schema": "contextcanon/retained-file-recovery/v1", "node": package.metadata.id,
            "version": package.metadata.version, "normalized_digest": package.normalized_digest,
            "package_digest": package.package_digest, "manifest": _identity(manifest),
            "target": root.relative_to(repository).as_posix() + "/" + relative,
            "before": _identity(before), "replacement": _identity(replacement)}
    revision = _identity(_canonical(plan))["sha256"]
    if apply:
        if revision != expected or _regular(root / PACKAGE_MANIFEST_PATH) != manifest:
            raise ContextCanonError("Recovery requires the exact current preview")
        _write(root / relative, before, replacement)
        if load_package(root) != package:
            raise ContextCanonError("Retained package changed during recovery")
    return {"plan": plan, "revision": revision, "applied": apply, "changed": apply and before != replacement}
