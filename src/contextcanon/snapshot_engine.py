"""Local immutable byte objects for the MVR Snapshot Engine.

No Node semantics, acceptance, remote fetch, working-tree mutation or garbage
collection. The caller explicitly chooses an authorized store. A cooperative
local filesystem is assumed; this is not a sandbox against hostile processes.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import tempfile
from typing import Mapping

SCHEMA = "contextcanon/snapshot/v1"
_DIGEST = re.compile(r"[0-9a-f]{64}")


class SnapshotError(ValueError):
    """Missing, corrupt, invalid or unavailable immutable material."""


@dataclass(frozen=True)
class ObjectRef:
    sha256: str
    size: int

    def __post_init__(self) -> None:
        if not isinstance(self.sha256, str) or not _DIGEST.fullmatch(self.sha256):
            raise SnapshotError("Invalid SHA-256 object identity")
        if type(self.size) is not int or self.size < 0:
            raise SnapshotError("Invalid object byte length")

    @classmethod
    def of(cls, content: bytes) -> ObjectRef:
        if not isinstance(content, bytes):
            raise TypeError("Immutable objects require bytes")
        return cls(hashlib.sha256(content).hexdigest(), len(content))


def _regular(path: Path, *, directory: bool = False) -> bool:
    """Reject links and Windows reparse points instead of following them."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
        raise SnapshotError(f"Redirected object-store path: {path}")
    if not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)):
        raise SnapshotError(f"Unexpected object-store entry type: {path}")
    return True


def _directory(path: Path) -> None:
    if not _regular(path, directory=True):
        try:
            path.mkdir()
        except FileExistsError:
            pass
        if not _regular(path, directory=True):
            raise SnapshotError(f"Missing object-store directory: {path}")


class LocalObjectStore:
    """Explicit local storage; full digest is identity, path is a locator.

    An existing authorized root is required. Reads never create directories.
    Publication uses an atomic, non-replacing hard link to a fully written
    same-directory staging file. Filesystems without this primitive fail closed.
    An interrupted write may leave an unreferenced object/staging file; neither
    automatic deletion nor partial publication of a snapshot reference occurs.
    """

    def __init__(self, root: Path):
        root = Path(root)
        if not _regular(root, directory=True):
            raise SnapshotError(f"Object-store root must already exist: {root}")
        self.root = root.resolve(strict=True)

    def _path(self, ref: ObjectRef, *, create: bool = False) -> Path:
        if not _regular(self.root, directory=True):
            raise SnapshotError("Object-store root is unavailable")
        base = self.root / "objects"
        shard = base / ref.sha256[:2]
        for directory in (base, shard):
            if create:
                _directory(directory)
            elif not _regular(directory, directory=True):
                raise SnapshotError(f"Missing object {ref.sha256}")
        return shard / ref.sha256[2:]

    def read(self, ref: ObjectRef) -> bytes:
        path = self._path(ref)
        if not _regular(path):
            raise SnapshotError(f"Missing object {ref.sha256}")
        try:
            content = path.read_bytes()
        except OSError as exc:
            raise SnapshotError(f"Cannot read object {ref.sha256}: {exc}") from exc
        if ObjectRef.of(content) != ref:
            raise SnapshotError(f"Corrupt object {ref.sha256}")
        return content

    def put(self, content: bytes) -> ObjectRef:
        ref = ObjectRef.of(content)
        path = self._path(ref, create=True)
        if _regular(path):
            self.read(ref)
            return ref
        fd, temporary_name = tempfile.mkstemp(prefix=".stage-", dir=path.parent)
        temporary = Path(temporary_name)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            if ObjectRef.of(temporary.read_bytes()) != ref:
                raise SnapshotError("Staged object failed verification")
            try:
                os.link(temporary, path)
            except FileExistsError:
                # A cooperative concurrent writer may have published the same
                # digest. Never replace an existing entry, even if corrupt.
                pass
            self.read(ref)
        except OSError as exc:
            raise SnapshotError(f"Cannot publish object {ref.sha256}: {exc}") from exc
        finally:
            temporary.unlink(missing_ok=True)
        return ref


