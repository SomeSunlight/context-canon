"""Project-owned original sources, exact excerpts and independent interpretations.

Only explicitly selected UTF-8 files are supported in this bounded slice.
Original and text representation identities are recorded separately, even when
their exact bytes are identical. No implicit capture, reanchoring or normative
promotion. All historical material remains reachable from the durable ledger.
"""
from dataclasses import asdict
import json

from . import artifact_tracker, work_records as work
from .snapshot_engine import ObjectRef
from .typed_nodes import TypedNodeError
from .typed_workspace import _canonical, _kind, _read, _relative, _write

FILE = "knowledge-records.json"
SCHEMA = "contextcanon/knowledge-records/v1"
MAX_LEDGER = 16 * 1024 * 1024


def _ref(data):
    return asdict(ObjectRef.of(data))


def _decode(data):
    try:
        value=json.loads(data)
        work.fields(value,"schema conversion events")
        work.require(value["schema"]==SCHEMA and _canonical(value)==data,"Invalid knowledge ledger")
        work.ref(value["conversion"])
        work.require(isinstance(value["events"],list) and len(value["events"])<=work.MAX_EVENTS,"Knowledge event bound exceeded")
        state={"sources":{},"excerpts":{},"interpretations":{},"lessons":{}}
        prior=None
        for e in value["events"]:
            work.fields(e,"id prior actor rationale command")
            work.text(e["actor"])
            work.text(e["rationale"])
            work.require(e["prior"]==prior and e["id"]==work.digest({k:v for k,v in e.items() if k!="id"}),
                         "Invalid knowledge event chain")
            _apply(state,e["command"])
            prior=e["id"]
        return value,state
    except (ValueError,TypeError,KeyError,AttributeError,UnicodeError) as exc:
        raise TypedNodeError("Invalid knowledge ledger: "+str(exc)) from exc


def _unused(state,key):
    work.identity(key)
    work.require(all(key not in records for records in state.values()),"Knowledge identity already allocated")


def _source_revision(state,source,revision):
    rows=state["sources"].get(source,[])
    match=[r for r in rows if r["revision"]==revision]
    work.require(len(match)==1,"Unknown exact source revision")
    return match[0]


def _interpretation_revision(state,key,revision):
    rows=state["interpretations"].get(key,[])
    match=[r for r in rows if r["revision"]==revision]
    work.require(len(match)==1,"Unknown exact interpretation revision")
    return match[0]


