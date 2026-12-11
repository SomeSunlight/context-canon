"""Explicit native Issue closure, retaining evidence and independent group facts.

No automatic closure, acceptance or provider writes. Human review does not
require an optional task attempt. Group closure is conservative: each linked
import must have accepted the reviewed projection and each artifact must have
a current explicit compliant/inapplicable assessment. No implied exception.
"""
from dataclasses import asdict
import json

from . import work_records as work, task_records, task_brief, work_status, artifact_tracker, import_findings
from .snapshot_engine import ObjectRef
from .typed_workspace import _canonical
from .typed_nodes import TypedNodeError


def requires_review_locked(w,receipt,issues,identity):
    issue=issues.get(identity)
    if issue is None or issue["authority"] is not None:
        return False
    _,imports=import_findings._load(w,receipt)
    if issue["spec"]["links"] or any(item["decisions"] and item["decisions"][-1]["group"]==identity
                                    for item in imports["findings"].values()):
        return True
    _,tasks=task_records._load(w,receipt)
    return any(task_records._material(w,item)[0]["issue"]["spec"]["id"]==identity
               for item in tasks["tasks"].values())


def decode_proof(data):
    try:
        v=json.loads(data)
        work.fields(v,"schema issue work_revision observation criteria evidence task imports artifacts")
        work.require(v["schema"]=="contextcanon/issue-closure/v1" and _canonical(v)==data,"Invalid closure proof")
        work._issue_spec(v["issue"]["spec"])
        work.require(v["issue"]["authority"] is None and v["issue"]["status"] in ("open","active")
                     and v["issue"]["readiness"]["state"]=="ready","Invalid closure Issue state")
        work.ref(v["work_revision"])
        work.text(v["observation"],limit=64)
        work.require(v["criteria"]==["met"]*len(v["issue"]["spec"]["criteria"]),"Unmet closure criteria")
        work.require(isinstance(v["evidence"],list) and len(v["evidence"])<=100,"Invalid closure evidence")
        for e in v["evidence"]:
            work.fields(e,"path revision")
            artifact_tracker._file(e["path"])
            work.ref(e["revision"])
        work.require(bool(v["evidence"]) or v["task"] is not None,"Closure requires evidence")
        if v["task"] is not None:
            work.fields(v["task"],"id review result brief")
            work.identity(v["task"]["id"])
            work.text(v["task"]["review"],limit=64)
            work.ref(v["task"]["result"])
            work.ref(v["task"]["brief"])
        work.require(isinstance(v["imports"],list) and isinstance(v["artifacts"],list),"Invalid grouped closure facts")
        work.require(all(r["state"] in ("accepted-exact","accepted-relevant-projection") for r in v["imports"])
                     and all(r["status"] in ("compliant","inapplicable") for r in v["artifacts"]),
                     "Unresolved grouped closure")
        return v
    except (ValueError,TypeError,KeyError,AttributeError) as exc:
        raise TypedNodeError("Invalid closure proof: "+str(exc)) from exc


def retained_refs(data):
    v=decode_proof(data)
    refs=[(work.ref(e["revision"]),"leaf") for e in v["evidence"]]
    if v["task"] is not None:
        refs.extend([(work.ref(v["task"]["result"]),"task-result"),(work.ref(v["task"]["brief"]),"task-brief")])
    return refs


def _group(status,issue):
    spec=issue["spec"]
    imports=[r for r in status["imports"]["findings"] if r["group"]==spec["id"] or
             {"kind":"import","id":r["id"]} in spec["links"]]
    artifacts=[r for r in (status["artifacts"] or {}).get("tracks",[]) if
               {"kind":"artifact","id":r["spec"]["id"]} in spec["links"]]
    work.require(status["complete"],"Incomplete current reconciliation coverage")
    work.require(all(r["state"] in ("accepted-exact","accepted-relevant-projection") for r in imports),
                 "Grouped import review/adoption still unresolved")
    work.require(all(r["status"] in ("compliant","inapplicable") for r in artifacts),
                 "Grouped artifact assessment still unresolved")
    work.require(all(any(r["id"]==l["id"] for r in imports) if l["kind"]=="import" else
                     any(r["spec"]["id"]==l["id"] for r in artifacts) for l in spec["links"]),
                 "Grouped closure link not observed")
    return imports,artifacts


