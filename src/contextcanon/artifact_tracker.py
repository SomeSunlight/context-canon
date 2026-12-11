"""Opt-in project-owned artifact lineage and independently reviewed revisions.

The ledger is operational authority, never part of normative Context. It
references existing files (no generated copies in the checkout). Explicit
assessments seal exact source/dependent/evidence bytes in the Snapshot Engine;
the existing durable checkpoint retains their reachable closure. No inference
of applicability or compliance, no cross-repository writes, no automatic edit.
"""
from __future__ import annotations

from dataclasses import asdict
import json
from pathlib import PurePosixPath
import re

from .snapshot_engine import ObjectRef
from .typed_nodes import TypedNodeError
from .typed_workspace import _canonical, _kind, _read, _relative, _write
from .typed_resources import RESERVED

FILE = "artifact-state.json"
SCHEMA = "contextcanon/artifact-state/v1"
MAX_FILE = 32 * 1024 * 1024
MAX_LEDGER = 16 * 1024 * 1024
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}")
RELATIONS = {"implements", "verifies", "derived-from", "depends-on"}
DISPOSITIONS = {"compliant", "inapplicable", "needs-change"}


def _require(condition, message):
    if not condition:
        raise TypedNodeError(message)


def _text(value):
    return isinstance(value, str) and bool(value.strip()) and len(value) <= 16000


def _identity(value):
    return isinstance(value, str) and ID.fullmatch(value) is not None


def _file(value):
    _relative(value)
    _require(value != "." and PurePosixPath(value).name.casefold() not in RESERVED,
             "Artifact must be an authored project file, not generated/control authority")
    return value


def _ref(value):
    try:
        ref = ObjectRef(**value)
        _require(ref.size <= MAX_FILE, "Artifact material exceeds bounded size")
        return ref
    except (ValueError, TypeError) as exc:
        raise TypedNodeError("Invalid artifact byte reference") from exc


def _fields(value, fields):
    return isinstance(value, dict) and set(value) == set(fields)


def _spec(spec):
    _require(_fields(spec, ("id","owner","source","dependent","relation","title")),
             "Invalid artifact declaration fields")
    _require(_identity(spec["id"]) and _text(spec["title"]) and spec["relation"] in RELATIONS,
             "Invalid artifact identity, title or relationship")
    _relative(spec["owner"])
    _file(spec["dependent"])
    s = spec["source"]
    _require(isinstance(s, dict), "Invalid artifact source")
    if s.get("kind") == "file":
        _require(_fields(s, ("kind","path")), "Invalid file source fields")
        _file(s["path"])
        _require(s["path"].casefold() != spec["dependent"].casefold(), "Self artifact dependency")
    elif s.get("kind") == "rule":
        _require(_fields(s, ("kind","origin","rule")) and _text(s["origin"]) and _text(s["rule"]),
                 "Rule source requires exact origin Node ID and Rule ID")
    else:
        raise TypedNodeError("Unsupported artifact source kind")


def _vector(value):
    _require(_fields(value, ("source","dependent")), "Invalid artifact revision vector")
    for v in value.values():
        _require(_fields(v, ("state","revision")) and v["state"] in ("present","absent","unknown"),
                 "Invalid artifact endpoint observation")
        if v["state"] == "present":
            _ref(v["revision"])
        else:
            _require(v["revision"] is None, "Unavailable endpoint cannot claim exact bytes")


def _finding(identity, vector):
    return "AF-" + ObjectRef.of(_canonical([identity, vector])).sha256


def _decision_key(review):
    return "AD-" + ObjectRef.of(_canonical(review)).sha256


def decode(data):
    """Strict ledger format and referential integrity; no implicit migration."""
    try:
        value = json.loads(data)
        _require(_canonical(value) == data and _fields(value, ("schema","conversion","tracks"))
                 and value["schema"] == SCHEMA and isinstance(value["tracks"], dict),
                 "Invalid artifact ledger schema")
        _ref(value["conversion"])
        for identity, item in value["tracks"].items():
            _require(_fields(item, ("spec","findings","reviews")), "Invalid artifact track")
            _spec(item["spec"])
            _require(identity == item["spec"]["id"] and isinstance(item["findings"], dict)
                     and isinstance(item["reviews"], list), "Invalid track identity or history")
            for key, vector in item["findings"].items():
                _vector(vector)
                _require(key == _finding(identity, vector), "Artifact finding identity mismatch")
            prior = None
            for row in item["reviews"]:
                _require(_fields(row, ("id","finding","disposition","actor","rationale","evidence","prior"))
                         and row["prior"] == prior and row["finding"] in item["findings"]
                         and row["disposition"] in DISPOSITIONS and _text(row["actor"])
                         and _text(row["rationale"]), "Invalid artifact review chain")
                vector = item["findings"][row["finding"]]
                _require(all(v["state"] == "present" for v in vector.values()),
                         "Review requires two known exact endpoints")
                ev = row["evidence"]
                _require(_fields(ev, ("path","revision")), "Invalid review evidence")
                _file(ev["path"])
                _ref(ev["revision"])
                _require(row["id"] == _decision_key({k:v for k,v in row.items() if k!="id"}),
                         "Artifact review identity mismatch")
                prior = row["id"]
        return value
    except (ValueError, TypeError, KeyError, AttributeError, UnicodeError) as exc:
        raise TypedNodeError("Invalid artifact ledger: " + str(exc)) from exc


