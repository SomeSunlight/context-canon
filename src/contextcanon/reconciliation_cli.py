"""Explicit headless reconciliation observation; no GUI process required."""
import json
from pathlib import Path
import sys

from .dependency_core import GraphError
from .graph_cli import load_workspaces, _mapping
from .parser import ContextCanonError
from .reconciliation import MonitorRoute, reconcile, render_reconciliation


def add_reconciliation_parser(sub):
    parser = sub.add_parser("reconcile", help="observe explicit processing scope for potential direct import changes")
    parser.add_argument("--manifest", type=Path, required=True, help="processing scope, independent of personal view")
    parser.add_argument("--routes", type=Path, help="JSON array of explicit cross-workspace monitor routes")
    parser.add_argument("--format", choices=("json", "markdown"), default="markdown")


def handle_reconciliation_args(args):
    try:
        print("Observing declared reconciliation scope (read-only)...", file=sys.stderr, flush=True)
        workspaces, unavailable, _ = load_workspaces(args.manifest)
        routes = []
        if args.routes is not None:
            values = json.loads(args.routes.read_text(encoding="utf-8"), object_pairs_hook=_mapping)
            if not isinstance(values, list):
                raise GraphError("Monitor routes must be a JSON array")
            try:
                routes = [MonitorRoute(**v) for v in values]
            except TypeError as exc:
                raise GraphError("Invalid monitor route fields") from exc
        result = reconcile(workspaces, unavailable=unavailable, routes=routes)
        output = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n" if args.format=="json" else render_reconciliation(result)
        if hasattr(sys.stdout, "buffer"):
            sys.stdout.buffer.write(output.encode("utf-8"))
            sys.stdout.buffer.flush()
        else:
            sys.stdout.write(output)
        return 0
    except (OSError, ValueError, ContextCanonError) as exc:
        print(f"contextcanon reconcile: error: {exc}", file=sys.stderr, flush=True)
        return 2
