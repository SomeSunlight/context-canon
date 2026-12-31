"""Explicit external package review input, without network or publication.

For Git sources use the existing clean-checkout provenance resolver and read
the exact committed regular-file blobs, not transformed working-tree bytes.
The origin URL is a local observation, not cryptographic publisher identity.
"""
from __future__ import annotations

import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import tempfile

from .config import configured_source, load_project_config
from .git_transport import (resolve_git_package_provenance, _clone_location,
                            _configured_candidate_node_root, _GIT_SHA_RE)
from .package import PACKAGE_MANIFEST_PATH, load_package_files
from .snapshot_engine import ObjectRef
from .typed_nodes import DiscoveryLocation, TypedNodeError
from .typed_workspace import _kind


def _parts(value):
    if (not isinstance(value, str) or not value or "\\" in value or ":" in value
            or "\0" in value or any(p in ("", ".", "..") for p in value.split("/"))):
        raise TypedNodeError("Invalid candidate package file path")
    return PurePosixPath(value).parts


def _directory(path):
    path = path.absolute()
    current = Path(path.anchor)
    for part in path.parts[1:]:
        if part == "..":
            raise TypedNodeError("Use an explicit canonical candidate directory")
        current /= part
        if not _kind(current, directory=True):
            raise TypedNodeError("Candidate directory unavailable")
    return current.resolve(strict=True)


def _local_read(root, relative):
    current = root
    parts = _parts(relative)
    for part in parts[:-1]:
        current /= part
        if not _kind(current, directory=True):
            raise TypedNodeError("Candidate package directory missing")
    current /= parts[-1]
    if not _kind(current):
        raise TypedNodeError("Candidate package file missing")
    return current.read_bytes()


