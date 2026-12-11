"""Versioned descriptive process help, not an executor or policy authority.

Definitions and suggested paths mirror the bounded product operations.
Object-specific prerequisites come from current domain observations; actual
commands remain the only authoritative validators of transitions.
"""
from .dependency_core import GraphError

VERSION = "contextcanon/process-guidance/v1"

# Each state: concise meaning, descriptive possible next actions (not grants).
CATALOG = {
    "issue": {
        "authority": "Native local Issue or external provider; local readiness is independent of provider status.",
        "states": {
            "open": ("Native Issue is open; execution has not been inferred.", ["Review goal, criteria and prerequisites.", "Explicitly set active or close with rationale when permitted."]),
            "active": ("Native work marked active, not a guarantee of execution or result acceptance.", ["Continue work or record result.", "Return to open or explicitly close when permitted."]),
            "closed": ("Native closure explicitly recorded; this is not a provider update.", ["Archive or explicitly reopen."]),
            "archived": ("Closed work intentionally archived; history retained.", ["Explicitly reopen when needed."]),
            "external": ("External provider owns Issue status; local record carries work intent and last observation only.", ["Explicitly read the configured provider or import an exact response.", "Do not edit provider status locally."]),
        },
    },
    "readiness": {
        "authority": "Derived from declared prerequisites and blocking Decisions, not an execution permission.",
        "states": {
            "ready": ("Declared local prerequisites are satisfied and blocking Decisions applied.", ["Review actual scope and applicable Context.", "Optionally generate or prepare a task brief."]),
            "blocked": ("At least one declared local prerequisite or Decision blocks work.", ["Inspect exact blockers.", "Resolve prerequisites and explicitly answer/apply Decisions; reobserve."]),
            "unknown": ("At least one prerequisite lacks current authoritative information.", ["Obtain explicit provider observation or clarify dependency.", "Do not infer satisfaction from a historical provider response."]),
        },
    },
    "decision": {
        "authority": "Explicit project-owned Decision record; an answer is not a project edit.",
        "states": {
            "pending": ("Question has no recorded answer.", ["Answer explicitly with actor and rationale.", "Review affected work and any blocking policy."]),
            "answered": ("Answer recorded; application has not been recorded.", ["Carry out the separately authorized action.", "Record application explicitly when actually applied."]),
            "applied": ("Application recorded; does not itself execute or authorize changes.", ["Reobserve affected Issues and preserve the Decision history."]),
        },
    },
    "task": {
        "authority": "Optional prepared attempt and exact result/review evidence; not Issue authority.",
        "states": {
            "prepared": ("Ready brief and selected input bytes sealed under an attempt ID.", ["Perform only separately authorized work.", "Submit exact before/after revisions and evidence."]),
            "submitted": ("Immutable result recorded, not accepted.", ["Review each declared criterion and exact evidence.", "Accept or reject explicitly; stale inputs require new preparation."]),
            "accepted": ("Explicit criterion review accepted the exact result.", ["Recheck freshness before relying on it.", "Issue closure is a separate explicit action."]),
            "rejected": ("Explicit review rejected the result; its evidence is retained.", ["Prepare a new attempt if needed.", "Do not overwrite the old result."]),
        },
    },
    "lesson": {
        "authority": "Non-normative lesson and proposed Rule; authored Context is separate authority.",
        "states": {
            "not-promoted": ("Lesson recorded with exact basis; no normative Rule created.", ["Review evidence and optional Rule proposal.", "Prepare explicit promotion with exact target authority."]),
            "prepared": ("Promotion intent binds exact authority preimage and postimage.", ["Apply explicitly through domain authoring.", "If interrupted, recover only against exact prepared postimage."]),
            "applied": ("Exact local Rule promotion recorded; later edits may change current Rule.", ["Inspect authored Rule and current revision.", "Any publication or consumer adoption is separate."]),
        },
    },
    "import": {
        "authority": "Consumer-owned exact accepted pin, independent of findings and implementation.",
        "states": {
            "exact": ("Observed candidate matches exact accepted binding.", ["No import change review needed for this observation.", "Implementation still requires its own assessment."]),
            "unchanged-relevant-projection": ("Candidate differs, but relevant exported projection is unchanged.", ["Do not infer downstream change.", "Keep accepted pin until explicitly reviewed if needed."]),
            "review-required": ("Relevant candidate projection differs from accepted projection.", ["Record reconciliation and explicit finding disposition.", "Review/accept exact candidate separately; inspect artifacts."]),
            "unknown": ("Candidate observation unavailable or unresolved.", ["Restore authorized source availability.", "Preserve existing pin and historical findings."]),
        },
    },
    "artifact": {
        "authority": "Explicit owner-local assessment of exact source and dependent revisions and evidence.",
        "states": {
            "unknown": ("At least one endpoint cannot be observed reliably.", ["Resolve exact authorized endpoint; do not assess unknown bytes."]),
            "endpoint-absent": ("At least one explicitly declared endpoint is absent.", ["Inspect scope and source applicability.", "No assessment until exact endpoints present."]),
            "not-assessed": ("Current exact endpoints have no explicit assessment.", ["Inspect both revisions and record evidence-backed assessment."]),
            "review-required": ("Current revision vector differs from last assessed vector.", ["Reassess exact source/dependent revisions and evidence."]),
            "compliant": ("Explicit assessment declared the current vector compliant.", ["Reobserve on change; no blanket project compliance claim."]),
            "inapplicable": ("Explicit assessment declared the current vector inapplicable.", ["Reobserve on change; applicability is revision-bound."]),
            "needs-change": ("Explicit assessment identified needed change; prior confirmed baseline retained.", ["Plan local work, implement within authorization, then verify and reassess."]),
        },
    },
}