def _apply(state,command):
    op=command.get("op")
    if op in ("source-create","source-revise"):
        work.fields(command,"op id owner title path original representation")
        key=command["id"]
        _relative(command["owner"])
        work.text(command["title"],limit=1000)
        artifact_tracker._file(command["path"])
        work.ref(command["original"])
        work.require(command["representation"]==command["original"],"UTF-8 exact representation differs from original")
        row={k:v for k,v in command.items() if k!="op"}
        if op=="source-create":
            _unused(state,key)
            state["sources"][key]=[]
        else:
            work.require(key in state["sources"] and state["sources"][key][0]["owner"]==row["owner"],
                         "Unknown Source or changed ownership")
        row["revision"]=work.digest(row)
        work.require(all(r["revision"]!=row["revision"] for r in state["sources"][key]),"Source revision already recorded")
        state["sources"][key].append(row)
    elif op=="excerpt-create":
        work.fields(command,"op id owner source source_revision start end quote")
        _unused(state,command["id"])
        _relative(command["owner"])
        source=_source_revision(state,command["source"],command["source_revision"])
        start,end=command["start"],command["end"]
        work.require(type(start) is int and type(end) is int and 0<=start<end<=source["representation"]["size"],
                     "Invalid exact UTF-8 byte selector")
        quote=work.ref(command["quote"])
        work.require(quote.size==end-start,"Excerpt selector length differs")
        state["excerpts"][command["id"]]={k:v for k,v in command.items() if k!="op"}
    elif op in ("interpretation-create","interpretation-revise"):
        work.fields(command,"op id owner title text excerpts")
        key=command["id"]
        _relative(command["owner"])
        work.text(command["title"],limit=1000)
        work.text(command["text"])
        work.string_list(command["excerpts"])
        work.require(bool(command["excerpts"]) and all(e in state["excerpts"] for e in command["excerpts"]),
                     "Exact excerpt identities required")
        row={k:v for k,v in command.items() if k!="op"}
        if op=="interpretation-create":
            _unused(state,key)
            state["interpretations"][key]=[]
        else:
            work.require(key in state["interpretations"] and state["interpretations"][key][0]["owner"]==row["owner"],
                         "Unknown Interpretation or changed ownership")
        row["revision"]=work.digest(row)
        work.require(all(r["revision"]!=row["revision"] for r in state["interpretations"][key]),
                     "Interpretation revision already recorded")
        state["interpretations"][key].append(row)
    elif op=="lesson-create":
        work.fields(command,"op id owner title lesson basis proposed_rule")
        key=command["id"]
        _unused(state,key)
        _relative(command["owner"])
        work.text(command["title"],limit=1000)
        work.text(command["lesson"])
        work.require(isinstance(command["basis"],list) and 0<len(command["basis"])<=100,"Explicit lesson evidence required")
        seen=set()
        for b in command["basis"]:
            work.fields(b,"kind id revision")
            work.identity(b["id"])
            work.text(b["revision"],limit=64)
            pair=(b["kind"],b["id"],b["revision"])
            work.require(pair not in seen,"Duplicate lesson basis")
            seen.add(pair)
            if b["kind"]=="interpretation":
                _interpretation_revision(state,b["id"],b["revision"])
            else:
                work.require(b["kind"]=="task-review","Unsupported lesson basis")
        proposal=command["proposed_rule"]
        if proposal is not None:
            work.fields(proposal,"title statement why group")
            for v in proposal.values():
                work.text(v)
        state["lessons"][key]={k:v for k,v in command.items() if k!="op"}|{"promotion":None}
    elif op=="prepare-promotion":
        work.fields(command,"op id rule_id before after")
        key=command["id"]
        work.require(key in state["lessons"] and state["lessons"][key]["proposed_rule"] is not None
                     and state["lessons"][key]["promotion"] is None,"Lesson requires one unpromoted Rule proposal")
        work.identity(command["rule_id"])
        work.ref(command["before"])
        work.ref(command["after"])
        work.require(command["before"]!=command["after"],"Promotion must change exact authority")
        state["lessons"][key]["promotion"]={k:v for k,v in command.items() if k not in ("op","id")}|{"state":"prepared","rule_revision":None}
    elif op=="record-promotion":
        work.fields(command,"op id rule_revision")
        key=command["id"]
        item=state["lessons"].get(key,{}).get("promotion")
        work.require(item is not None and item["state"]=="prepared","No exact prepared promotion")
        work.text(command["rule_revision"],limit=64)
        item.update(state="applied",rule_revision=command["rule_revision"])
    else:
        raise TypedNodeError("Unknown knowledge operation")


def retained_refs(data):
    value,_=_decode(data)
    refs={(work.ref(value["conversion"]),"conversion")}
    for e in value["events"]:
        c=e["command"]
        keys=("original","representation") if c["op"] in ("source-create","source-revise") else (
             ("quote",) if c["op"]=="excerpt-create" else ("before","after") if c["op"]=="prepare-promotion" else ())
        refs.update((work.ref(c[k]),"leaf") for k in keys)
    return sorted(refs,key=lambda p:(p[0].sha256,p[1]))


def _promotion_material(w,lesson,promotion):
    from .typed_nodes import NodeAuthority, rule_revision
    from .model import Rule
    from dataclasses import replace
    before=NodeAuthority.decode(w.store.read(work.ref(promotion["before"])))
    work.require(not any(r.id==promotion["rule_id"] for r in before.rules),"Promotion Rule ID already exists in preimage")
    proposal=lesson["proposed_rule"]
    rule=Rule(promotion["rule_id"],proposal["title"],proposal["statement"],proposal["why"],
              proposal["group"],before.metadata.id,before.metadata.name)
    after=replace(before,rules=(*before.rules,rule)).encode()
    work.require(w.store.read(work.ref(promotion["after"]))==after,"Promotion exact postimage differs")
    if promotion["state"]=="applied":
        work.require(promotion["rule_revision"]==rule_revision(rule),"Promoted Rule revision differs")
    return rule


