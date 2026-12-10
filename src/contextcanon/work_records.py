"""Optional owner-local work authority, replayed from explicit immutable events.

Native Issue status belongs here; external Issue status never does. A captured
external observation is historical evidence, not live provider state. Decisions
are independent objects; answering does not apply a decision or grant scope.
"""
from __future__ import annotations

from contextlib import nullcontext
from dataclasses import asdict
import json
import re

from .snapshot_engine import ObjectRef
from .typed_nodes import TypedNodeError
from .typed_workspace import _canonical, _relative, _kind, _read, _write
from . import artifact_tracker, import_findings

FILE = "work-records.json"
SCHEMA = "contextcanon/work-records/v1"
MAX_LEDGER = 16 * 1024 * 1024
MAX_EVENTS = 10000
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}")
REPO = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
HOST = re.compile(r"[a-z0-9][a-z0-9.-]*(?::[0-9]{1,5})?")
FINDING = re.compile(r"F-[0-9a-f]{64}")
TRANSITIONS = {"open": {"active", "closed"}, "active": {"open", "closed"},
               "closed": {"open", "archived"}, "archived": {"open"}}


def require(ok, message):
    if not ok:
        raise TypedNodeError(message)


def fields(value, names):
    require(isinstance(value, dict) and set(value) == set(names.split()),
            "Invalid work record fields")


def text(value, *, limit=16000):
    require(isinstance(value, str) and bool(value.strip()) and len(value) <= limit,
            "Nonempty bounded work text required")


def identity(value):
    require(isinstance(value, str) and ID.fullmatch(value) is not None, "Invalid stable work identity")


def ref(value):
    try:
        r = ObjectRef(**value)
        require(r.size <= artifact_tracker.MAX_FILE, "Work evidence exceeds size bound")
        return r
    except (ValueError, TypeError) as exc:
        raise TypedNodeError("Invalid work evidence reference") from exc


def digest(value):
    return ObjectRef.of(_canonical(value)).sha256


def string_list(value, *, paths=False):
    require(isinstance(value, list) and len(value) <= 100, "Bounded ordered list required")
    for item in value:
        text(item, limit=4096)
        if paths:
            _relative(item)
    require(len(set(value)) == len(value), "Duplicate work list entry")


def provider(value):
    fields(value, "kind host repository number")
    require(value["kind"] in ("github", "github-local"), "Unsupported external Issue authority")
    require(isinstance(value["host"], str) and HOST.fullmatch(value["host"]), "Invalid provider host")
    require(value["kind"] != "github" or value["host"] == "github.com", "GitHub authority host mismatch")
    require(value["kind"] != "github-local" or value["host"] != "github.com", "Local authority host mismatch")
    require(isinstance(value["repository"], str) and REPO.fullmatch(value["repository"]), "Invalid repository identity")
    require(all(p not in (".", "..") for p in value["repository"].split("/")), "Invalid repository identity")
    require(type(value["number"]) is int and 0 < value["number"] < 2**31, "Invalid Issue number")


def provider_key(value):
    return (value["host"], value["repository"].casefold(), value["number"])


def _issue_spec(value):
    fields(value, "id owner title goal criteria priority paths prerequisites links")
    identity(value["id"])
    _relative(value["owner"])
    text(value["title"], limit=1000)
    text(value["goal"])
    string_list(value["criteria"])
    require(bool(value["criteria"]), "Explicit acceptance criteria required")
    require(type(value["priority"]) is int and 0 <= value["priority"] <= 100, "Invalid local priority")
    string_list(value["paths"], paths=True)
    string_list(value["prerequisites"])
    for item in value["prerequisites"]:
        identity(item)
    require(isinstance(value["links"], list) and len(value["links"]) <= 100, "Bounded links required")
    seen = set()
    for link in value["links"]:
        fields(link, "kind id")
        if link["kind"] == "import":
            require(isinstance(link["id"], str) and FINDING.fullmatch(link["id"]), "Invalid import finding identity")
        elif link["kind"] == "artifact":
            identity(link["id"])
        else:
            raise TypedNodeError("Unsupported work link")
        key = (link["kind"], link["id"])
        require(key not in seen, "Duplicate work link")
        seen.add(key)


def _cycle(issues):
    # Kahn traversal avoids recursion depth and does not infer ordering from IDs.
    pending = {i: set(v["spec"]["prerequisites"]) for i, v in issues.items()}
    require(all(deps <= pending.keys() for deps in pending.values()), "Unknown Issue prerequisite")
    while pending:
        ready = {i for i, deps in pending.items() if not deps}
        require(bool(ready), "Issue prerequisite cycle")
        pending = {i: deps - ready for i, deps in pending.items() if i not in ready}