def describe(process, state=None):
    if process not in CATALOG:
        raise GraphError("Unknown descriptive process")
    entry=CATALOG[process]
    if state is not None and state not in entry["states"]:
        raise GraphError("Unknown descriptive process state")
    states={key:{"meaning":value[0],"next_actions":value[1]}
            for key,value in entry["states"].items()}
    return {"schema":VERSION,"process":process,"authority":entry["authority"],
            "descriptive_only":True,"states":states,"selected":state,
            "current":states[state] if state is not None else None}


def for_object(workspaces,scope,process,identity,*,unavailable=(),routes=()):
    """Explain current observed facts without performing a transition."""
    if scope not in workspaces:
        raise GraphError("Object outside authorized guidance scope")
    w=workspaces[scope]
    facts={}
    if process in ("issue","readiness","decision"):
        from .work_records import observe
        view=observe(w)
        if process=="decision":
            row=next((r for r in view["decisions"] if r["id"]==identity),None)
            if row is None:
                raise GraphError("Unknown Decision")
            state=row["state"]
            facts={"blocking":row["blocking"],"affected_issues":row["issues"]}
        else:
            row=next((r for r in view["issues"] if r["spec"]["id"]==identity),None)
            if row is None:
                raise GraphError("Unknown Issue")
            state=row["readiness"]["state"] if process=="readiness" else row["status"] or "external"
            facts={"readiness":row["readiness"],"provider_freshness":row["provider_freshness"]}
    elif process=="task":
        from .task_records import observe
        view=observe(w)
        row=next((r for r in view["tasks"] if r["id"]==identity),None)
        if row is None:
            raise GraphError("Unknown task attempt")
        state=row["recorded_state"]
        facts={"freshness":row["freshness"],"brief_revision":row["brief_revision"],"issue":row["issue"]}
    elif process=="lesson":
        from .knowledge_records import observe
        view=observe(w)
        row=next((r for r in view["lessons"] if r["id"]==identity),None)
        if row is None:
            raise GraphError("Unknown lesson")
        state=row["promotion"]["state"] if row["promotion"] else "not-promoted"
        facts={"promotion":row["promotion"],"has_rule_proposal":row["proposed_rule"] is not None}
    elif process in ("import","artifact"):
        from .work_status import observe
        view=observe(workspaces,scope,unavailable=unavailable,routes=routes)
        if process=="artifact":
            rows=(view["artifacts"] or {}).get("tracks",[])
            row=next((r for r in rows if r["spec"]["id"]==identity),None)
            if row is None:
                raise GraphError("Artifact not observed in explicit scope")
            state=row["status"]
            facts={"source_changed":row["source_changed"],"dependent_changed":row["dependent_changed"],
                   "finding":row["finding"]}
        else:
            row=next((r for r in view["imports"]["current"] if r["finding_id"]==identity),None)
            if row is None:
                raise GraphError("Current import finding not observed in explicit scope")
            state=row["state"]
            facts={"version_conflict":row["version_conflict"],"consumer":row["consumer"]["path"],
                   "provider":row["provider_id"]}
    else:
        raise GraphError("Unknown descriptive process")
    return {**describe(process,state),"object":{"scope":scope,"id":identity,"facts":facts}}


def render(value):
    lines=["# Process Guidance · "+value["process"],"",value["authority"],"",
           "Descriptive only. Actual domain commands validate authority, revisions and transitions.",""]
    states=value["states"] if value["selected"] is None else {value["selected"]:value["current"]}
    for state,row in states.items():
        lines.extend(["## "+state,"",row["meaning"],""])
        lines.extend("- "+action for action in row["next_actions"])
        lines.append("")
    if "object" in value:
        import json
        lines.extend(["Observed facts: "+json.dumps(value["object"],ensure_ascii=False,sort_keys=True),""])
    return "\n".join(lines)
