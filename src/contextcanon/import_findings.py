"""Project-owned import finding history, separate from normative acceptance.

Only a selected consumer workspace can be written. Candidate scope/path and
personal Library details are not copied into the project ledger. A disposition
records a review/work decision; it cannot advance an accepted import pin.
"""
from __future__ import annotations

from dataclasses import asdict
import json
import re

from .reconciliation import reconcile, _digest
from .package import compiled_package
from .snapshot_packages import PackageBinding
from .snapshot_engine import ObjectRef
from .typed_nodes import TypedNodeError
from .typed_workspace import _canonical, _read, _relative, _write, _kind

FILE = "import-findings.json"
SCHEMA = "contextcanon/import-findings/v1"
MAX_LEDGER = 16 * 1024 * 1024
DIGEST = re.compile(r"[0-9a-f]{64}")
GROUP = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/#-]{0,255}")
DISPOSITIONS = {"plan-review","defer","dismiss","reopen"}


def _require(ok, message):
    if not ok:
        raise TypedNodeError(message)


def _fields(value, keys):
    return isinstance(value,dict) and set(value)==set(keys)


def _text(value):
    return isinstance(value,str) and bool(value.strip()) and len(value)<=16000


def _hash(value):
    return isinstance(value,str) and DIGEST.fullmatch(value) is not None


def _binding(value):
    _require(_fields(value,("node_id","version","normalized_digest","package_digest"))
             and _text(value["node_id"]) and _text(value["version"])
             and _hash(value["normalized_digest"]) and _hash(value["package_digest"]),
             "Invalid exact package binding")


def _key(row):
    return _digest([row["consumer"]["node_id"],row["provider_id"],row["relationship"]])


def _finding(row):
    return "F-" + _digest([row["consumer"]["node_id"],row["provider_id"],row["relationship"],
                           row["accepted_projection"],row["candidate_projection"]])


def _validate_row(row):
    _require(_fields(row,("consumer","provider_id","relationship","accepted","accepted_projection",
                          "candidate","candidate_projection","state","version_conflict","finding_id","changes")),
             "Invalid import observation fields")
    consumer=row["consumer"]
    _require(_fields(consumer,("path","node_id","authority","binding")) and _text(consumer["node_id"]),
             "Invalid consumer observation")
    _relative(consumer["path"])
    ObjectRef(**consumer["authority"])
    _binding(consumer["binding"])
    _require(consumer["binding"]["node_id"]==consumer["node_id"] and _text(row["provider_id"])
             and row["relationship"] in ("parent","reference"),"Invalid observed relationship")
    _binding(row["accepted"])
    _require(row["accepted"]["node_id"]==row["provider_id"] and _hash(row["accepted_projection"])
             and type(row["version_conflict"]) is bool and isinstance(row["changes"],list),
             "Invalid accepted import projection")
    candidate=row["candidate"]
    state=row["state"]
    if state=="unknown":
        _require(candidate is None and row["candidate_projection"] is None and not row["version_conflict"],
                 "Unknown candidate cannot claim exact revision")
    else:
        _require(_fields(candidate,("authority","binding")) and _hash(row["candidate_projection"]),
                 "Known candidate requires exact observation")
        ObjectRef(**candidate["authority"])
        _binding(candidate["binding"])
        _require(candidate["binding"]["node_id"]==row["provider_id"],"Candidate identity mismatch")
        binding_equal=candidate["binding"]==row["accepted"]
        projection_equal=row["candidate_projection"]==row["accepted_projection"]
        _require(state==("exact" if binding_equal else "unchanged-relevant-projection" if projection_equal else "review-required")
                 and row["version_conflict"]==(not binding_equal and candidate["binding"]["version"]==row["accepted"]["version"]),
                 "Import state differs from exact observed revisions")
    if state=="review-required":
        _require(row["finding_id"]==_finding(row) and bool(row["changes"]),"Invalid finding identity")
    else:
        _require(row["finding_id"] is None and not row["changes"],"Non-finding row contains finding data")
    for change in row["changes"]:
        _require(_fields(change,("kind","origin","id","before","after","change"))
                 and all(_text(change[k]) for k in ("kind","origin","id"))
                 and all(change[k] is None or _hash(change[k]) for k in ("before","after"))
                 and change["change"] in ("added","removed","changed"),"Invalid observed export delta")


