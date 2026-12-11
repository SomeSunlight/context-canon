"""Fresh, portable human/harness work brief; no agent or execution authority.

The brief carries exact current Context preview and explicit file revisions.
It is a bounded observation, not a distributed transaction or an exhaustive
working-tree inventory. The result contract is independent of Issue closure.
"""
from dataclasses import asdict

from . import work_records, work_status, artifact_tracker
from .application_api import ApplicationObservation
from .snapshot_engine import ObjectRef
from .typed_nodes import TypedNodeError


def _context(workspace, scope, owner):
    app = ApplicationObservation.load({scope: workspace})
    all_loaded = app.all_loaded()
    nodes = [n for n in app.contexts(all_loaded)["nodes"] if n["locator"] == owner]
    work_records.require(len(nodes) == 1, "Exact owning Context not observed")
    node = nodes[0]
    content = app.context_preview_bytes(app.current_context(node["address"]), node["address"])
    work_records.require(len(content) <= 512 * 1024, "Context exceeds portable brief bound; use targeted Context CLI")
    return {"address":node["address"], "revision":node["revision"],
            "preview_revision":asdict(ObjectRef.of(content)), "markdown":content.decode("utf-8")}


def _inside(path, roots):
    return any(root == "." or path == root or path.startswith(root + "/") for root in roots)


def _inputs(w, paths, roots):
    work_records.string_list(paths, paths=True)
    result = []
    for path in paths:
        work_records.require(path != "." and _inside(path, roots), "Brief input outside declared Issue scope")
        data = artifact_tracker._file_bytes(w, path)
        result.append({"path":path, "revision":None if data is None else asdict(ObjectRef.of(data)),
                       "state":"absent" if data is None else "present"})
    return result


def _find_issue(view, identity):
    item = next((i for i in view["issues"] if i["spec"]["id"] == identity), None)
    work_records.require(item is not None, "Exact local Issue identity required")
    return item


def brief(workspaces, scope, identity, *, inputs=(), unavailable=(), routes=()):
    """Explicitly reobserve relevant work and Context before exporting.

    Does not record findings or accept anything; reports unrecorded/current
    observations and incomplete coverage. A blocked brief remains useful for
    discussion or continuation but never claims task readiness.
    """
    w = workspaces.get(scope)
    work_records.require(w is not None, "Scope is not an authorized local workspace")
    inputs, unavailable, routes = list(inputs), tuple(unavailable), tuple(routes)
    records = work_records.observe(w)
    issue = _find_issue(records, identity)
    spec = issue["spec"]
    status = work_status.observe(workspaces, scope, unavailable=unavailable, routes=routes)
    context = _context(w, scope, spec["owner"])
    material = _inputs(w, inputs, spec["paths"])
    # Re-read before returning; noncooperating changes after this observation
    # are still possible, so consumers must check exact revisions again.
    work_records.require(work_records.observe(w) == records and _context(w, scope, spec["owner"]) == context
                         and _inputs(w, inputs, spec["paths"]) == material
                         and work_status.observe(workspaces, scope, unavailable=unavailable, routes=routes) == status,
                         "Work inputs changed during brief export; refresh again")
    decisions = [d for d in records["decisions"] if identity in d["issues"]]
    groups = {l["id"] for l in spec["links"] if l["kind"] == "import"}
    artifact_ids = {l["id"] for l in spec["links"] if l["kind"] == "artifact"}
    relevant_imports = [r for r in status["imports"]["findings"] if r["id"] in groups or r["group"] == identity]
    current_imports = [r for r in status["imports"]["current"] if r["consumer"]["path"] == spec["owner"]
                       or r["finding_id"] in groups]
    relevant_artifacts = [r for r in (status["artifacts"] or {}).get("tracks", []) if r["spec"]["id"] in artifact_ids]
    overlaps=[]
    for other in records["issues"]:
        s=other["spec"]
        if s["id"]==identity or other["status"] in ("closed","archived"):
            continue
        pairs=[{"task":a,"other":b} for a in spec["paths"] for b in s["paths"]
               if _inside(a,[b]) or _inside(b,[a])]
        if pairs:
            overlaps.append({"issue":s["id"],"paths":pairs,"status":"potential-scope-overlap"})
    ready = (issue["authority"] is None and issue["status"] in ("open", "active")
             and issue["readiness"]["state"] == "ready" and status["complete"])
    body = {"schema":"contextcanon/task-brief/v1", "scope":scope, "issue":issue,
            "work_ledger":records["ledger_revision"], "work_observation":status["revision"],
            "coverage_complete":status["complete"], "import_observation_stale":status["imports"]["stale"],
            "context":context, "inputs":material, "decisions":decisions,
            "import_findings":relevant_imports, "current_imports":current_imports, "artifacts":relevant_artifacts,
            "ready_for_preparation":ready,"potential_overlaps":overlaps,
            "result_contract":{"schema":"contextcanon/task-result/v1","required":["brief_revision","summary",
                 "changed_files","evidence","unresolved_questions"],"acceptance":"Separate explicit review; no automatic Issue closure"},
            "authority":"Declared scope is intent, not a permission grant. Follow applicable Context and actual owner authorization."}
    return {**body,"revision":work_records.digest(body)}


