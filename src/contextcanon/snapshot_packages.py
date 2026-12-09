"""ContextCanon package adapter for immutable Snapshot Engine material.

The generic byte store knows nothing about Node semantics or acceptance.
This adapter validates package content with the existing package validator,
then checks the caller's full reviewed identity on every resolution.
"""
from __future__ import annotations

from dataclasses import dataclass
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


class SnapshotPackageResolver:
    """Explicit consumer-scoped revision index, not an acceptance mechanism."""

    def __init__(self, store: LocalObjectStore,
                 revisions: Mapping[tuple[Path, PackageBinding], ObjectRef]):
        self.store = store
        self._revisions = {(path.resolve(), binding): revision
                           for (path, binding), revision in revisions.items()}
        if len(self._revisions) != len(revisions):
            raise SnapshotError("Aliased consumer roots in package snapshot index")

    def __call__(self, consumer: Path, dependency: PackageDependency | SourceRef | ParentRef):
        if dependency.normalized_digest is None or dependency.package_digest is None:
            raise SnapshotError("Snapshot resolution requires an exact dependency binding")
        binding = PackageBinding(dependency.id, dependency.version,
                                 dependency.normalized_digest, dependency.package_digest)
        revision = self._revisions.get((consumer.resolve(), binding))
        if revision is None:
            raise SnapshotError(f"No sealed package revision for consumer {consumer}: {binding.node_id}")
        return resolve_package(self.store, revision, binding)


def seal_package_directory(store: LocalObjectStore, root: Path,
                           binding: PackageBinding) -> ObjectRef:
    """Capture an existing exact package without publishing or accepting it."""
    package = load_package(root)
    if PackageBinding.of(package) != binding:
        raise SnapshotError("Package directory does not match required binding")
    files = {path: (root / path).read_bytes()
             for path in (PACKAGE_MANIFEST_PATH, *(f.path for f in package.files))}
    return seal_package(store, files, binding)
