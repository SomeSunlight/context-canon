"""Exact historical Resource baselines, independent of live generated outputs.

A checkpoint captures validated compiled packages, not a new accepted pin.
The latest pointer is explicit; earlier content-addressed records are retained.
A missing or ambiguous baseline never implies a Resource identity.
"""
from __future__ import annotations

from dataclasses import asdict

from .package import artifact_files, compiled_package
from .resources import _package_dependencies, _git_repository_paths, _live_dependencies
from .snapshot_engine import ObjectRef
from .snapshot_packages import PackageBinding, seal_package, resolve_package
from .typed_acceptance import _decode, _ref
from .typed_nodes import NODE_FILE, TypedNodeError
from .typed_workspace import _canonical, _read, _write

POINTER = "resource-baseline.json"
SCHEMA = "contextcanon/resource-baseline/v1"


def seal_baseline(w, receipt, compiled):
    """Seal each Node's verified exact compiled package as observation evidence."""
    entries = {}
    for root, node in sorted(compiled.items()):
        binding = PackageBinding.of(compiled_package(node))
        revision = seal_package(w.store, artifact_files(node), binding)
        entries[root.relative_to(w.repo).as_posix()] = {
            "binding": asdict(binding), "snapshot": asdict(revision)}
    value = {"schema": SCHEMA, "conversion": asdict(ObjectRef.of(receipt.encode())),
             "packages": entries}
    encoded = _canonical(value)
    ref = w.store.put(encoded)
    return ref


def set_baseline(w, receipt, ref):
    """Commit a pointer only after verifying complete sealed evidence."""
    _baseline(w, receipt, ref)
    path = w.control / POINTER
    content = _canonical(asdict(ref))
    _write(path, _read(path), content)


def _baseline(w, receipt, ref=None):
    if ref is None:
        raw = _read(w.control / POINTER)
        if raw is None:
            raise TypedNodeError("No historical Resource baseline; checkpoint a valid build first")
        import json
        try:
            ref = _ref(json.loads(raw))
        except (ValueError, TypeError) as exc:
            raise TypedNodeError("Invalid Resource baseline pointer") from exc
        if raw != _canonical(asdict(ref)):
            raise TypedNodeError("Invalid Resource baseline pointer")
    value = _decode(w.store.read(ref), ("conversion", "packages"), SCHEMA)
    if (value["conversion"] != asdict(ObjectRef.of(receipt.encode()))
            or set(value["packages"]) != set(w.paths)):
        raise TypedNodeError("Historical Resource baseline scope or conversion mismatch")
    return ref, value["packages"]


def checkpoint(w, *, write_through=False):
    with w._locked(write_through=write_through):
        receipt = w._receipt()
        authorities, revisions, registry = w._active_inputs(receipt)
        compiled = w._compile(authorities, registry)
        ref = seal_baseline(w, receipt, compiled)
        if w._load(receipt)[1] != revisions:
            raise TypedNodeError("Authority changed during Resource checkpoint")
        # Resources are cooperative inputs; compare a fresh full compilation.
        from .typed_acceptance import _fingerprint
        if _fingerprint(w, compiled, revisions) != _fingerprint(w, w._compile(authorities, registry), revisions):
            raise TypedNodeError("Resource bytes changed during checkpoint")
        set_baseline(w, receipt, ref)
        return {"status": "checkpointed", "baseline": asdict(ref), "nodes": len(compiled)}


def uses(w, authorities):
    """All authored direct Resource references, grouped by physical locator."""
    result = {}
    for root, node in sorted(authorities.items()):
        for topic in node.topics:
            for t in topic.targets:
                if t.kind != "resource":
                    continue
                physical = (root / t.locator).resolve()
                if not physical.is_relative_to(w.repo):
                    raise TypedNodeError("Resource escapes authorized repository")
                result.setdefault(physical.relative_to(w.repo).as_posix(), set()).add(
                    (root.relative_to(w.repo).as_posix(), node.metadata.id, t.resource_id))
    return result