def _validate(w,receipt,state):
    owners={n.path:n.node_id for n in receipt.nodes}
    from . import task_records
    _,tasks=task_records._load(w,receipt)
    for rows in (*state["sources"].values(),*state["interpretations"].values()):
        work.require(all(r["owner"] in owners for r in rows),"Unauthorized knowledge owner")
    for rows in state["sources"].values():
        for r in rows:
            data=w.store.read(work.ref(r["original"]))
            data.decode("utf-8")
            work.require(w.store.read(work.ref(r["representation"]))==data,"Source representation differs")
    for e in state["excerpts"].values():
        work.require(e["owner"] in owners,"Unauthorized excerpt owner")
        source=_source_revision(state,e["source"],e["source_revision"])
        data=w.store.read(work.ref(source["representation"]))
        quote=data[e["start"]:e["end"]]
        quote.decode("utf-8")
        work.require(w.store.read(work.ref(e["quote"]))==quote,"Excerpt does not match exact source selector")
    for lesson in state["lessons"].values():
        work.require(lesson["owner"] in owners,"Unauthorized lesson owner")
        for b in lesson["basis"]:
            if b["kind"]=="task-review":
                item=tasks["tasks"].get(b["id"])
                work.require(item is not None and any(r["id"]==b["revision"] and r["disposition"]=="accepted"
                                                       for r in item["reviews"]),"Lesson requires exact accepted task review")
        if lesson["promotion"] is not None:
            from .typed_nodes import NodeAuthority
            before=NodeAuthority.decode(w.store.read(work.ref(lesson["promotion"]["before"])))
            work.require(before.metadata.id==owners[lesson["owner"]],"Promotion owner differs from exact authority")
            _promotion_material(w,lesson,lesson["promotion"])


def _load(w,receipt):
    p=w.control/FILE
    if _kind(p) and p.stat().st_size>MAX_LEDGER:
        raise TypedNodeError("Knowledge ledger exceeds size bound")
    raw=_read(p)
    conversion=_ref(receipt.encode())
    value,state=_decode(raw) if raw is not None else (
        {"schema":SCHEMA,"conversion":conversion,"events":[]},
        {"sources":{},"excerpts":{},"interpretations":{},"lessons":{}})
    work.require(value["conversion"]==conversion,"Knowledge ledger belongs to different conversion")
    _validate(w,receipt,state)
    return raw,value,state


def _view(w,raw,value,state):
    sources=[{"id":key,"revisions":rows,"current":rows[-1]} for key,rows in sorted(state["sources"].items())]
    excerpts=[{**e,"text":w.store.read(work.ref(e["quote"])).decode("utf-8")}
              for _,e in sorted(state["excerpts"].items())]
    interpretations=[{"id":key,"revisions":rows,"current":rows[-1]} for key,rows in sorted(state["interpretations"].items())]
    result={"schema":"contextcanon/knowledge-view/v1","ledger_revision":_ref(raw) if raw is not None else None,
            "sources":sources,"excerpts":excerpts,"interpretations":interpretations,
            "lessons":[r for _,r in sorted(state["lessons"].items())],"history":value["events"]}
    return {**result,"revision":work.digest(result)}


def observe(w):
    with w._locked():
        raw,value,state=_load(w,w._receipt())
        return _view(w,raw,value,state)


def _expected(raw,expected):
    work.require((ObjectRef.of(raw) if raw is not None else None)==expected,"Stale knowledge ledger revision")


