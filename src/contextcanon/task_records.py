"""Optional prepared task/result/review authority, separate from Issue status.

Exact brief, explicitly selected input bytes, submitted result and evidence
are immutable Snapshot Engine objects. No execution, automatic application
of results, normative edits, or Issue closure. A new attempt has a new ID.
"""
from dataclasses import asdict
import json

from . import task_brief, work_records as work, artifact_tracker
from .snapshot_engine import ObjectRef
from .typed_nodes import TypedNodeError
from .typed_workspace import _canonical, _kind, _read, _write

FILE = "task-records.json"
SCHEMA = "contextcanon/task-records/v1"
MAX_LEDGER = 16 * 1024 * 1024


def _ref(data):
    return asdict(ObjectRef.of(data))


def _json(data):
    try:
        value = json.loads(data)
        work.require(_canonical(value) == data, "Noncanonical task evidence")
        return value
    except (ValueError, TypeError, UnicodeError) as exc:
        raise TypedNodeError("Invalid task evidence encoding") from exc


def _brief(data):
    value = _json(data)
    work.require(value.get("schema") == "contextcanon/task-brief/v1" and
                 value.get("revision") == work.digest({k:v for k,v in value.items() if k!="revision"}),
                 "Invalid exact task brief revision")
    work._issue_spec(value["issue"]["spec"])
    work.require(value["ready_for_preparation"] is True, "Prepared task must have been ready")
    work.require(ObjectRef.of(value["context"]["markdown"].encode()) == work.ref(value["context"]["preview_revision"]),
                 "Task Context preview differs from exact revision")
    seen=set()
    for item in value["inputs"]:
        work.fields(item,"path revision state")
        artifact_tracker._file(item["path"])
        work.require(item["path"] not in seen and task_brief._inside(item["path"],value["issue"]["spec"]["paths"]),
                     "Invalid duplicate or out-of-scope task input")
        seen.add(item["path"])
        if item["state"]=="present":
            work.ref(item["revision"])
        else:
            work.require(item["state"]=="absent" and item["revision"] is None,"Invalid absent input")
    return value


def _result(value):
    work.fields(value,"schema brief_revision summary changed_files evidence unresolved_questions")
    work.require(value["schema"]=="contextcanon/task-result/v1","Unsupported task result")
    work.text(value["brief_revision"],limit=64)
    work.text(value["summary"])
    work.string_list(value["unresolved_questions"])
    for name, keys in (("changed_files","path before after"),("evidence","path revision")):
        rows=value[name]
        work.require(isinstance(rows,list) and len(rows)<=100,"Bounded explicit task result paths required")
        seen=set()
        for item in rows:
            work.fields(item,keys)
            artifact_tracker._file(item["path"])
            work.require(item["path"] not in seen,"Duplicate result path")
            seen.add(item["path"])
            if name=="changed_files":
                work.require(item["before"]!=item["after"],"Unchanged file is not a result change")
                for key in ("before","after"):
                    if item[key] is not None:
                        work.ref(item[key])
            else:
                work.ref(item["revision"])
    work.require(bool(value["evidence"]),"At least one exact evidence file required")


def _decode(data):
    value=_json(data)
    work.fields(value,"schema conversion tasks")
    work.require(value["schema"]==SCHEMA and isinstance(value["tasks"],dict),"Invalid task ledger schema")
    work.ref(value["conversion"])
    for identity,item in value["tasks"].items():
        work.identity(identity)
        work.fields(item,"brief actor rationale result reviews")
        work.ref(item["brief"])
        work.text(item["actor"])
        work.text(item["rationale"])
        if item["result"] is not None:
            work.fields(item["result"],"revision actor rationale")
            work.ref(item["result"]["revision"])
            work.text(item["result"]["actor"])
            work.text(item["result"]["rationale"])
        work.require(isinstance(item["reviews"],list) and len(item["reviews"])<=100,"Bounded review history")
        prior=None
        for row in item["reviews"]:
            work.fields(row,"id prior actor rationale disposition criteria result")
            work.require(item["result"] is not None and row["result"]==item["result"]["revision"]
                         and row["prior"]==prior and row["id"]==work.digest({k:v for k,v in row.items() if k!="id"}),
                         "Invalid task review chain")
            work.text(row["actor"])
            work.text(row["rationale"])
            work.require(row["disposition"] in ("accepted","rejected") and isinstance(row["criteria"],list)
                         and all(v in ("met","not-met") for v in row["criteria"]),"Invalid explicit review")
            prior=row["id"]
    return value