def close(workspaces,scope,identity,*,expected,actor,rationale,criteria,evidence,task=None,
          unavailable=(),routes=(),write_through=False):
    work.text(actor)
    work.text(rationale)
    w=workspaces[scope]
    options={"unavailable":tuple(unavailable),"routes":tuple(routes)}
    records=work.observe(w)
    work.require(records["ledger_revision"]== (asdict(expected) if expected else None),"Stale work ledger revision")
    issue=task_brief._find_issue(records,identity)
    work.require(issue["authority"] is None,"External Issue status is provider-owned")
    work.require(issue["status"] in ("open","active") and issue["readiness"]["state"]=="ready","Issue not ready for closure")
    work.require(criteria==["met"]*len(issue["spec"]["criteria"]),"Every criterion must be explicitly met")
    work.require(isinstance(evidence,list) and len(evidence)<=100,"Bounded evidence list required")
    seen=set()
    for e in evidence:
        work.fields(e,"path revision")
        artifact_tracker._file(e["path"])
        work.require(e["path"] not in seen and task_brief._inside(e["path"],issue["spec"]["paths"]),"Duplicate or out-of-scope closure evidence")
        seen.add(e["path"])
        work.ref(e["revision"])
    status=work_status.observe(workspaces,scope,**options)
    imports,artifacts=_group(status,issue)
    binding=None
    if task is not None:
        work.fields(task,"id review")
        old,(brief,result)=task_records._get(w,task["id"])
        work.require(brief["issue"]["spec"]["id"]==identity and result is not None,"Task result belongs to different Issue")
        current=task_records._current(workspaces,scope,brief,options)
    else:
        work.require(bool(evidence),"Manual evidence required without optional task attempt")
    work.require(work_status.observe(workspaces,scope,**options)==status,"Closure observation changed; retry")
    with w._locked(write_through=write_through):
        receipt=w._receipt()
        raw,value,issues,decisions=work._load(w,receipt)
        work.require(ObjectRef.of(raw)==expected,"Stale work ledger revision")
        # Check persisted artifact observations and current endpoint vectors under
        # the same owner lock. Cross-workspace observation is bounded, not atomic.
        art_raw,art_state=artifact_tracker._read_ledger(w,receipt)
        art_current=artifact_tracker._view(art_raw,art_state,artifact_tracker._observe(w,receipt,art_state))
        work.require(art_current==status["artifacts"],"Closure artifact observation changed")
        import_raw,_=import_findings._load(w,receipt)
        work.require((asdict(ObjectRef.of(import_raw)) if import_raw else None)==status["imports"]["ledger_revision"],
                     "Closure import ledger changed")
        if task is not None:
            task_raw,tasks=task_records._load(w,receipt)
            work.require(task_raw==old,"Task review changed during closure")
            item=tasks["tasks"][task["id"]]
            latest=item["reviews"][-1] if item["reviews"] else None
            work.require(latest is not None and latest["id"]==task["review"] and latest["disposition"]=="accepted",
                         "Current accepted task review required")
            task_records._validate_current_material(w,result,brief,current)
            binding={"id":task["id"],"review":latest["id"],"result":item["result"]["revision"],"brief":item["brief"]}
        for e in evidence:
            task_records._seal(w,task_records._bytes(w,e["path"],e["revision"]),e["revision"])
        proof={"schema":"contextcanon/issue-closure/v1","issue":issue,"work_revision":asdict(expected),
               "observation":status["revision"],"criteria":criteria,"evidence":evidence,
               "task":binding,"imports":imports,"artifacts":artifacts}
        payload=_canonical(proof)
        decode_proof(payload)
        ref=w.store.put(payload)
        return work._commit_locked(w,receipt,raw,value,issues,decisions,
            {"actor":actor,"rationale":rationale,"command":{"op":"close-reviewed","id":identity,"proof":asdict(ref)}})