def _append(w,receipt,raw,value,state,command,actor,rationale):
    entry={"actor":actor,"rationale":rationale,"command":command}
    previous=value["events"][-1] if value["events"] else None
    if previous and all(previous[k]==v for k,v in entry.items()):
        return _view(w,raw,value,state)
    _apply(state,command)
    _validate(w,receipt,state)
    entry["prior"]=previous["id"] if previous else None
    value["events"].append({"id":work.digest(entry),**entry})
    payload=_canonical(value)
    work.require(len(payload)<=MAX_LEDGER,"Knowledge ledger exceeds size bound")
    _decode(payload)
    _write(w.control/FILE,raw,payload)
    return _view(w,payload,value,state)


def apply(w,command,*,expected,actor,rationale,write_through=False):
    work.text(actor)
    work.text(rationale)
    work.require(isinstance(command,dict),"Invalid knowledge command")
    with w._locked(write_through=write_through):
        receipt=w._receipt()
        raw,value,state=_load(w,receipt)
        _expected(raw,expected)
        op=command.get("op")
        if op in ("source-create","source-revise"):
            data=artifact_tracker._file_bytes(w,command["path"])
            work.require(data is not None and _ref(data)==command["original"],"Source bytes differ from exact revision")
            try:
                data.decode("utf-8")
            except UnicodeDecodeError as exc:
                raise TypedNodeError("Only exact UTF-8 text representations are supported") from exc
            work.require(command["representation"]==command["original"],"Source representation differs")
            w.store.put(data)
        elif op=="excerpt-create":
            source=_source_revision(state,command["source"],command["source_revision"])
            data=w.store.read(work.ref(source["representation"]))
            start,end=command["start"],command["end"]
            work.require(type(start) is int and type(end) is int and 0<=start<end<=len(data),"Invalid exact byte selector")
            quote=data[start:end]
            try:
                quote.decode("utf-8")
            except UnicodeDecodeError as exc:
                raise TypedNodeError("Excerpt splits a UTF-8 character") from exc
            work.require(_ref(quote)==command["quote"],"Excerpt bytes differ from supplied revision")
            w.store.put(quote)
        elif op not in ("interpretation-create","interpretation-revise","lesson-create"):
            raise TypedNodeError("Use separate explicit promotion operations")
        return _append(w,receipt,raw,value,state,command,actor,rationale)


def prepare_promotion(w,identity,*,expected,authority,rule_id,actor,rationale,write_through=False):
    from .typed_nodes import NODE_FILE, NodeAuthority
    from .model import Rule
    from dataclasses import replace
    work.text(actor)
    work.text(rationale)
    work.identity(rule_id)
    with w._locked(write_through=write_through):
        receipt=w._receipt()
        raw,value,state=_load(w,receipt)
        _expected(raw,expected)
        lesson=state["lessons"].get(identity)
        work.require(lesson is not None and lesson["proposed_rule"] is not None,"Exact lesson with Rule proposal required")
        if lesson["promotion"] is not None:
            p=lesson["promotion"]
            work.require(p["state"]=="prepared" and p["rule_id"]==rule_id and work.ref(p["before"])==authority,
                         "Different promotion already prepared or applied")
            return _view(w,raw,value,state)
        path=w._node(lesson["owner"])/NODE_FILE
        before=_read(path)
        work.require(before is not None and ObjectRef.of(before)==authority,"Stale promotion authority")
        node=NodeAuthority.decode(before)
        work.require(not any(r.id==rule_id for r in node.rules),"Promotion requires unused Rule ID")
        proposal=lesson["proposed_rule"]
        rule=Rule(rule_id,proposal["title"],proposal["statement"],proposal["why"],proposal["group"],node.metadata.id,node.metadata.name)
        after=replace(node,rules=(*node.rules,rule)).encode()
        NodeAuthority.decode(after)
        w.store.put(before)
        w.store.put(after)
        return _append(w,receipt,raw,value,state,{"op":"prepare-promotion","id":identity,"rule_id":rule_id,
                       "before":_ref(before),"after":_ref(after)},actor,rationale)