def retained_refs(data):
    value=_decode(data)
    refs={(work.ref(value["conversion"]),"conversion")}
    for item in value["tasks"].values():
        refs.add((work.ref(item["brief"]),"task-brief"))
        if item["result"] is not None:
            refs.add((work.ref(item["result"]["revision"]),"task-result"))
    return sorted(refs,key=lambda p:(p[0].sha256,p[1]))


def brief_refs(data):
    return [(work.ref(i["revision"]),"leaf") for i in _brief(data)["inputs"] if i["revision"] is not None]


def result_refs(data):
    value=_json(data)
    _result(value)
    return [(work.ref(i["revision"]),"leaf") for i in value["evidence"]]+[
        (work.ref(i["after"]),"leaf") for i in value["changed_files"] if i["after"] is not None]


def _check_result_against_brief(result, brief):
    work.require(result["brief_revision"]==brief["revision"],"Result belongs to different brief")
    inputs={i["path"]:i["revision"] for i in brief["inputs"]}
    for row in result["changed_files"]:
        work.require(row["path"] in inputs and row["before"]==inputs[row["path"]],
                     "Result changes must use declared exact before inputs")
    work.require(all(task_brief._inside(i["path"],brief["issue"]["spec"]["paths"]) for i in result["evidence"]),
                 "Result evidence outside declared task scope")


def _material(w,item):
    b=_brief(w.store.read(work.ref(item["brief"])))
    for ref,_ in brief_refs(_canonical(b)):
        w.store.read(ref)
    result=None
    if item["result"] is not None:
        result=_json(w.store.read(work.ref(item["result"]["revision"])))
        _result(result)
        _check_result_against_brief(result,b)
        for ref,_ in result_refs(_canonical(result)):
            w.store.read(ref)
        for row in item["reviews"]:
            work.require(len(row["criteria"])==len(b["issue"]["spec"]["criteria"]),"Review criteria do not match brief")
            if row["disposition"]=="accepted":
                work.require(all(v=="met" for v in row["criteria"]) and not result["unresolved_questions"],
                             "Accepted task result has unmet criteria or unresolved questions")
    return b,result


def _load(w,receipt):
    p=w.control/FILE
    if _kind(p) and p.stat().st_size>MAX_LEDGER:
        raise TypedNodeError("Task ledger exceeds size bound")
    raw=_read(p)
    conversion=_ref(receipt.encode())
    value=_decode(raw) if raw is not None else {"schema":SCHEMA,"conversion":conversion,"tasks":{}}
    work.require(value["conversion"]==conversion,"Task ledger belongs to different conversion")
    _,work_state,issues,_=work._load(w,receipt)
    for item in value["tasks"].values():
        b,_=_material(w,item)
        identity=b["issue"]["spec"]["id"]
        work.require(identity in issues and issues[identity]["spec"]["owner"]==b["issue"]["spec"]["owner"],
                     "Unknown prepared task owner or Issue")
    from .work_closure import decode_proof
    for event in work_state["events"]:
        command=event["command"]
        if command["op"]!="close-reviewed":
            continue
        proof=decode_proof(w.store.read(work.ref(command["proof"])))
        binding=proof["task"]
        if binding is None:
            continue
        item=value["tasks"].get(binding["id"])
        work.require(item is not None and item["brief"]==binding["brief"] and item["result"] is not None
                     and item["result"]["revision"]==binding["result"],"Closure task binding differs")
        work.require(any(r["id"]==binding["review"] and r["disposition"]=="accepted" for r in item["reviews"]),
                     "Closure accepted review missing")
    return raw,value


def _view(w,raw,value):
    rows=[]
    for key,item in sorted(value["tasks"].items()):
        brief,result=_material(w,item)
        latest=item["reviews"][-1] if item["reviews"] else None
        rows.append({"id":key,"issue":brief["issue"]["spec"]["id"],"brief_revision":brief["revision"],
                     "record":item,"result":result,"recorded_state":latest["disposition"] if latest else
                     "submitted" if result else "prepared","freshness":"not-rechecked"})
    return {"schema":"contextcanon/task-records-view/v1","ledger_revision":_ref(raw) if raw is not None else None,
            "tasks":rows}