def readiness(issues, decisions, key):
    issue = issues[key]
    blockers = []
    unknown = []
    for dep in issue["spec"]["prerequisites"]:
        other = issues[dep]
        if other["authority"] is not None:
            unknown.append(dep)
        elif other["status"] not in ("closed", "archived"):
            blockers.append(dep)
    blockers.extend(d["id"] for d in decisions.values() if key in d["issues"]
                    and d["blocking"] and d["state"] != "applied")
    return {"state": "blocked" if blockers else "unknown" if unknown else "ready",
            "blockers": sorted(blockers), "unknown": sorted(unknown)}


def _apply(issues, decisions, command):
    """Validate and replay one exact domain event, without I/O."""
    require(isinstance(command, dict) and isinstance(command.get("op"), str), "Invalid work command")
    op = command["op"]
    if op in ("create", "link-external"):
        fields(command, "op spec" if op == "create" else "op spec provider")
        spec = command["spec"]
        _issue_spec(spec)
        key = spec["id"]
        require(key not in issues and key not in decisions, "Work ID already allocated")
        authority = None if op == "create" else command["provider"]
        if authority is not None:
            provider(authority)
            require(not any(v["authority"] is not None and provider_key(v["authority"]) == provider_key(authority)
                            for v in issues.values()), "External Issue already linked")
        issues[key] = {"spec": spec, "authority": authority, "status": "open" if authority is None else None,
                       "observation": None}
    elif op == "revise":
        fields(command, "op spec")
        spec = command["spec"]
        _issue_spec(spec)
        key = spec["id"]
        require(key in issues and issues[key]["spec"]["owner"] == spec["owner"], "Issue owner or ID cannot change")
        # External title/goal here are local work intent, never provider title/body.
        require(issues[key]["status"] not in ("closed", "archived"), "Reopen native Issue before editing")
        issues[key]["spec"] = spec
    elif op == "transition":
        fields(command, "op id status")
        key = command["id"]
        identity(key)
        require(key in issues and issues[key]["authority"] is None, "Native Issue status only; external status is provider-owned")
        previous = issues[key]["status"]
        target = command["status"]
        require(isinstance(target, str) and target in TRANSITIONS[previous], "Invalid Issue lifecycle transition")
        if target in ("active", "closed"):
            require(readiness(issues, decisions, key)["state"] == "ready", "Issue has unresolved prerequisites or Decisions")
        issues[key]["status"] = target
    elif op == "close-reviewed":
        fields(command, "op id proof")
        key = command["id"]
        identity(key)
        ref(command["proof"])
        require(key in issues and issues[key]["authority"] is None, "Native Issue closure only")
        require(issues[key]["status"] in ("open","active"), "Reopen native Issue before closure")
        require(readiness(issues,decisions,key)["state"]=="ready","Issue has unresolved prerequisites or Decisions")
        issues[key]["status"]="closed"
    elif op == "observe-external":
        fields(command, "op id observation")
        key = command["id"]
        identity(key)
        require(key in issues and issues[key]["authority"] is not None, "External Issue link required")
        obs = command["observation"]
        fields(obs, "provider title state updated_at evidence")
        provider(obs["provider"])
        require(provider_key(obs["provider"]) == provider_key(issues[key]["authority"])
                and obs["provider"]["kind"] == issues[key]["authority"]["kind"], "External observation authority differs")
        text(obs["title"], limit=1000)
        text(obs["updated_at"], limit=100)
        require(obs["state"] in ("open", "closed"), "Invalid external observed state")
        ref(obs["evidence"])
        issues[key]["observation"] = obs
    elif op == "ask":
        fields(command, "op id owner question options issues blocking")
        key = command["id"]
        identity(key)
        require(key not in issues and key not in decisions, "Work ID already allocated")
        _relative(command["owner"])
        text(command["question"])
        string_list(command["options"])
        string_list(command["issues"])
        require(bool(command["issues"]) and all(i in issues for i in command["issues"]), "Exact affected Issues required")
        require(type(command["blocking"]) is bool, "Explicit Decision blocking policy required")
        decisions[key] = {k: v for k, v in command.items() if k != "op"}
        decisions[key].update(state="pending", answer=None)
    elif op in ("answer", "apply-decision"):
        fields(command, "op id answer" if op == "answer" else "op id")
        key = command["id"]
        identity(key)
        require(key in decisions, "Unknown Decision identity")
        d = decisions[key]
        if op == "answer":
            require(d["state"] == "pending", "Decision already answered; no silent replacement")
            text(command["answer"])
            d.update(state="answered", answer=command["answer"])
        else:
            require(d["state"] == "answered", "Only an explicitly answered Decision can be applied")
            d["state"] = "applied"
    else:
        raise TypedNodeError("Unknown work operation")
    _cycle(issues)