def apply_promotion(w,identity,*,expected,actor,rationale,write_through=False):
    """Explicit local Rule creation; recover only the exact prepared postimage.

    Intent precedes the domain write. An interruption leaves a prepared record
    whose exact pre/post images permit explicit retry. No upstream publication.
    """
    from .typed_nodes import NODE_FILE, rule_revision
    from .domain_commands import DomainCommands
    work.text(actor)
    work.text(rationale)
    with w._locked():
        receipt=w._receipt()
        raw,value,state=_load(w,receipt)
        _expected(raw,expected)
        lesson=state["lessons"].get(identity)
        p=lesson.get("promotion") if lesson else None
        work.require(p is not None,"No exact prepared promotion")
        rule=_promotion_material(w,lesson,p)
        path=w._node(lesson["owner"])/NODE_FILE
        actual=_read(path)
        work.require(actual is not None,"Promotion authority absent")
        if p["state"]=="applied":
            return _view(w,raw,value,state)
        revision=ObjectRef.of(actual)
        before,after=work.ref(p["before"]),work.ref(p["after"])
        work.require(revision in (before,after),"Promotion authority changed; refuse ambiguous recovery")
    if revision==before:
        DomainCommands(w,project_owned=write_through).put_rule(lesson["owner"],expected=before,rule_id=p["rule_id"],
            title=rule.title,statement=rule.statement,why=rule.why,group=rule.group,create=True)
    with w._locked(write_through=write_through):
        receipt=w._receipt()
        raw,value,state=_load(w,receipt)
        _expected(raw,expected)
        actual=_read(path)
        work.require(actual is not None and ObjectRef.of(actual)==after,"Promotion outcome differs from exact prepared postimage")
        return _append(w,receipt,raw,value,state,{"op":"record-promotion","id":identity,
                        "rule_revision":rule_revision(rule)},actor,rationale)


def render(view):
    lines=["# Local knowledge and learning","",
           "Non-normative original, excerpt and interpretation records. Promotion is separate.",
           "", "Revision: "+view["revision"], ""]
    for s in view["sources"]:
        lines.append(f"- Source {s['id']} · {s['current']['title']} · {s['current']['revision']}")
    for e in view["excerpts"]:
        lines.extend([f"- Excerpt {e['id']} · {e['source']} · {e['source_revision']}", "  "+e["text"]])
    for i in view["interpretations"]:
        lines.extend([f"- Interpretation {i['id']} · {i['current']['title']}", "  "+i["current"]["text"]])
    for l in view["lessons"]:
        state=l["promotion"]["state"] if l["promotion"] else "not promoted"
        lines.extend([f"- Lesson {l['id']} · {l['title']} · {state}", "  "+l["lesson"]])
    return "\n".join(lines)+"\n"


def preview_source(w,path):
    """Explicit bounded preview; capture still requires an exact revision."""
    data=artifact_tracker._file_bytes(w,path)
    work.require(data is not None and len(data)<=512*1024,"Source absent or exceeds inline text preview bound")
    try:
        text=data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise TypedNodeError("Only exact UTF-8 text representations are supported") from exc
    return {"path":path,"revision":_ref(data),"text":text}


def read_source(w,identity,revision):
    """Read retained exact representation, never resolve the current locator."""
    with w._locked():
        _,_,state=_load(w,w._receipt())
        row=_source_revision(state,identity,revision)
        data=w.store.read(work.ref(row["representation"]))
        work.require(len(data)<=512*1024,"Source exceeds inline text preview bound")
        return {"source":identity,"source_revision":revision,"revision":row["representation"],"text":data.decode("utf-8")}


def excerpt_preview(w,source,revision,start,end):
    with w._locked():
        _,_,state=_load(w,w._receipt())
        row=_source_revision(state,source,revision)
        data=w.store.read(work.ref(row["representation"]))
        work.require(type(start) is int and type(end) is int and 0<=start<end<=len(data),"Invalid exact byte selector")
        quote=data[start:end]
        try:
            text=quote.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise TypedNodeError("Excerpt splits a UTF-8 character") from exc
        return {"source":source,"source_revision":revision,"start":start,"end":end,"quote":_ref(quote),"text":text}