def observe(w):
    with w._locked():
        raw,value=_load(w,w._receipt())
        return _view(w,raw,value)


def _expected(raw,expected):
    work.require((ObjectRef.of(raw) if raw is not None else None)==expected,"Stale task ledger revision")


def _save(w,raw,value):
    payload=_canonical(value)
    work.require(len(payload)<=MAX_LEDGER,"Task ledger exceeds size bound")
    _decode(payload)
    _write(w.control/FILE,raw,payload)
    return _view(w,payload,value)


def _bytes(w,path,expected):
    data=artifact_tracker._file_bytes(w,path)
    work.require((None if data is None else _ref(data))==expected,"Task file revision differs: "+path)
    return data


def _seal(w,data,expected):
    if data is not None:
        work.require(w.store.put(data)==work.ref(expected),"Task evidence sealing mismatch")


def _current(workspaces,scope,brief,options):
    current=task_brief.brief(workspaces,scope,brief["issue"]["spec"]["id"],
        inputs=[i["path"] for i in brief["inputs"]],**options)
    # A changed relevant Issue/Decision/Context/direct import requires new
    # preparation. An unrelated work-ledger event is not a task conflict.
    # Use the newly observed work revision for the in-lock race precondition.
    # Changes to declared input files themselves are the purpose of the task.
    for key in ("issue","context","decisions","current_imports"):
        work.require(current[key]==brief[key],"Stale prepared task: "+key)
    work.require(current["ready_for_preparation"],"Prepared task no longer ready")
    return current


def _check_work_locked(w,receipt,brief):
    raw,_,_,_=work._load(w,receipt)
    work.require((None if raw is None else _ref(raw))==brief["work_ledger"],"Work ledger changed during task operation")


def prepare(workspaces,scope,identity,issue,*,inputs,expected,actor,rationale,unavailable=(),routes=(),expected_brief=None,write_through=False):
    work.identity(identity)
    work.text(actor)
    work.text(rationale)
    w=workspaces[scope]
    brief=task_brief.brief(workspaces,scope,issue,inputs=inputs,unavailable=unavailable,routes=routes)
    work.require(brief["ready_for_preparation"],"Issue not ready for optional task preparation")
    work.require(expected_brief is None or brief["revision"]==expected_brief,"Stale previewed task brief")
    payload=_canonical(brief)
    _brief(payload)
    with w._locked(write_through=write_through):
        receipt=w._receipt()
        raw,value=_load(w,receipt)
        _expected(raw,expected)
        _check_work_locked(w,receipt,brief)
        item={"brief":_ref(payload),"actor":actor,"rationale":rationale,"result":None,"reviews":[]}
        if identity in value["tasks"]:
            work.require(value["tasks"][identity]==item,"Task attempt ID already allocated")
            return _view(w,raw,value)
        for i in brief["inputs"]:
            _seal(w,_bytes(w,i["path"],i["revision"]),i["revision"])
        _seal(w,payload,item["brief"])
        value["tasks"][identity]=item
        return _save(w,raw,value)


def _get(w,identity):
    with w._locked():
        raw,value=_load(w,w._receipt())
        work.require(identity in value["tasks"],"Unknown task attempt")
        return raw,_material(w,value["tasks"][identity])


def _validate_current_material(w,result,brief,current):
    before={i["path"]:i["revision"] for i in brief["inputs"]}
    after={i["path"]:i["revision"] for i in current["inputs"]}
    actual={p:(before[p],after[p]) for p in before if before[p]!=after[p]}
    stated={i["path"]:(i["before"],i["after"]) for i in result["changed_files"]}
    work.require(actual==stated,"Result omits or misstates changed explicit inputs")
    for i in result["changed_files"]:
        _bytes(w,i["path"],i["after"])
    for i in result["evidence"]:
        _bytes(w,i["path"],i["revision"])


