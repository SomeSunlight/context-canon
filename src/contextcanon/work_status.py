"""Shared current work projection and explicit, owner-local reconciliation cycle."""
from __future__ import annotations

import json
from pathlib import Path

from . import artifact_tracker, import_findings
from .dependency_core import GraphError
from .graph_cli import _mapping
from .reconciliation import MonitorRoute, reconcile, _digest
from .snapshot_engine import ObjectRef
from .typed_nodes import TypedNodeError
from .parser import ContextCanonError
from .typed_workspace import _kind, _read, _write


def load_routes(path):
    if path is None:
        return ()
    values = json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=_mapping)
    if not isinstance(values, list):
        raise GraphError("Monitor routes must be a JSON array")
    try:
        return tuple(MonitorRoute(**v) for v in values)
    except TypeError as exc:
        raise GraphError("Invalid monitor route fields") from exc


def observe(workspaces, scope, *, unavailable=(), routes=()):
    if scope not in workspaces:
        raise GraphError("Owner is not an explicitly authorized local processing scope")
    unavailable, routes = tuple(unavailable), tuple(routes)
    report = reconcile(workspaces, unavailable=unavailable, routes=routes)
    coverage, rows = import_findings.scoped(report, scope)
    w = workspaces[scope]
    imports = import_findings.status(w, report, scope)
    artifacts, artifact_error = None, None
    if coverage["availability"] == "known":
        try:
            artifacts = artifact_tracker.observe(w)
        except (ContextCanonError, OSError, ValueError) as exc:
            artifact_error = "Artifact observation unavailable: " + str(exc)
    else:
        artifact_error = "Owner unavailable; no current artifact assessment asserted"
    repeat = reconcile(workspaces, unavailable=unavailable, routes=routes)
    if import_findings.scoped(repeat, scope) != (coverage, rows):
        raise TypedNodeError("Processing scope changed during work observation; refresh again")
    result = {"schema": "contextcanon/work-status/v1", "owner": scope,
              "coverage": coverage["availability"], "imports": imports, "artifacts": artifacts,
              "artifact_error": artifact_error,
              "complete": imports["complete"] and artifacts is not None and
                          all(r["status"] != "unknown" for r in artifacts["tracks"])}
    return {**result, "revision": _digest(result)}


def _expected(view, key, expected):
    value = view[key]["ledger_revision"]
    actual = ObjectRef(**value) if value is not None else None
    if actual != expected:
        raise TypedNodeError("Stale " + key + " ledger revision; inspect current work status")


def record(workspaces, scope, *, expected_imports, expected_artifacts, unavailable=(), routes=(), write_through=False):
    """Record two independently revision-bound local ledgers, never fake atomicity.

    A failed second step can leave the first ledger recorded. Both operations
    are idempotent; inspect current revisions and explicitly retry.
    """
    unavailable, routes = tuple(unavailable), tuple(routes)
    before = observe(workspaces, scope, unavailable=unavailable, routes=routes)
    if before["coverage"] != "known" or before["artifacts"] is None:
        raise TypedNodeError("Work observation unavailable; no cycle written")
    _expected(before, "imports", expected_imports)
    _expected(before, "artifacts", expected_artifacts)
    imports = import_findings.refresh(workspaces, scope, expected=expected_imports,
                                      unavailable=unavailable, routes=routes, write_through=write_through)
    try:
        artifacts = artifact_tracker.refresh(workspaces[scope], expected=expected_artifacts, write_through=write_through)
        after = observe(workspaces, scope, unavailable=unavailable, routes=routes)
        if (after["imports"] != imports or after["artifacts"] != artifacts or
                after["imports"]["stale"]):
            raise TypedNodeError("Observation changed after recording")
    except (ContextCanonError, OSError, ValueError) as exc:
        raise TypedNodeError("Incomplete reconciliation cycle: import ledger recorded; inspect current revisions and retry: " + str(exc)) from exc
    return after


def _ledger_ref(view, name):
    revision = view[name]["ledger_revision"]
    return None if revision is None else ObjectRef(**revision)


def record_many(workspaces, owners, *, unavailable=(), routes=(), write_through=False):
    """Explicit selected owners, one preflight, independently committed cycles.

    The caller grants writes to exactly these owners. Provider observation alone
    never authorizes mutation. Observe optimistic ledger revisions before the
    first write; each owner rechecks its own revisions at its normal lock seam.
    No distributed transaction or implicit retry.
    """
    owners, unavailable, routes = tuple(owners), tuple(unavailable), tuple(routes)
    if not owners or len(set(owners)) != len(owners) or not set(owners) <= workspaces.keys():
        raise GraphError("Multi-owner cycle requires unique explicitly authorized local owners")
    ordered = sorted(owners)
    options = {"unavailable": unavailable, "routes": routes}
    before = {owner: observe(workspaces, owner, **options) for owner in ordered}
    for owner, view in before.items():
        if view["coverage"] != "known" or view["artifacts"] is None:
            raise TypedNodeError("Owner unavailable before multi-owner cycle: " + owner)
    completed = []
    for owner in ordered:
        try:
            record(workspaces, owner, expected_imports=_ledger_ref(before[owner], "imports"),
                   expected_artifacts=_ledger_ref(before[owner], "artifacts"),
                   write_through=write_through, **options)
            completed.append(owner)
        except (ContextCanonError, OSError, ValueError) as exc:
            raise TypedNodeError("Incomplete multi-owner reconciliation; completed owners: "
                                 + (", ".join(completed) or "none")
                                 + "; failed owner: " + owner
                                 + "; inspect current revisions and retry explicitly: " + str(exc)) from exc
    # Return fresh observations, not cached results from earlier owners.
    result = {"schema": "contextcanon/multi-owner-work/v1", "operation": "cycle",
              "owners": {owner: observe(workspaces, owner, **options) for owner in ordered},
              "coverage": reconcile(workspaces, **options)["coverage"]}
    return {**result, "revision": _digest(result)}