def decode(data):
    try:
        value = json.loads(data)
        fields(value, "schema conversion events")
        require(_canonical(value) == data and value["schema"] == SCHEMA, "Invalid work ledger schema")
        ref(value["conversion"])
        require(isinstance(value["events"], list) and len(value["events"]) <= MAX_EVENTS, "Work event bound exceeded")
        issues, decisions, seen = {}, {}, set()
        prior = None
        for event in value["events"]:
            fields(event, "id prior actor rationale command")
            text(event["actor"], limit=1000)
            text(event["rationale"])
            require(event["prior"] == prior and event["id"] == digest({k:v for k,v in event.items() if k!="id"})
                    and event["id"] not in seen, "Invalid work event chain")
            _apply(issues, decisions, event["command"])
            seen.add(event["id"])
            prior = event["id"]
        return value, issues, decisions
    except (ValueError, TypeError, KeyError, AttributeError, UnicodeError) as exc:
        raise TypedNodeError("Invalid work ledger: " + str(exc)) from exc


def retained_refs(data):
    value, _, _ = decode(data)
    result = {(ref(value["conversion"]), "conversion")}
    for event in value["events"]:
        command = event["command"]
        if command["op"] == "observe-external":
            result.add((ref(command["observation"]["evidence"]), "leaf"))
        elif command["op"] == "close-reviewed":
            result.add((ref(command["proof"]), "closure-proof"))
    return sorted(result, key=lambda pair: (pair[0].sha256, pair[1]))


def _validate_owners(w, receipt, issues, decisions):
    owners = {n.path for n in receipt.nodes}
    require(all(i["spec"]["owner"] in owners for i in issues.values())
            and all(d["owner"] in owners for d in decisions.values()), "Unauthorized work owner")
    # Scope declarations are task intent only, not filesystem authority.
    for i in issues.values():
        for p in i["spec"]["paths"]:
            _relative(p)


def _load(w, receipt):
    path = w.control / FILE
    if _kind(path) and path.stat().st_size > MAX_LEDGER:
        raise TypedNodeError("Work ledger exceeds size bound")
    raw = _read(path)
    conversion = asdict(ObjectRef.of(receipt.encode()))
    value, issues, decisions = decode(raw) if raw is not None else (
        {"schema": SCHEMA, "conversion": conversion, "events": []}, {}, {})
    require(value["conversion"] == conversion, "Work ledger belongs to different conversion")
    _validate_owners(w, receipt, issues, decisions)
    if raw is not None:
        for item, _ in retained_refs(raw):
            w.store.read(item)
        from .issue_provider import normalize
        prior_issues,prior_decisions={},{}
        prefix={"schema":SCHEMA,"conversion":conversion,"events":[]}
        for event in value["events"]:
            command = event["command"]
            if command["op"] == "observe-external":
                obs = command["observation"]
                require(normalize(obs["provider"], w.store.read(ref(obs["evidence"]))) == obs,
                        "Retained external observation differs from evidence")
            elif command["op"] == "close-reviewed":
                from .work_closure import decode_proof
                proof=decode_proof(w.store.read(ref(command["proof"])))
                key=command["id"]
                require(key in prior_issues,"Closure proof Issue absent")
                prior_issue={**prior_issues[key],"readiness":readiness(prior_issues,prior_decisions,key),
                             "provider_freshness":None}
                require(proof["issue"]==prior_issue and proof["work_revision"]==asdict(ObjectRef.of(_canonical(prefix))),
                        "Closure proof differs from exact preceding work state")
                for evidence in proof["evidence"]:
                    w.store.read(ref(evidence["revision"]))
            _apply(prior_issues,prior_decisions,command)
            prefix["events"].append(event)
    return raw, value, issues, decisions


def _validate_links(w, receipt, issues):
    _, imports = import_findings._load(w, receipt)
    _, artifacts = artifact_tracker._read_ledger(w, receipt)
    for item in issues.values():
        for link in item["spec"]["links"]:
            if link["kind"] == "import":
                require(link["id"] in imports["findings"], "Unknown local import finding")
            else:
                require(link["id"] in artifacts["tracks"], "Unknown local artifact relationship")