def submit(workspaces,scope,identity,result,*,expected,actor,rationale,unavailable=(),routes=(),write_through=False):
    work.text(actor)
    work.text(rationale)
    _result(result)
    w=workspaces[scope]
    old,(brief,previous)=_get(w,identity)
    _expected(old,expected)
    _check_result_against_brief(result,brief)
    current=_current(workspaces,scope,brief,{"unavailable":unavailable,"routes":routes})
    with w._locked(write_through=write_through):
        receipt=w._receipt()
        raw,value=_load(w,receipt)
        _expected(raw,expected)
        _check_work_locked(w,receipt,current)
        _validate_current_material(w,result,brief,current)
        item=value["tasks"][identity]
        payload=_canonical(result)
        record={"revision":_ref(payload),"actor":actor,"rationale":rationale}
        if item["result"] is not None:
            work.require(item["result"]==record,"Task already has immutable result; prepare a new attempt")
            return _view(w,raw,value)
        for i in result["changed_files"]:
            _seal(w,_bytes(w,i["path"],i["after"]),i["after"])
        for i in result["evidence"]:
            _seal(w,_bytes(w,i["path"],i["revision"]),i["revision"])
        _seal(w,payload,record["revision"])
        item["result"]=record
        return _save(w,raw,value)


def review(workspaces,scope,identity,*,expected,actor,rationale,disposition,criteria,unavailable=(),routes=(),write_through=False):
    work.text(actor)
    work.text(rationale)
    work.require(disposition in ("accepted","rejected"),"Explicit task review disposition required")
    w=workspaces[scope]
    old,(brief,result)=_get(w,identity)
    _expected(old,expected)
    work.require(result is not None,"No submitted task result")
    work.require(isinstance(criteria,list) and len(criteria)==len(brief["issue"]["spec"]["criteria"])
                 and all(c in ("met","not-met") for c in criteria),"Assess every declared criterion explicitly")
    if disposition=="accepted":
        work.require(all(c=="met" for c in criteria) and not result["unresolved_questions"],
                     "Cannot accept unmet criteria or unresolved questions")
    current=_current(workspaces,scope,brief,{"unavailable":unavailable,"routes":routes})
    with w._locked(write_through=write_through):
        receipt=w._receipt()
        raw,value=_load(w,receipt)
        _expected(raw,expected)
        _check_work_locked(w,receipt,current)
        _validate_current_material(w,result,brief,current)
        item=value["tasks"][identity]
        previous=item["reviews"][-1] if item["reviews"] else None
        entry={"actor":actor,"rationale":rationale,"disposition":disposition,"criteria":criteria,
               "result":item["result"]["revision"]}
        if previous and all(previous[k]==v for k,v in entry.items()):
            return _view(w,raw,value)
        entry["prior"]=previous["id"] if previous else None
        item["reviews"].append({"id":work.digest(entry),**entry})
        return _save(w,raw,value)


def evidence_preview(w,spec,paths):
    work.string_list(paths,paths=True)
    rows=[]
    for path in paths:
        work.require(task_brief._inside(path,spec["paths"]),"Evidence outside declared Issue scope")
        data=artifact_tracker._file_bytes(w,path)
        work.require(data is not None,"Evidence file absent: "+path)
        rows.append({"path":path,"revision":_ref(data)})
    return rows


def result_draft(workspaces,scope,identity,*,summary,evidence_paths,unresolved_questions,unavailable=(),routes=()):
    """Observe a candidate result, without recording it or assessing criteria."""
    w=workspaces[scope]
    old,(brief,previous)=_get(w,identity)
    work.require(previous is None,"Task already has immutable result")
    current=_current(workspaces,scope,brief,{"unavailable":unavailable,"routes":routes})
    before={i["path"]:i["revision"] for i in brief["inputs"]}
    changed=[{"path":i["path"],"before":before[i["path"]],"after":i["revision"]}
             for i in current["inputs"] if before[i["path"]]!=i["revision"]]
    result={"schema":"contextcanon/task-result/v1","brief_revision":brief["revision"],"summary":summary,
            "changed_files":changed,"evidence":evidence_preview(w,brief["issue"]["spec"],evidence_paths),
            "unresolved_questions":unresolved_questions}
    _result(result)
    _check_result_against_brief(result,brief)
    with w._locked():
        receipt=w._receipt()
        raw,value=_load(w,receipt)
        work.require(raw==old,"Task changed during result observation")
        _check_work_locked(w,receipt,current)
        _validate_current_material(w,result,brief,current)
    return result