def decode(data):
    try:
        value=json.loads(data)
        _require(_canonical(value)==data and _fields(value,("schema","conversion","observed","findings"))
                 and value["schema"]==SCHEMA and isinstance(value["observed"],dict)
                 and isinstance(value["findings"],dict),"Invalid import ledger schema")
        ObjectRef(**value["conversion"])
        for key,row in value["observed"].items():
            _validate_row(row)
            _require(key==_key(row),"Import observation identity mismatch")
            _require(row["finding_id"] is None or row["finding_id"] in value["findings"],"Missing retained finding")
        for key,item in value["findings"].items():
            _require(_fields(item,("first","decisions")) and isinstance(item["decisions"],list),
                     "Invalid finding history")
            _validate_row(item["first"])
            _require(item["first"]["finding_id"]==key and item["first"]["state"]=="review-required",
                     "Invalid retained finding identity")
            prior=None
            for decision in item["decisions"]:
                _require(_fields(decision,("id","prior","observation","disposition","actor","rationale","group"))
                         and decision["prior"]==prior and _hash(decision["observation"])
                         and decision["disposition"] in DISPOSITIONS
                         and _text(decision["actor"]) and _text(decision["rationale"])
                         and (decision["group"] is None or isinstance(decision["group"],str)
                              and GROUP.fullmatch(decision["group"])),"Invalid finding disposition")
                _require(decision["id"]=="FD-"+_digest({k:v for k,v in decision.items() if k!="id"}),
                         "Invalid finding decision identity")
                prior=decision["id"]
        return value
    except (ValueError,TypeError,KeyError,AttributeError,UnicodeError) as exc:
        raise TypedNodeError("Invalid import finding ledger: "+str(exc)) from exc


def retained_refs(data):
    # Other hash-shaped fields are observations, not retained local bytes.
    return [(ObjectRef(**decode(data)["conversion"]),"conversion")]


def _load(w,receipt):
    path=w.control/FILE
    if _kind(path) and path.stat().st_size>MAX_LEDGER:
        raise TypedNodeError("Import ledger exceeds size bound")
    raw=_read(path)
    conversion=asdict(ObjectRef.of(receipt.encode()))
    value={"schema":SCHEMA,"conversion":conversion,"observed":{},"findings":{}} if raw is None else decode(raw)
    _require(value["conversion"]==conversion,"Import ledger belongs to different conversion")
    owners={n.path:n.node_id for n in receipt.nodes}
    rows=[*value["observed"].values(),*(i["first"] for i in value["findings"].values())]
    _require(all(owners.get(r["consumer"]["path"])==r["consumer"]["node_id"] for r in rows),
             "Import ledger contains unauthorized consumer")
    return raw,value


def scoped(report,scope):
    coverage=next((c for c in report["coverage"] if c["scope"]==scope),None)
    _require(coverage is not None,"Owner outside explicit processing scope")
    rows={}
    for r in report["imports"]:
        if r["consumer"]["scope"]!=scope:
            continue
        # Store only owner-relative paths and exact candidate content identities.
        # Do not persist personal labels, absolute locations or error diagnostics.
        row={k:r[k] for k in ("provider_id","relationship","accepted","accepted_projection",
                              "candidate_projection","state","version_conflict","finding_id","changes")}
        row["consumer"]={k:r["consumer"][k] for k in ("path","node_id","authority","binding")}
        row["candidate"]=None if r["candidate"] is None else {k:r["candidate"][k] for k in ("authority","binding")}
        _validate_row(row)
        key=_key(row)
        _require(key not in rows,"Duplicate consumer relationship")
        rows[key]=row
    return coverage,rows


def _view(raw,value,coverage,rows):
    history=[]
    for fid,item in sorted(value["findings"].items()):
        first=item["first"]
        current=rows.get(_key(first))
        if coverage["availability"]!="known" or current is None or current["state"]=="unknown":
            state="unknown"
        elif current["finding_id"]==fid:
            state="pending"
        elif current["accepted"]==first["candidate"]["binding"]:
            state="accepted-exact"
        elif current["accepted_projection"]==first["candidate_projection"]:
            state="accepted-relevant-projection"
        else:
            state="no-longer-current"
        history.append({"id":fid,"first":first,"state":state,"decisions":item["decisions"],
                        "disposition":item["decisions"][-1]["disposition"] if item["decisions"] else None,
                        "group":item["decisions"][-1]["group"] if item["decisions"] else None,
                        "implementation":"not-assessed"})
    result={"schema":"contextcanon/import-findings-view/v1",
            "ledger_revision":None if raw is None else asdict(ObjectRef.of(raw)),
            "last_observation":_digest(value["observed"]) if raw is not None else None,
            "current_observation":_digest(rows) if coverage["availability"]=="known" else None,
            "coverage":coverage["availability"],"complete":coverage["availability"]=="known" and all(r["state"]!="unknown" for r in rows.values()),
            "stale":coverage["availability"]!="known" or rows!=value["observed"],
            "current":[{**r,"observation":_digest(r)} for _,r in sorted(rows.items())],
            "findings":history}
    return {**result,"revision":_digest(result)}