def render(value):
    issue=value["issue"]
    spec=issue["spec"]
    lines=["# Task / continuation brief", "", "Brief revision: "+value["revision"],
           "Scope: "+value["scope"]+" · "+spec["owner"], "",
           "## Goal", "", spec["title"], "", spec["goal"], "", "## Acceptance criteria", ""]
    lines.extend("- "+c for c in spec["criteria"])
    lines.extend(["","## Current state","",
        "Issue status: "+str(issue["status"] if issue["authority"] is None else "external; freshness unknown"),
        "Readiness: "+issue["readiness"]["state"],
        "Coverage complete: "+str(value["coverage_complete"]).lower(),
        "Recorded import observation stale: "+str(value["import_observation_stale"]).lower(),
        "Ready for preparation: "+str(value["ready_for_preparation"]).lower(),
        "Work observation: "+value["work_observation"],
        "", "## Declared task scope", "", value["authority"]])
    lines.extend("- "+p for p in spec["paths"])
    lines.extend(["","## Ordered explicit file inputs",""])
    lines.extend("- "+r["path"]+" · "+(r["revision"]["sha256"] if r["revision"] else r["state"]) for r in value["inputs"])
    lines.extend(["","## Decisions and blockers",""])
    lines.extend("- "+d["id"]+" · "+d["state"]+" · "+d["question"]+
                 (" · Answer: "+d["answer"] if d["answer"] else "") for d in value["decisions"])
    lines.extend("- Prerequisite: "+x for x in issue["readiness"]["blockers"]+issue["readiness"]["unknown"])
    lines.extend(["","## Potential work-scope overlaps (not proven conflicts)",""])
    for overlap in value.get("potential_overlaps",[]):
        lines.append("- "+overlap["issue"]+" · "+", ".join(p["task"]+" ↔ "+p["other"] for p in overlap["paths"]))
    lines.extend(["","## Relevant changes and artifact work",""])
    lines.extend("- "+r["provider_id"]+" · "+r["state"] for r in value["current_imports"])
    lines.extend("- "+r["id"]+" · "+r["state"]+" · "+str(r["disposition"]) for r in value["import_findings"])
    lines.extend("- "+r["spec"]["id"]+" · "+r["status"] for r in value["artifacts"])
    lines.extend(["","## Result contract","",
                  "Return the brief revision, summary, exact changed-file revisions, evidence and unresolved questions. Separate review is required; a result is not Issue closure.",
                  "", "## Applicable effective Context (exact observed preview)", "",
                  value["context"]["markdown"]])
    return "\n".join(lines)+"\n"
