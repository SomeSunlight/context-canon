"""Deterministic headless import observations; no acceptance, writes or network."""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath

from .dependency_core import GraphError
from .package import compiled_package, export_digest, exported_resource_files
from .parser import ContextCanonError
from .snapshot_packages import PackageBinding


def _digest(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":")).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class MonitorRoute:
    consumer_scope: str
    consumer_path: str
    provider_id: str
    provider_scope: str
    provider_path: str

    def __post_init__(self):
        for s in (self.consumer_scope, self.provider_id, self.provider_scope):
            if not isinstance(s, str) or not s.strip() or s != s.strip():
                raise GraphError("Invalid monitor route identity")
        for p in (self.consumer_path, self.provider_path):
            if (not isinstance(p, str) or not p or p.startswith("/") or "\\" in p or ":" in p
                    or PurePosixPath(p).as_posix() != p
                    or (p != "." and any(part in ("", ".", "..") for part in p.split("/")))):
                raise GraphError("Monitor routes require exact repository-relative Node paths")

    @property
    def key(self):
        return self.consumer_scope, self.consumer_path, self.provider_id


def _projection(package, relationship):
    if relationship == "reference":
        # References expose Topics and their Resource bytes, not normative Rules.
        package = replace(package, rules=(), removed_rules=(), imports=())
    return export_digest(package)


def _changes(before, after, relationship):
    def entries(package):
        result = {}
        if relationship == "parent":
            for r in package.rules:
                result["rule", r.origin_node_id, r.id] = _digest(asdict(r))
            for r in package.removed_rules:
                result["removal", r.origin_node_id, r.rule_id + "@" + r.removed_by_node_id] = _digest(asdict(r))
        for t in package.topics:
            result["topic", t.origin_node_id, t.id] = _digest(asdict(t))
        for f in exported_resource_files(package):
            result["resource-file", package.metadata.id, f.path] = f.sha256
        return result
    old, new = entries(before), entries(after)
    return [{"kind": k[0], "origin": k[1], "id": k[2],
             "before": old.get(k), "after": new.get(k),
             "change": "added" if k not in old else "removed" if k not in new else "changed"}
            for k in sorted(old.keys() | new.keys()) if old.get(k) != new.get(k)]


def _local_target(node, ref, compiled):
    if getattr(ref, "has_transport", False):
        return None
    locator = Path(ref.locator)
    if locator.is_absolute() or "://" in ref.locator:
        return None
    try:
        root = (node.parsed.root / locator).resolve()
    except (OSError, RuntimeError):
        return None
    if root.name == "CONTEXT.md":
        root = root.parent
    if not root.is_relative_to(node.parsed.repo_root):
        return None
    return root if root in compiled else None


