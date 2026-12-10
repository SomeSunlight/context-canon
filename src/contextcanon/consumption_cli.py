"""Headless on-demand Context consumption over the shared observed API.

This is an isolated typed-workspace entry, not a production bootstrap or
publication command. No generated entry or running GUI is required. Manifest
authorization and exact declared Node membership remain explicit.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

from .application_api import ApplicationObservation
from .dependency_core import GraphError
from .graph_cli import load_workspaces
from .parser import ContextCanonError


def add_consumption_parser(sub):
    parser = sub.add_parser("context", help="read the effective Context on demand (no generated files)")
    parser.add_argument("--manifest", type=Path, required=True,
                        help="explicit authorized typed workspaces (registration in a later slice)")
    parser.add_argument("--scope", help="one authorized workspace scope")
    parser.add_argument("--node", help="exact repository-relative Node path; defaults to nearest declared Node of cwd")
    parser.add_argument("--format", choices=("markdown", "json", "official"), default="markdown",
                        help="compact Markdown brief, structured effective data, or exact legacy Official Context bytes")
    parser.add_argument("--expect-revision", help="refuse if selected current Context revision differs")
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--topic", help="inspect one effective or informational Topic by exact ID, alias or occurrence")
    choice.add_argument("--read", help="read exact observed document bytes by occurrence address in this workspace")


def select_node(workspaces, *, scope=None, node=None, cwd: Path):
    """Resolve an entry point only; never infer normative Parent relationships."""
    if scope is not None and scope not in workspaces:
        raise GraphError("Workspace scope is not authorized or available")
    selected = {scope: workspaces[scope]} if scope is not None else workspaces
    if node is not None:
        if len(selected) != 1:
            raise GraphError("Select --scope with an explicit --node in a multi-workspace manifest")
        name, workspace = next(iter(selected.items()))
        if node not in workspace.paths:
            raise GraphError("Node is outside the explicit authorized workspace")
        return name, workspace, node
    cwd = cwd.resolve()
    candidates = [(len((w.repo / p).parts), name, w, p)
                  for name, w in selected.items() for p in w.paths
                  if cwd.is_relative_to(w.repo / p)]
    if not candidates:
        raise GraphError("No authorized Context Node at current directory; select --scope and --node")
    nearest = max(c[0] for c in candidates)
    matches = [c for c in candidates if c[0] == nearest]
    if len(matches) != 1:
        raise GraphError("Ambiguous Context entry; select --scope and --node")
    _, name, workspace, path = matches[0]
    return name, workspace, path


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


def _topic_summary(lines, item):
    t = item["detail"]
    required = sum(link["edge"]["kind"] == "requires" for link in item["targets"])
    optional = len(item["targets"]) - required
    lines.extend([f"### {t['title']} ({_topic_name(item)})", "", t["condition"], "",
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
    for item in effective["topics"]:
        _topic_summary(lines, item)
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


def _write_text(text):
    # UTF-8 on redirected Windows pipes as well as POSIX. StringIO remains
    # supported by callers and tests; no progress on machine-readable stdout.
    if hasattr(sys.stdout, "buffer"):
        sys.stdout.buffer.write(text.encode("utf-8"))
        sys.stdout.buffer.flush()
    else:
        sys.stdout.write(text)


def handle_consumption_args(args):
    try:
        if args.read and args.format != "markdown":
            raise GraphError("--read returns exact bytes; do not combine with --format")
        if args.topic and args.format == "official":
            raise GraphError("--topic cannot be combined with exact legacy Official Context output")
        print("Observing authorized typed Context (read-only)...", file=sys.stderr, flush=True)
        workspaces, _, aliases = load_workspaces(args.manifest)
        name, workspace, path = select_node(workspaces, scope=args.scope, node=args.node, cwd=Path.cwd())
        app = ApplicationObservation.load({name: workspace},
                                          aliases=tuple(a for a in aliases if a[0] == name))
        all_loaded = app.all_loaded()
        matches = [n for n in app.contexts(all_loaded)["nodes"] if n["locator"] == path]
        if len(matches) != 1:
            raise GraphError("Exact declared current Context not observed")
        current = matches[0]
        if args.expect_revision is not None and current["revision"] != args.expect_revision:
            raise GraphError("Current Context revision changed; observe again explicitly")
        selected = app.current_context(current["address"])
        if args.read:
            # Explicit exact address within the selected authorized repository,
            # including another Context reached by an observed Topic link.
            sys.stdout.buffer.write(app.document_bytes(all_loaded, args.read))
            return 0
        if args.format == "official":
            sys.stdout.buffer.write(app.document_bytes(selected, current["address"]))
            return 0
        result = (app.effective_topic(selected, current["address"], args.topic)
                  if args.topic else app.effective_context(selected, current["address"]))
        if args.format == "json":
            _write_text(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n")
        else:
            _write_text(render_topic(result) if args.topic else render_brief(result))
        return 0
    except (OSError, ValueError, ContextCanonError) as exc:
        print(f"contextcanon context: error: {exc}", file=sys.stderr, flush=True)
        return 2