def retained_refs(data):
    """Exact material referenced by explicit decisions, not arbitrary hash fields."""
    value = decode(data)
    result = {(_ref(value["conversion"]), "conversion")}
    for item in value["tracks"].values():
        for row in item["reviews"]:
            vector = item["findings"][row["finding"]]
            result.update((_ref(v["revision"]), "leaf") for v in vector.values())
            result.add((_ref(row["evidence"]["revision"]), "leaf"))
    return result


def _read_ledger(w, receipt):
    path = w.control / FILE
    if _kind(path) and path.stat().st_size > MAX_LEDGER:
        raise TypedNodeError("Artifact ledger exceeds size bound")
    raw = _read(path)
    conversion = asdict(ObjectRef.of(receipt.encode()))
    value = {"schema": SCHEMA, "conversion": conversion, "tracks": {}} if raw is None else decode(raw)
    _require(value["conversion"] == conversion, "Artifact ledger belongs to different conversion")
    for item in value["tracks"].values():
        w._node(item["spec"]["owner"])
    if raw is not None:
        for ref, kind in retained_refs(raw):
            w.store.read(ref)
    return raw, value


def _file_bytes(w, relative):
    """Explicit regular-file read, never follow redirects or scan unrelated files."""
    parts = PurePosixPath(_file(relative)).parts
    current = w.repo
    for part in parts[:-1]:
        current /= part
        if not _kind(current, directory=True):
            return None
    path = current / parts[-1]
    if not _kind(path):
        return None
    if path.stat().st_size > MAX_FILE:
        raise TypedNodeError("Artifact file exceeds bounded read size")
    data = path.read_bytes()
    _require(len(data) <= MAX_FILE, "Artifact file exceeds bounded read size")
    return data


def _endpoint(data, *, unknown=False):
    return {"state": "unknown" if unknown else "absent" if data is None else "present",
            "revision": None if data is None else asdict(ObjectRef.of(data))}


def _observed(w, compiled, spec):
    source = spec["source"]
    material = {}
    if source["kind"] == "rule":
        node = compiled[w._node(spec["owner"])]
        matches = [r for r in (*node.local_rules,*node.inherited_rules)
                   if r.origin_node_id == source["origin"] and r.id == source["rule"]]
        _require(len(matches) <= 1, "Ambiguous effective Rule identity")
        material["source"] = _canonical(asdict(matches[0])) if matches else None
        first = _endpoint(material["source"])
    else:
        try:
            material["source"] = _file_bytes(w, source["path"])
            first = _endpoint(material["source"])
        except (OSError, TypedNodeError):
            material["source"] = None
            first = _endpoint(None, unknown=True)
    try:
        material["dependent"] = _file_bytes(w, spec["dependent"])
        second = _endpoint(material["dependent"])
    except (OSError, TypedNodeError):
        material["dependent"] = None
        second = _endpoint(None, unknown=True)
    return {"source":first,"dependent":second}, material


def _view(raw, state, observations):
    rows = []
    for identity,item in sorted(state["tracks"].items()):
        vector,_ = observations[identity]
        current = _finding(identity, vector)
        latest = item["reviews"][-1] if item["reviews"] else None
        confirmed = next((r for r in reversed(item["reviews"])
                          if r["disposition"] in ("compliant","inapplicable")), None)
        baseline = item["findings"][confirmed["finding"]] if confirmed else None
        if any(v["state"] == "unknown" for v in vector.values()):
            status = "unknown"
        elif any(v["state"] != "present" for v in vector.values()):
            status = "endpoint-absent"
        elif latest and latest["finding"] == current:
            status = latest["disposition"]
        else:
            status = "review-required" if latest else "not-assessed"
        rows.append({"spec": item["spec"], "current": vector, "finding": current,
                     "persisted": current in item["findings"], "status":status,
                     "confirmed":baseline, "last_review":latest,
                     "source_changed":None if baseline is None else baseline["source"] != vector["source"],
                     "dependent_changed":None if baseline is None else baseline["dependent"] != vector["dependent"],
                     "finding_count":len(item["findings"]), "review_count":len(item["reviews"])})
    value = {"schema":"contextcanon/artifact-observation/v1",
             "ledger_revision":None if raw is None else asdict(ObjectRef.of(raw)),
             "tracks":rows, "coverage":"explicit-local-artifacts"}
    return {**value,"revision":ObjectRef.of(_canonical(value)).sha256}


def _observe(w, receipt, state):
    authorities,revisions,registry = w._active_inputs(receipt)
    compiled = w._compile(authorities,registry)
    result = {i:_observed(w,compiled,item["spec"]) for i,item in state["tracks"].items()}
    _require(w._load(receipt)[1] == revisions,"Authority changed during artifact observation")
    return result