def status(w,report,scope):
    coverage,rows=scoped(report,scope)
    with w._locked():
        raw,value=_load(w,w._receipt())
        return _view(raw,value,coverage,rows)


def _prepare(workspaces,scope,unavailable,routes):
    _require(scope in workspaces,"No authorized local owner workspace")
    report=reconcile(workspaces,unavailable=unavailable,routes=routes)
    coverage,rows=scoped(report,scope)
    _require(coverage["availability"]=="known","Owner observation unavailable; preserve last successful ledger")
    # Re-observe all processing inputs before committing an observation. The
    # report remains a bounded observation, not a distributed transaction.
    repeat=reconcile(workspaces,unavailable=unavailable,routes=routes)
    _require(scoped(repeat,scope)==(coverage,rows),"Processing observation changed; refresh again")
    return workspaces[scope],coverage,rows


def _check_owner(w,receipt,coverage):
    authorities,revisions,registry=w._active_inputs(receipt)
    compiled=w._compile(authorities,registry)
    actual={p.relative_to(w.repo).as_posix():{"authority":asdict(revisions[p]),
              "binding":asdict(PackageBinding.of(compiled_package(n)))} for p,n in compiled.items()}
    _require(_digest(actual)==coverage["revision"] and w._load(receipt)[1]==revisions,
             "Owner changed during import reconciliation")


def _save(w,raw,value,coverage,rows):
    payload=_canonical(value)
    _require(len(payload)<=MAX_LEDGER,"Import ledger exceeds size bound")
    decode(payload)
    _write(w.control/FILE,raw,payload)
    return _view(payload,value,coverage,rows)


def refresh(workspaces,scope,*,expected,unavailable=(),routes=(),write_through=False):
    w,coverage,rows=_prepare(workspaces,scope,tuple(unavailable),tuple(routes))
    with w._locked(write_through=write_through):
        receipt=w._receipt()
        raw,value=_load(w,receipt)
        _require((ObjectRef.of(raw) if raw is not None else None)==expected,"Stale import ledger revision")
        _check_owner(w,receipt,coverage)
        for row in rows.values():
            if row["finding_id"] is not None:
                value["findings"].setdefault(row["finding_id"],{"first":row,"decisions":[]})
        value["observed"]=rows
        return _save(w,raw,value,coverage,rows)


def decide(workspaces,scope,finding,*,expected,observation,disposition,actor,rationale,group=None,
           unavailable=(),routes=(),write_through=False):
    _require(disposition in DISPOSITIONS and _text(actor) and _text(rationale)
             and (group is None or isinstance(group,str) and GROUP.fullmatch(group)),
             "Explicit disposition, actor, rationale and valid optional group required")
    w,coverage,rows=_prepare(workspaces,scope,tuple(unavailable),tuple(routes))
    with w._locked(write_through=write_through):
        receipt=w._receipt()
        raw,value=_load(w,receipt)
        _require((ObjectRef.of(raw) if raw is not None else None)==expected,"Stale import ledger revision")
        _check_owner(w,receipt,coverage)
        item=value["findings"].get(finding)
        current=[r for r in rows.values() if r["finding_id"]==finding]
        _require(item is not None and len(current)==1 and _digest(current[0])==observation
                 and value["observed"].get(_key(current[0]))==current[0],
                 "Finding not current at exact recorded observation; refresh first")
        decisions=item["decisions"]
        entry={"observation":observation,"disposition":disposition,"actor":actor,"rationale":rationale,"group":group}
        if decisions and all(decisions[-1][k]==v for k,v in entry.items()):
            return _view(raw,value,coverage,rows)
        entry["prior"]=decisions[-1]["id"] if decisions else None
        decisions.append({"id":"FD-"+_digest(entry),**entry})
        return _save(w,raw,value,coverage,rows)


def render(view):
    lines=["# Import finding history","","Context adoption and implementation remain separate.",
           "", "Revision: "+view["revision"],"Coverage: "+view["coverage"],
           "Last recorded observation: "+str(view["last_observation"]),
           "Observation stale: "+str(view["stale"]).lower(),""]
    for item in view["findings"]:
        row=item["first"]
        lines.append(f"- {item['id']} · {row['consumer']['path']} · {row['provider_id']} · {item['state']}")
        lines.append(f"  - Disposition: {item['disposition'] or 'undecided'}; work group: {item['group'] or 'none'}; implementation: not assessed")
    return "\n".join(lines)+"\n"
