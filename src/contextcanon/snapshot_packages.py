"""ContextCanon package adapter for immutable Snapshot Engine material.

The generic byte store knows nothing about Node semantics or acceptance.
This adapter validates package content with the existing package validator,
then checks the caller's full reviewed identity on every resolution.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from .model import CompiledPackage
from .package import load_package_files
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