def _git(root, *args):
    try:
        result = subprocess.run(["git", "-C", str(root), *args], stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    except OSError as exc:
        raise TypedNodeError(f"Cannot inspect candidate Git objects: {exc}") from exc
    if result.returncode:
        raise TypedNodeError("Cannot read exact committed candidate package objects")
    return result.stdout


def _git_read(repository, commit, node_path, relative):
    _parts(relative)
    name = relative if node_path == "." else node_path + "/" + relative
    listing = _git(repository, "ls-tree", "-z", commit, "--", ":(literal)" + name)
    records = listing.rstrip(b"\0").split(b"\0")
    if len(records) != 1 or b"\t" not in records[0]:
        raise TypedNodeError("Candidate file is not uniquely committed")
    info, actual = records[0].split(b"\t", 1)
    mode, kind, oid = info.split()
    if (mode not in (b"100644", b"100755") or kind != b"blob"
            or actual.decode("utf-8") != name):
        raise TypedNodeError("Candidate package requires exact committed regular files")
    return _git(repository, "cat-file", "blob", oid.decode("ascii"))


def _local_context_paths(root):
    directory = root / "CONTEXT"
    if not _kind(directory, directory=True):
        return set()
    paths = set()
    def failed(exc):
        raise TypedNodeError(f"Cannot inspect candidate package file set: {exc}") from exc
    for folder, dirs, files in os.walk(directory, followlinks=False, onerror=failed):
        base = Path(folder)
        for name in dirs:
            _kind(base / name, directory=True)
        for name in files:
            path = base / name
            _kind(path)
            paths.add(path.relative_to(root).as_posix())
    return paths


def _git_context_paths(repository, commit, node_path):
    prefix = "" if node_path == "." else node_path + "/"
    listing = _git(repository, "ls-tree", "-r", "-z", commit, "--",
                   ":(literal)" + prefix + "CONTEXT")
    paths = set()
    for entry in listing.split(b"\0"):
        if not entry:
            continue
        info, actual = entry.split(b"\t", 1)
        mode, kind, _ = info.split()
        relative = actual.decode("utf-8")
        if (mode not in (b"100644", b"100755") or kind != b"blob"
                or not relative.startswith(prefix + "CONTEXT/")):
            raise TypedNodeError("Candidate package contains a redirected or unexpected committed file")
        paths.add(relative[len(prefix):])
    return paths


def import_locations(repo, node):
    """Read the legacy mappings only at an explicit, offline conversion boundary."""
    config = load_project_config(repo)
    rows = []
    for ref in (*node.parents, *node.sources):
        if not ref.is_pinned:
            continue
        configured = config.sources.get(ref.id)
        inline = None
        if getattr(ref, "has_transport", False):
            moving_ref = None if _GIT_SHA_RE.fullmatch(ref.transport_ref) else ref.transport_ref
            inline = DiscoveryLocation(ref.id, "git", ref.locator, ref.node_path, moving_ref)
        if configured is not None:
            repository = config.repositories[configured.repository]
            row = DiscoveryLocation(ref.id, repository.kind, repository.location, configured.node_path, repository.ref)
            if inline and ((row.kind, row.location, row.node_path) !=
                           (inline.kind, inline.location, inline.node_path)
                           or (inline.discovery_ref and row.discovery_ref and inline.discovery_ref != row.discovery_ref)):
                raise TypedNodeError(f"Conflicting inline and contextcanon.yaml discovery for {ref.id}; "
                                     "review and explicitly author the intended location in CONTEXT.node.yaml")
            if inline and row.discovery_ref is None:
                row = inline
        else:
            row = inline
        if row:
            row.validate()
            rows.append(row)
    return tuple(sorted(rows, key=lambda row: row.source_id))


def authored_policy(node, ref):
    row = next((row for row in node.discovery if row.source_id == ref.id), None)
    if row:
        return row.policy()
    return {"kind": "package", "location": ref.locator, "node_path": None, "discovery_ref": None}


def candidate_policy(repo, node, source_id):
    """Existing typed direct pin + existing central transport configuration."""
    refs = [r for r in (*node.parents, *node.sources) if r.id == source_id]
    if len(refs) != 1 or not refs[0].is_pinned:
        raise TypedNodeError("External candidate requires an existing exact direct pin")
    ref = refs[0]
    if node.discovery is not None:
        return authored_policy(node, ref)
    configured = configured_source(repo, source_id)
    if configured is not None:
        source, repository = configured
        return {"kind": repository.kind, "location": repository.location,
                "node_path": source.node_path, "discovery_ref": repository.ref}
    if getattr(ref, "has_transport", False):
        return {"kind": "git", "location": ref.locator,
                "node_path": ref.node_path, "discovery_ref": ref.transport_ref}
    return {"kind": "package", "location": ref.locator,
            "node_path": None, "discovery_ref": None}


def validate_provenance(node, package, evidence):
    """Validate sealed evidence structure independently of the source checkout."""
    if not isinstance(evidence, dict) or set(evidence) != {
        "kind", "policy", "commit", "package", "manifest"
    } or evidence["kind"] != "external":
        raise TypedNodeError("Invalid external review evidence")
    policy = evidence["policy"]
    if (not isinstance(policy, dict) or set(policy) != {"kind", "location", "node_path", "discovery_ref"}
            or policy["kind"] not in ("git", "local", "package")
            or not isinstance(policy["location"], str)):
        raise TypedNodeError("Invalid external candidate transport policy")
    if evidence["package"] != package.package_digest:
        raise TypedNodeError("External candidate evidence package mismatch")
    refs = [r for r in (*node.parents, *node.sources) if r.id == package.metadata.id]
    if len(refs) != 1 or not refs[0].is_pinned:
        raise TypedNodeError("External candidate does not match an exact direct pin")
    ref = refs[0]
    if node.discovery is not None and policy != authored_policy(node, ref):
        raise TypedNodeError("Candidate differs from authored discovery policy")
    commit = evidence["commit"]
    if policy["kind"] == "git":
        if (not isinstance(commit, str) or len(commit) != 40
                or any(c not in "0123456789abcdef" for c in commit)):
            raise TypedNodeError("Missing exact Git commit evidence")
    elif commit is not None or (getattr(ref, "has_transport", False) and
                                (node.discovery is None or policy["kind"] == "package")):
        raise TypedNodeError("Git transport requires verified Git candidate evidence")
    return commit


def read_external_candidate(repo, node, source_id, candidate):
    policy = candidate_policy(repo, node, source_id)
    root = _directory(candidate)
    commit = None
    if policy["kind"] == "git":
        provenance = resolve_git_package_provenance(root)
        if (provenance["locator"] != policy["location"]
                or provenance["node_path"] != policy["node_path"]):
            raise TypedNodeError("Candidate Git origin or Node path differs from authorized source")
        commit = provenance["ref"]
        repository = root
        for _ in PurePosixPath(provenance["node_path"]).parts:
            repository = repository.parent
        read = lambda path: _git_read(repository, commit, provenance["node_path"], path)
        actual_context_paths = _git_context_paths(repository, commit, provenance["node_path"])
    elif policy["kind"] == "local":
        location = Path(policy["location"]).expanduser()
        if not location.is_absolute():
            location = repo / location
        expected = (location / policy["node_path"]).resolve(strict=True)
        if root != expected:
            raise TypedNodeError("Candidate differs from configured local repository and Node path")
        read = lambda path: _local_read(root, path)
        actual_context_paths = _local_context_paths(root)
    else:
        read = lambda path: _local_read(root, path)
        actual_context_paths = _local_context_paths(root)
    raw = read(PACKAGE_MANIFEST_PATH)
    try:
        manifest = json.loads(raw)
        paths = [f["path"] for f in manifest["files"]]
    except (ValueError, TypeError, KeyError) as exc:
        raise TypedNodeError("Invalid candidate package manifest") from exc
    if (not all(isinstance(p, str) and (p in {"CONTEXT.md", ".context/resource-origins.json"}
                or p.startswith("CONTEXT/")) for p in paths)
            or len(paths) != len(set(paths))):
        raise TypedNodeError("Invalid candidate package file list")
    if actual_context_paths != {p for p in paths if p.startswith("CONTEXT/")}:
        raise TypedNodeError("Candidate package file set differs from manifest")
    files = {PACKAGE_MANIFEST_PATH: raw, **{path: read(path) for path in paths}}
    package = load_package_files(files)
    if package.metadata.id != source_id:
        raise TypedNodeError("Candidate package Node identity differs from authorized source")
    evidence = {"kind": "external", "policy": policy, "commit": commit,
                "package": package.package_digest,
                "manifest": {"sha256": ObjectRef.of(raw).sha256, "size": len(raw)}}
    validate_provenance(node, package, evidence)
    return package, files, evidence



def discover_external_candidate(repo, node, source_id, discovery_ref=None):
    """Explicit discovery through the existing transport, not legacy authoring.

    Temporary checkout is discarded only after its exact committed package
    bytes have been validated. No accepted pin or candidate carrier is written.
    """
    policy = candidate_policy(repo, node, source_id)
    if policy["kind"] == "package":
        raise TypedNodeError("Configure a Git or local repository for candidate discovery")
    if policy["kind"] == "local":
        if discovery_ref is not None:
            raise TypedNodeError("Discovery ref cannot be used for a configured local repository")
        location = Path(policy["location"]).expanduser()
        if not location.is_absolute():
            location = repo / location
        root = _configured_candidate_node_root(location, policy["node_path"], source_id)
        return read_external_candidate(repo, node, source_id, root)

    ref = discovery_ref
    if ref is None:
        ref = policy["discovery_ref"]
        # Legacy exact accepted SHA is not the default discovery branch.
        if node.discovery is None and configured_source(repo, source_id) is None and ref and _GIT_SHA_RE.fullmatch(ref):
            ref = None
    if not policy["location"] or policy["location"].startswith("-") or (ref and ref.startswith("-")):
        raise TypedNodeError("Invalid Git discovery location or ref")
    with tempfile.TemporaryDirectory(prefix="cct-") as temporary:
        checkout = Path(temporary).resolve() / "r"
        commit = _clone_location(policy["location"], checkout, ref)
        root = _configured_candidate_node_root(checkout, policy["node_path"], source_id)
        package, files, evidence = read_external_candidate(repo, node, source_id, root)
        if evidence["commit"] != commit or evidence["policy"] != policy:
            raise TypedNodeError("Candidate commit or transport policy changed during discovery")
        return package, files, evidence