def _view(raw, value, issues, decisions):
    rows = []
    for key, issue in sorted(issues.items(), key=lambda pair: (pair[1]["spec"]["priority"], pair[0])):
        rows.append({**issue, "readiness": readiness(issues, decisions, key),
                     "provider_freshness": "unknown" if issue["authority"] is not None else None})
    result = {"schema": "contextcanon/work-records-view/v1",
              "ledger_revision": asdict(ObjectRef.of(raw)) if raw is not None else None,
              "issues": rows, "decisions": [d for _, d in sorted(decisions.items())],
              "history": value["events"]}
    return {**result, "revision": digest(result)}


def observe(w):
    with w._locked():
        receipt = w._receipt()
        raw, value, issues, decisions = _load(w, receipt)
        _validate_links(w, receipt, issues)
        return _view(raw, value, issues, decisions)


def apply(w, command, *, expected, actor, rationale, evidence=None, write_through=False):
    text(actor, limit=1000)
    text(rationale)
    from .durable_transaction import durable_mutation
    if write_through and (not isinstance(command, dict) or command.get("op") in {"observe-external", "link-external"} or evidence is not None):
        raise TypedNodeError("Write-through is not yet qualified for external evidence or linking")
    with w._locked(), (durable_mutation(w) if write_through else nullcontext()):
        receipt = w._receipt()
        raw, value, issues, decisions = _load(w, receipt)
        require((ObjectRef.of(raw) if raw is not None else None) == expected, "Stale work ledger revision")
        # Idempotent exact retry at the current ledger revision only.
        entry = {"actor": actor, "rationale": rationale, "command": command}
        prior = value["events"][-1] if value["events"] else None
        require(isinstance(command, dict), "Invalid work command")
        if command.get("op") == "observe-external":
            from .issue_provider import normalize
            require(isinstance(evidence, bytes) and ObjectRef.of(evidence) == ref(command["observation"]["evidence"]),
                    "Exact external observation evidence required")
            require(normalize(command["observation"]["provider"], evidence) == command["observation"],
                    "External observation differs from exact provider response")
        else:
            require(evidence is None, "Unexpected external evidence")
        if prior and all(prior[k] == v for k, v in entry.items()):
            return _view(raw, value, issues, decisions)
        require(command.get("op")!="close-reviewed","Use explicit verified closure operation")
        if command.get("op")=="transition" and command.get("status")=="closed":
            from .work_closure import requires_review_locked
            require(not requires_review_locked(w,receipt,issues,command["id"]),
                    "Grouped or task-linked Issue requires explicit evidence closure")
        if evidence is not None:
            require(w.store.put(evidence) == ref(command["observation"]["evidence"]), "External evidence mismatch")
        return _commit_locked(w,receipt,raw,value,issues,decisions,entry)


def _commit_locked(w,receipt,raw,value,issues,decisions,entry):
    """Internal commit seam; caller must hold workspace lock and validate authority."""
    _apply(issues,decisions,entry["command"])
    _validate_owners(w,receipt,issues,decisions)
    _validate_links(w,receipt,issues)
    prior=value["events"][-1] if value["events"] else None
    entry={**entry,"prior":prior["id"] if prior else None}
    value["events"].append({"id":digest(entry),**entry})
    payload=_canonical(value)
    require(len(payload)<=MAX_LEDGER,"Work ledger exceeds size bound")
    decode(payload)
    _write(w.control/FILE,raw,payload)
    return _view(payload,value,issues,decisions)


def render(view, mode="state"):
    lines = ["# Local work " + mode, "", "Derived view; not normative Context or external Issue authority.",
             "", "Revision: " + view["revision"], ""]
    if mode == "history":
        for e in view["history"]:
            lines.append(f"- {e['id'][:12]} · {e['command']['op']} · {e['actor']} — {e['rationale']}")
    else:
        for row in view["issues"]:
            spec = row["spec"]
            if mode == "plan" and row["status"] in ("closed", "archived"):
                continue
            state = row["status"] if row["authority"] is None else "external · freshness unknown"
            lines.append(f"- {spec['id']} · {spec['title']} · {state} · {row['readiness']['state']}")
            if mode == "plan":
                lines.append("  - Goal: " + spec["goal"])
                lines.extend("  - Criterion: " + criterion for criterion in spec["criteria"])
            if row["authority"] is not None:
                a = row["authority"]
                lines.append(f"  - Authority: {a['host']}/{a['repository']}#{a['number']}")
                if row["observation"]:
                    lines.append("  - Last observed: " + row["observation"]["state"] + " (not current verification)")
        lines += ["", "## Decisions"]
        for d in view["decisions"]:
            lines.append(f"- {d['id']} · {d['state']} · {d['question']}")
            if d["answer"] is not None:
                lines.append("  - Answer: " + d["answer"])
    return "\n".join(lines) + "\n"