def historical(w, receipt, authorities, old, *, ref=None):
    """Every semantic owner must prove one exact previous ID, path and closure."""
    ref, entries = _baseline(w, receipt, ref)
    affected = uses(w, authorities).get(old, set())
    if not affected or any(identity is None for _, _, identity in affected):
        raise TypedNodeError("Historical reconciliation requires registered Resource identities")
    evidence = []
    for rel, node_id, identity in sorted(affected):
        entry = entries[rel]
        binding = PackageBinding(**entry["binding"])
        package, files = resolve_package(w.store, _ref(entry["snapshot"]), binding)
        if package.metadata.id != node_id:
            raise TypedNodeError("Historical Resource owner identity changed")
        paths = {t.locator for topic in package.topics if topic.origin_node_id == node_id
                 for t in topic.targets if t.kind == "resource" and t.resource_id == identity}
        if len(paths) != 1:
            raise TypedNodeError("Historical Resource identity is missing or ambiguous")
        path = next(iter(paths))
        origins = {o.repo_path for o in package.resource_origins
                   if o.path == path and o.node_id == node_id}
        if origins != {old}:
            raise TypedNodeError("Historical Resource locator does not match authored locator")
        content = files[path]
        deps = _package_dependencies(w._node(rel), package, path, contents=files)
        evidence.append((content, deps))
    content, deps = evidence[0]
    if any(item != (content, deps) for item in evidence[1:]):
        raise TypedNodeError("Historical Resource owners disagree on exact bytes or closure")
    return ref, content, deps


def status(w):
    """Headless discovery; no compile of the missing live Resource is required.

    Candidate matches are not acceptance. Explicit review/apply is required
    even when only one exact candidate exists.
    """
    from .typed_resources import _complete_scope, _path, _paths
    from .parser import ContextCanonError
    with w._locked():
        receipt = w._receipt()
        authorities, _, _ = w._active_inputs(receipt)
        _complete_scope(w)
        paths = sorted(set(_git_repository_paths(w.repo)))
        rows = []
        for old, affected in sorted(uses(w, authorities).items()):
            source = _path(w, old)
            current = _read(source)
            row = {"path": old, "owners": [{"node": p, "node_id": n, "resource_id": i}
                                          for p, n, i in sorted(affected, key=lambda x: (x[0], x[1], x[2] or ""))],
                   "state": "present" if current is not None else "missing",
                   "revision": asdict(ObjectRef.of(current)) if current is not None else None,
                   "baseline": None, "candidates": []}
            if any(i is None for _, _, i in affected):
                row["state"] = "unregistered"
                rows.append(row)
                continue
            try:
                ref, content, deps = historical(w, receipt, authorities, old)
            except ContextCanonError as exc:
                row["reason"] = str(exc)
                row["state"] = "missing-unverified" if current is None else "present-unverified"
                rows.append(row)
                continue
            row["baseline"] = {"record": asdict(ref), "resource": asdict(ObjectRef.of(content))}
            if current is not None:
                row["state"] = "unchanged" if current == content else "changed"
            else:
                for rel in paths:
                    if rel == old:
                        continue
                    try:
                        candidate = _path(w, rel)
                        if not candidate.is_file() or candidate.stat().st_size != len(content):
                            continue
                        if _read(candidate) != content:
                            continue
                        _paths(w, old, rel)
                        if _live_dependencies(w.repo, candidate) != deps:
                            continue
                    except (ContextCanonError, OSError):
                        continue
                    row["candidates"].append(rel)
                count = len(row["candidates"])
                row["state"] = "move-candidate" if count == 1 else "ambiguous" if count else "missing"
            rows.append(row)
        return {"schema": "contextcanon/resource-status/v1", "coverage": "explicit-repository",
                "resources": rows}