def check_many(workspaces, *, unavailable=(), routes=()):
    """Read-only freshness gates across the declared processing configuration."""
    options = {"unavailable": tuple(unavailable), "routes": tuple(routes)}
    coverage = reconcile(workspaces, **options)["coverage"]
    owners = {}
    for row in coverage:
        owner = row["scope"]
        if row["availability"] == "known" and owner in workspaces:
            owners[owner] = check(workspaces[owner], observe(workspaces, owner, **options))
        else:
            owners[owner] = {"owner": owner, "ok": False, "coverage_complete": False,
                             "reason": row["reason"] or "Owner unavailable"}
    result = {"schema": "contextcanon/multi-owner-work/v1", "operation": "check",
              "owners": owners, "coverage": coverage,
              "ok": bool(owners) and all(view["ok"] for view in owners.values())}
    return {**result, "revision": _digest(result)}


def render_many(result):
    lines = ["# Processing scope — " + result["operation"], "",
             "Revision: " + result["revision"], "", "## Declared coverage", ""]
    for row in result["coverage"]:
        lines.append(f"- {row['scope']}: {row['availability']} ({row['nodes']} Nodes)")
    lines.append("")
    for owner, value in result["owners"].items():
        lines.extend(["## " + owner, ""])
        if result["operation"] == "cycle":
            lines.append(render(value))
        elif "observation" in value:
            lines.append(render_check(value))
        else:
            lines.append("Unavailable: " + value["reason"])
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render(view):
    return ("# Local work status\n\n"
            "Generated operational projection; not normative Context or work authority.\n\n"
            "Work observation: " + view["revision"] + "\n\n"
            "Owner: " + view["owner"] + " · Coverage: " + view["coverage"] + "\n\n"
            + import_findings.render(view["imports"]) + "\n"
            + (artifact_tracker.render(view["artifacts"]) if view["artifacts"] is not None
               else "## Artifact status unavailable\n\n" + str(view["artifact_error"]) + "\n"))


MARKER = b"<!-- contextcanon:generated-work-status/v1 -->\n"


def materialize(w, view, *, expected):
    """Fixed optional owner-local output, never manual STATE/PLAN.

    The exact observed revision is visible, not a claim of ongoing freshness.
    """
    if view["coverage"] != "known" or view["artifacts"] is None:
        raise TypedNodeError("Refusing publication of unavailable work status")
    directory = w.repo / ".context"
    with w._locked():
        if not _kind(directory, directory=True):
            directory.mkdir()
        path = directory / "work-status.md"
        old = _read(path)
        if old is not None and not old.startswith(MARKER):
            raise TypedNodeError("Refusing unmanaged work-status.md")
        if (ObjectRef.of(old) if old is not None else None) != expected:
            raise TypedNodeError("Stale generated work-status revision")
        content = MARKER + render(view).encode("utf-8")
        _write(path, old, content)
        return {"path": ".context/work-status.md", "sha256": ObjectRef.of(content).sha256,
                "size": len(content), "observation": view["revision"]}

def check(w, view):
    """Read-only gate over a fresh observation; absent optional output is not drift."""
    with w._locked():
        directory = w.repo / ".context"
        actual = _read(directory / "work-status.md") if _kind(directory, directory=True) else None
    expected = MARKER + render(view).encode("utf-8")
    output = ("absent" if actual is None else "unmanaged" if not actual.startswith(MARKER)
              else "current" if actual == expected else "stale")
    missing = sorted(row["spec"]["id"] for row in (view["artifacts"] or {}).get("tracks", [])
                     if not row["persisted"] and all(v["state"] != "unknown" for v in row["current"].values()))
    imports_stale = view["imports"]["stale"]
    return {"schema": "contextcanon/work-check/v1", "owner": view["owner"],
            "observation": view["revision"], "coverage_complete": view["complete"],
            "imports_stale": imports_stale, "missing_artifact_observations": missing,
            "optional_output": output, "ok": (view["complete"] and not imports_stale and not missing
                                              and output in ("absent", "current"))}


def render_check(result):
    return ("# Local work check\n\n"
            "Observation: " + result["observation"] + "\n\n"
            "Coverage complete: " + str(result["coverage_complete"]).lower() + "\n"
            "Import observations stale: " + str(result["imports_stale"]).lower() + "\n"
            "Missing artifact observations: " + (", ".join(result["missing_artifact_observations"]) or "none") + "\n"
            "Optional generated work status: " + result["optional_output"] + "\n"
            "Check: " + ("pass" if result["ok"] else "review required") + "\n")