def reconcile(workspaces, *, unavailable=(), routes=()):
    """Explicit processing scope, independent of the personal Library.

    A local authored locator can identify an authorized Node in the same
    workspace. Across repositories/branches require a specific monitor route.
    Candidate observations are not review/transport provenance.
    """
    unavailable = tuple(unavailable)
    declared = set(workspaces) | {c.scope for c in unavailable}
    route_map = {}
    for route in routes:
        if not isinstance(route, MonitorRoute) or route.key in route_map:
            raise GraphError("Duplicate or invalid monitor route")
        if route.consumer_scope not in declared or route.provider_scope not in declared:
            raise GraphError("Monitor route exceeds explicit processing scope")
        route_map[route.key] = route
    coverage, observed = {}, {}
    for item in unavailable:
        if item.scope in coverage or item.scope in workspaces:
            raise GraphError("Duplicate processing scope")
        coverage[item.scope] = {"scope": item.scope, "availability": item.availability.value,
                                "reason": item.reason, "revision": None, "nodes": 0}
    for scope, w in sorted(workspaces.items()):
        try:
            compiled, revisions = w.observe()
            index = {p.relative_to(w.repo).as_posix(): n for p,n in compiled.items()}
            revs = {p.relative_to(w.repo).as_posix(): asdict(revisions[p]) for p in compiled}
            bindings = {p: asdict(PackageBinding.of(compiled_package(n))) for p,n in index.items()}
            revision = _digest({p: {"authority": revs[p], "binding": bindings[p]} for p in index})
            observed[scope] = (compiled, index, revs, bindings)
            coverage[scope] = {"scope": scope, "availability": "known", "reason": None,
                               "revision": revision, "nodes": len(index)}
        except (ContextCanonError, OSError, ValueError) as exc:
            coverage[scope] = {"scope": scope, "availability": "unavailable", "reason": str(exc),
                               "revision": None, "nodes": 0}
    rows, used_routes = [], set()
    for scope, (compiled, index, revisions, bindings) in sorted(observed.items()):
        for path, node in sorted(index.items()):
            if len(node.parsed.parents) != len(node.parent_packages) or len(node.parsed.sources) != len(node.source_packages):
                raise GraphError("Observed import package correspondence differs")
            deps = [(ref, package, "parent") for ref,package in zip(node.parsed.parents,node.parent_packages)]
            deps += [(ref,package,ref.relationship) for ref,package in zip(node.parsed.sources,node.source_packages)]
            for ref, accepted, relationship in deps:
                if accepted.metadata.id != ref.id:
                    raise GraphError("Observed accepted import identity mismatch")
                old = PackageBinding.of(accepted)
                old_projection = _projection(accepted, relationship)
                key = (scope, path, ref.id)
                route = route_map.get(key)
                candidate_scope, candidate_path, candidate = None, None, None
                reason = None
                if route is not None:
                    used_routes.add(key)
                    candidate_scope, candidate_path = route.provider_scope, route.provider_path
                    if candidate_scope in observed:
                        candidate = observed[candidate_scope][1].get(candidate_path)
                    if candidate is None:
                        reason = "Explicit candidate unavailable or outside observed Node scope"
                else:
                    local = _local_target(node, ref, compiled)
                    if local is not None:
                        candidate_scope, candidate = scope, compiled[local]
                        candidate_path = local.relative_to(node.parsed.repo_root).as_posix()
                    else:
                        reason = "No authorized current candidate at local locator or explicit monitor route"
                row = {"consumer": {"scope": scope, "path": path, "node_id": node.metadata.id,
                                    "name": node.metadata.name, "authority": revisions[path],
                                    "binding": bindings[path]},
                       "provider_id": ref.id, "relationship": relationship,
                       "accepted": asdict(old), "accepted_projection": old_projection,
                       "candidate": None, "candidate_projection": None, "state": "unknown",
                       "reason": reason, "version_conflict": False, "finding_id": None,
                       "implementation": "not-assessed", "changes": []}
                if candidate is not None:
                    if candidate.metadata.id != ref.id:
                        row["reason"] = "Candidate identity does not match exact import"
                    elif (candidate_scope, candidate_path) == (scope, path):
                        row["reason"] = "Self candidate is not a valid import observation"
                    else:
                        package = compiled_package(candidate)
                        binding = PackageBinding.of(package)
                        projection = _projection(package, relationship)
                        row["candidate"] = {"scope": candidate_scope, "path": candidate_path,
                                            "authority": observed[candidate_scope][2][candidate_path],
                                            "binding": asdict(binding), "provenance": "observed-not-reviewed"}
                        row["candidate_projection"] = projection
                        row["version_conflict"] = old.version == binding.version and old != binding
                        row["reason"] = None
                        if binding == old:
                            row["state"] = "exact"
                        elif projection == old_projection:
                            row["state"] = "unchanged-relevant-projection"
                        else:
                            row["state"] = "review-required"
                            row["finding_id"] = "F-" + _digest([node.metadata.id, ref.id, relationship,
                                                               old_projection, projection])
                            row["changes"] = _changes(accepted, package, relationship)
                            if not row["changes"]:
                                row["changes"] = [{"kind": "export-metadata", "origin": ref.id,
                                                   "id": ref.id, "before": old_projection,
                                                   "after": projection, "change": "changed"}]
                rows.append(row)
    for key in route_map.keys() - used_routes:
        if key[0] in observed:
            raise GraphError("Monitor route does not name an observed direct import: " + repr(key))
    rows.sort(key=lambda r:(r["consumer"]["scope"],r["consumer"]["path"],r["provider_id"],r["relationship"]))
    coverage = [v for _,v in sorted(coverage.items())]
    result = {"schema": "contextcanon/reconciliation-observation/v1", "coverage": coverage, "imports": rows,
              "complete_within_declared_scope": all(c["availability"]=="known" for c in coverage)
              and all(r["state"]!="unknown" for r in rows)}
    return {**result, "revision": _digest(result)}


def render_reconciliation(result):
    lines = ["# Local change observation", "",
             "Read-only potential findings; neither acceptance nor implementation evidence.", "",
             "Revision: " + result["revision"], "",
             "Coverage complete within declared scope: " + str(result["complete_within_declared_scope"]).lower(), "",
             "## Processing coverage", ""]
    for row in result["coverage"]:
        lines.append(f"- {row['scope']}: {row['availability']} ({row['nodes']} Nodes)"
                     + (f" — {row['reason']}" if row["reason"] else ""))
    lines.extend(["", "## Direct import observations", ""])
    for row in result["imports"]:
        c = row["consumer"]
        lines.append(f"- {c['scope']}/{c['path']} · {row['relationship']} · {row['provider_id']}: {row['state']}"
                     + (" (provider version conflict)" if row["version_conflict"] else ""))
        if row["finding_id"]:
            lines.append("  - " + row["finding_id"] + " · implementation not assessed")
        if row["reason"]:
            lines.append("  - " + row["reason"])
    return "\n".join(lines) + "\n"