def _expected(raw, expected):
    _require((None if raw is None else ObjectRef.of(raw)) == expected,
             "Stale artifact ledger revision")


def _save(w, raw, state, observed, receipt):
    _require(_observe(w,receipt,state) == observed,"Artifact endpoints changed; refresh and review again")
    payload = _canonical(state)
    _require(len(payload) <= MAX_LEDGER,"Artifact ledger exceeds size bound")
    decode(payload)
    _write(w.control / FILE, raw, payload)
    return _view(payload,state,observed)


def observe(w):
    with w._locked():
        receipt = w._receipt()
        raw,state = _read_ledger(w,receipt)
        return _view(raw,state,_observe(w,receipt,state))


def register(w, spec, *, expected,write_through=False):
    """Explicit stable ID, no inferred ownership, baseline or write outside this ledger."""
    _spec(spec)
    with w._locked(write_through=write_through):
        receipt = w._receipt()
        raw,state = _read_ledger(w,receipt)
        _expected(raw,expected)
        w._node(spec["owner"])
        _require(spec["id"] not in state["tracks"],"Artifact ID already registered")
        _require(not any(all(item["spec"][key] == spec[key] for key in ("owner","source","dependent","relation"))
                         for item in state["tracks"].values()),"Duplicate artifact relationship")
        state["tracks"][spec["id"]] = {"spec":spec,"findings":{},"reviews":[]}
        observed = _observe(w,receipt,state)
        return _save(w,raw,state,observed,receipt)


def refresh(w, *, expected,write_through=False):
    """Persist potential findings only, never alter dispositions or confirmed vectors."""
    with w._locked(write_through=write_through):
        receipt = w._receipt()
        raw,state = _read_ledger(w,receipt)
        _expected(raw,expected)
        observed = _observe(w,receipt,state)
        if raw is None:
            return _view(raw,state,observed)
        for identity,(vector,_) in observed.items():
            if all(v["state"] != "unknown" for v in vector.values()):
                state["tracks"][identity]["findings"].setdefault(_finding(identity,vector),vector)
        return _save(w,raw,state,observed,receipt)


def assess(w, identity, *, expected, finding, disposition, actor, rationale, evidence_path, evidence_revision,write_through=False):
    """Explicit assessment of exactly two current revisions and inspected evidence."""
    _require(disposition in DISPOSITIONS and _text(actor) and _text(rationale),
             "Explicit disposition, actor and rationale required")
    _file(evidence_path)
    with w._locked(write_through=write_through):
        receipt = w._receipt()
        raw,state = _read_ledger(w,receipt)
        _expected(raw,expected)
        _require(identity in state["tracks"],"Unknown artifact identity")
        item = state["tracks"][identity]
        observed = _observe(w,receipt,state)
        vector,material = observed[identity]
        _require(all(v["state"] == "present" for v in vector.values()),
                 "Cannot assess absent or unknown artifact endpoint")
        _require(finding == _finding(identity,vector),"Stale artifact finding")
        evidence = _file_bytes(w,evidence_path)
        _require(evidence is not None and ObjectRef.of(evidence) == evidence_revision,
                 "Stale or absent exact assessment evidence")
        item["findings"].setdefault(finding,vector)
        previous = item["reviews"][-1] if item["reviews"] else None
        entry = {"finding":finding,"disposition":disposition,"actor":actor,"rationale":rationale,
                 "evidence":{"path":evidence_path,"revision":asdict(evidence_revision)}}
        # Identical retries are no-ops rather than a second assessment.
        if previous and all(previous[k] == v for k,v in entry.items()):
            return _view(raw,state,observed)
        for key,data in material.items():
            _require(w.store.put(data) == _ref(vector[key]["revision"]),"Artifact snapshot mismatch")
        _require(w.store.put(evidence) == evidence_revision,"Evidence snapshot mismatch")
        entry["prior"] = previous["id"] if previous else None
        item["reviews"].append({"id":_decision_key(entry),**entry})
        _require(_file_bytes(w,evidence_path) == evidence,"Assessment evidence changed")
        return _save(w,raw,state,observed,receipt)


def render(result):
    lines = ["# Artifact review status", "", "Independent of normative Context acceptance.",
             "", "Observation: " + result["revision"], ""]
    for row in result["tracks"]:
        spec = row["spec"]
        lines.append(f"- {spec['id']} · {spec['title']} · {row['status']}")
        lines.append(f"  - {spec['relation']} → {spec['dependent']}; finding {row['finding']}")
        for key in ("source","dependent"):
            v = row["current"][key]
            label = v["state"] if v["revision"] is None else v["revision"]["sha256"]
            lines.append(f"  - {key}: {label}; changed since confirmed review: {row[key+'_changed']}")
        if row["last_review"]:
            lines.append("  - Last explicit assessment: " + row["last_review"]["disposition"])
    return "\n".join(lines) + "\n"
