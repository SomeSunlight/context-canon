"""Headless on-demand Context consumption over the shared observed API.

No generated entry or running GUI is required. The caller authorizes either
an active workspace manifest or a checkout with a verified durable checkpoint.
The checkpoint route never opens or replaces a persistent runtime.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

from .application_api import ApplicationObservation
from .consumption_view import render_topic
from .dependency_core import GraphError
from .graph_cli import load_workspaces
from .parser import ContextCanonError


def add_consumption_parser(sub):
    parser = sub.add_parser("context", help="read the effective Context on demand (no generated files)")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--manifest", type=Path, help="explicit authorized active typed workspaces")
    source.add_argument("--repo", type=Path,
                        help="exact authorized checkout with a durable checkpoint (offline, read-only)")
    parser.add_argument("--scope", help="one authorized manifest scope, or checkpoint occurrence namespace (default: project)")
    parser.add_argument("--node", help="exact repository-relative Node path; defaults to nearest declared Node of cwd")
    parser.add_argument("--format", choices=("markdown", "json", "official"), default="markdown",
                        help="compact Markdown brief, structured effective data, or exact legacy Official Context bytes")
    parser.add_argument("--expect-revision", help="refuse if selected current Context revision differs")
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--topic", help="inspect one effective or informational Topic by exact ID, alias or occurrence")
    choice.add_argument("--explanation", help="inspect a separate non-normative Rule Explanation by exact ID, alias or occurrence")
    choice.add_argument("--read", help="read exact observed document bytes by occurrence address in this workspace")
    choice.add_argument("--export", type=Path, help="create a portable read-only snapshot in a new directory")
    choice.add_argument("--install-bootstrap", choices=("agents", "goose"),
                        help="explicitly install the configured on-demand harness adapter")
    choice.add_argument("--check-bootstrap", choices=("agents", "goose"),
                        help="read-only check of the configured on-demand harness adapter")
    parser.add_argument("--in-project-export", action="store_true",
                        help="explicitly authorize a new in-project compatibility export directory")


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
        if args.install_bootstrap or args.check_bootstrap:
            if args.repo is None or args.format != "markdown":
                raise GraphError("Harness bootstrap requires an exact durable --repo and no --format override")
        if args.in_project_export and args.export is None:
            raise GraphError("--in-project-export requires --export")
        if args.export is not None and args.format != "markdown":
            raise GraphError("--export is a complete portable snapshot, not a --format selection")
        if args.read and args.format != "markdown":
            raise GraphError("--read returns exact bytes; do not combine with --format")
        if (args.topic or args.explanation) and args.format == "official":
            raise GraphError("Targeted knowledge cannot be combined with exact legacy Official Context output")
        print("Observing authorized typed Context (read-only)...", file=sys.stderr, flush=True)
        if args.repo is not None:
            from .durable_workspace import temporary_checkpoint_workspace, checkpoint_projection
            name = "project" if args.scope is None else args.scope
            if not name.strip():
                raise GraphError("Nonempty checkpoint scope label required")
            print("Reading exact project checkpoint; changes in another runtime are not included.",
                  file=sys.stderr, flush=True)
            with temporary_checkpoint_workspace(args.repo) as (workspace, revision):
                _, _, path = select_node({name: workspace}, scope=name, node=args.node, cwd=Path.cwd())
                app = ApplicationObservation((checkpoint_projection(workspace, revision, name),))
                return _consume(args, app, path, workspace)
        workspaces, _, aliases = load_workspaces(args.manifest)
        name, workspace, path = select_node(workspaces, scope=args.scope, node=args.node, cwd=Path.cwd())
        app = ApplicationObservation.load({name: workspace},
                                          aliases=tuple(a for a in aliases if a[0] == name))
        return _consume(args, app, path, workspace)
    except (OSError, ValueError, ContextCanonError) as exc:
        print(f"contextcanon context: error: {exc}", file=sys.stderr, flush=True)
        return 2


def _consume(args, app, path, workspace):
    all_loaded = app.all_loaded()
    matches = [n for n in app.contexts(all_loaded)["nodes"] if n["locator"] == path]
    if len(matches) != 1:
        raise GraphError("Exact declared current Context not observed")
    current = matches[0]
    if args.expect_revision is not None and current["revision"] != args.expect_revision:
        raise GraphError("Current Context revision changed; observe again explicitly")
    selected = app.current_context(current["address"])
    if args.install_bootstrap or args.check_bootstrap:
        from .harness_bootstrap import apply_bootstrap
        result = apply_bootstrap(workspace, app.effective_context(selected, current["address"]),
                                 args.install_bootstrap or args.check_bootstrap,
                                 check=args.check_bootstrap is not None)
        _write_text(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n")
        return 2 if args.check_bootstrap and result["status"] != "current" else 0
    if args.export is not None:
        from .static_export import export_files, publish_export
        files, report = export_files(app, current["address"])
        publish_export(workspace, args.export, files, in_project=args.in_project_export)
        _write_text(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n")
        return 0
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
    if args.explanation:
        rules = result["effective"]["rules"]
        matches = [r["node"] for r in rules if args.explanation in
                   (r["node"]["address"], r["node"]["object"], *r["node"]["aliases"])]
        if len(matches) != 1:
            raise GraphError("Explanation requires one exact effective Rule; missing or ambiguous selector")
        result = app.rule_explanation(selected, matches[0]["address"])
    if args.format == "json":
        _write_text(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n")
    else:
        if args.explanation:
            e = result["explanation"]
            lines = ["# Non-normative Explanation", "", "Status: " + e["status"]]
            if e["detail"] is not None:
                lines.extend(["Rule revision: " + e["detail"]["rule_revision"], "", e["detail"]["text"]])
            _write_text("\n".join(lines) + "\n")
        elif args.topic:
            _write_text(render_topic(result))
        else:
            _write_text(app.context_preview_bytes(selected, current["address"]).decode("utf-8"))
    return 0
