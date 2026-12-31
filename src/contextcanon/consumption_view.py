"""Shared deterministic Markdown projections, independent of GUI/CLI transport."""
from __future__ import annotations


def _topic_name(item):
    t = item["detail"]
    return t["origin_node_name"] + "#" + t["id"]


def _heading(result):
    n = result["node"]
    meta = result["detail"]["node"]
    return [f"# {n['label']} — Effective Context", "",
            f"Scope: {n['scope']} · Node: {result['detail']['path']} · Version: {meta['version']}",
            f"Observed Context revision: {n['revision']}", "",
            "Read-only on-demand view. Apply all effective Rules. For a matching effective Topic, "
            "read every Required target before continuing; Optional targets are discretionary. "
            "Inspect a Topic with --topic ID (or Origin#ID); use its exact file target address with --read. "
            "Reuse --expect-revision with the revision above to reject a changed Context. "
            "Reference Topics are informational, not inherited Rules.", ""]


def _topic_summary(lines, item, heading="###"):
    t = item["detail"]
    required = sum(link["edge"]["kind"] == "requires" for link in item["targets"])
    optional = len(item["targets"]) - required
    lines.extend([f"{heading} {t['title']} ({_topic_name(item)})", "", t["condition"], "",
                  f"Targets: {required} Required, {optional} Optional", ""])


def render_brief(result):
    """Compact human/agent projection; not the historical Official Context format."""
    lines = _heading(result)
    for key in ("overview", "state", "plan"):
        if result["detail"][key]:
            lines.extend([f"## Local {key.title()}", "", result["detail"][key], ""])
    effective = result["effective"]
    if effective["imports"]:
        lines.extend(["## Accepted direct imports", ""])
        for item in effective["imports"]:
            meta = item["package"]["node"]
            kind = item["edge"]["kind"]
            lines.append(f"- {meta['name']} — {meta['version']} — "
                         + ("Parent (normative)" if kind == "parent" else "Reference (informational)"))
        lines.append("")
    lines.extend(["## Effective Rules", ""])
    if not effective["rules"]:
        lines.extend(["No effective Rules in this Node.", ""])
    for item in effective["rules"]:
        rule = item["detail"]
        lines.extend([f"### {rule['title']} ({rule['origin_node_name']}#{rule['id']})", "",
                      rule["statement"], ""])
        if rule["why"]:
            lines.extend(["Why: " + rule["why"], ""])
    if effective["local_changes"] or effective["removed_rules"]:
        lines.extend(["Rule exceptions/removals are already reflected in the effective Rules. "
                      "Inspect --format json for their exact records.", ""])
    lines.extend(["## Effective Topics", ""])
    if not effective["topics"]:
        lines.extend(["No effective Topics.", ""])
    previous = None
    for item in effective["topics"]:
        group = item["detail"].get("group")
        if group and previous != group:
            lines.extend([f"### {group}", ""])
        _topic_summary(lines, item, "####" if group else "###")
        previous = group
    if effective["references"]:
        lines.extend(["## Direct References — informational only", ""])
        for ref in effective["references"]:
            meta = ref["package"]["node"]
            lines.extend([f"### {meta['name']} (accepted {meta['version']})", ""])
            for item in ref["topics"]:
                _topic_summary(lines, item)
            if not ref["topics"]:
                lines.extend(["No informational Topics.", ""])
    return "\n".join(lines).rstrip() + "\n"


def render_topic(result):
    lines = _heading(result)
    topic = result["topic"]
    _topic_summary(lines, topic)
    lines.extend(["Applicability: " + result["applicability"], "", "## Exact targets", ""])
    for link in topic["targets"]:
        target = link["target"]
        intent = "Required" if link["edge"]["kind"] == "requires" else "Optional"
        lines.extend([f"- {intent}: {target['label']} [{target['kind']}; {target['availability']}]",
                      "  Locator: " + str(link["declaration"]["locator"]),
                      "  Exact occurrence: " + target["address"]])
        if link["declaration"].get("why"):
            lines.append("  Why: " + link["declaration"]["why"])
        if target["kind"] == "context":
            lines.append("  Context target: inspect the explicitly identified Context; do not infer a Parent.")
            if target["role"] == "current":
                lines.append(f"  Select --node {target['locator']!r} and --expect-revision {target['revision']} for its effective Context.")
        if target["availability"] != "known":
            lines.append("  Exact target revision unknown; do not substitute the latest or guess.")
        elif not link["in_scope"]:
            lines.append("  Another Context in the same authorized workspace.")
    return "\n".join(lines).rstrip() + "\n"