def _logical_path(path: str) -> str:
    # Logical relative POSIX names, not OS destinations. Do not normalize away
    # authored spelling or silently alias two entries.
    if (not isinstance(path, str) or not path or "\\" in path or "\0" in path
            or ":" in path or path.startswith("/")
            or any(part in {"", ".", ".."} for part in path.split("/"))
            or PurePosixPath(path).as_posix() != path):
        raise SnapshotError(f"Invalid snapshot logical path: {path!r}")
    return path


@dataclass(frozen=True)
class SnapshotEntry:
    path: str
    object: ObjectRef

    def __post_init__(self) -> None:
        _logical_path(self.path)
        if not isinstance(self.object, ObjectRef):
            raise SnapshotError("Snapshot entry requires an ObjectRef")


@dataclass(frozen=True)
class Snapshot:
    entries: tuple[SnapshotEntry, ...]

    def __post_init__(self) -> None:
        if type(self.entries) is not tuple or any(
            not isinstance(entry, SnapshotEntry) for entry in self.entries
        ):
            raise SnapshotError("Snapshot requires immutable typed entries")
        paths = [entry.path for entry in self.entries]
        if paths != sorted(set(paths)):
            raise SnapshotError("Snapshot paths must be unique and sorted")
        all_paths = set(paths)
        if any("/".join(path.split("/")[:i]) in all_paths
               for path in paths for i in range(1, len(path.split("/")))):
            raise SnapshotError("Snapshot path is both a file and a directory")

    def encode(self) -> bytes:
        data = {"schema": SCHEMA, "entries": [
            {"path": e.path, "sha256": e.object.sha256, "size": e.object.size}
            for e in self.entries
        ]}
        return (json.dumps(data, ensure_ascii=False, sort_keys=True,
                           separators=(",", ":")) + "\n").encode("utf-8")

    @classmethod
    def decode(cls, content: bytes) -> Snapshot:
        try:
            raw = json.loads(content)
            if (not isinstance(raw, dict) or set(raw) != {"schema", "entries"}
                    or raw["schema"] != SCHEMA or not isinstance(raw["entries"], list)):
                raise SnapshotError("Unsupported snapshot manifest")
            entries = []
            for e in raw["entries"]:
                if not isinstance(e, dict) or set(e) != {"path", "sha256", "size"}:
                    raise SnapshotError("Invalid snapshot manifest entry")
                entries.append(SnapshotEntry(e["path"], ObjectRef(e["sha256"], e["size"])))
            result = cls(tuple(entries))
            # Reject alternate serialization, duplicate JSON keys and ambiguity.
            if result.encode() != content:
                raise SnapshotError("Snapshot manifest is not canonical")
            return result
        except (UnicodeError, TypeError, json.JSONDecodeError) as exc:
            raise SnapshotError("Invalid snapshot manifest encoding") from exc


def capture(store: LocalObjectStore, files: Mapping[str, bytes]) -> ObjectRef:
    """Seal exact supplied bytes; publish the manifest only after all objects."""
    entries = tuple(SnapshotEntry(path, ObjectRef.of(content))
                    for path, content in sorted(files.items()))
    snapshot = Snapshot(entries)  # validate the complete structure before writes
    for e in entries:
        if store.put(files[e.path]) != e.object:
            raise SnapshotError("Snapshot input changed during capture")
    return store.put(snapshot.encode())


def restore(store: LocalObjectStore, revision: ObjectRef) -> dict[str, bytes]:
    """Resolve exact local bytes or fail closed; never write a working tree."""
    snapshot = Snapshot.decode(store.read(revision))
    return {entry.path: store.read(entry.object) for entry in snapshot.entries}
