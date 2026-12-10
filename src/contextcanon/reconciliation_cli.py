"""Explicit headless reconciliation observation; no GUI process required."""
import json
from pathlib import Path
import sys

from .dependency_core import GraphError
from .graph_cli import load_workspaces, _mapping
from .parser import ContextCanonError
from .reconciliation import MonitorRoute, reconcile, render_reconciliation
from . import import_findings
from .snapshot_engine import ObjectRef


def add_reconciliation_parser(sub):
    parser = sub.add_parser("reconcile", help="observe explicit processing scope for potential direct import changes")
    parser.add_argument("--manifest", type=Path, required=True, help="processing scope, independent of personal view")
    parser.add_argument("--routes", type=Path, help="JSON array of explicit cross-workspace monitor routes")
    parser.add_argument("--format", choices=("json", "markdown"), default="markdown")
    parser.add_argument("--owner", help="exact local owner scope for durable finding history")
    parser.add_argument("--record", action="store_true", help="record current observations for only the selected owner")
    parser.add_argument("--project-owned", action="store_true", help="explicitly authorize project-owned record writes")
    parser.add_argument("--expected-sha256")
    parser.add_argument("--expected-size", type=int)
    parser.add_argument("--decide", help="exact current finding ID to assess without accepting a pin")
    parser.add_argument("--observation", help="exact current row observation hash")
    parser.add_argument("--disposition", choices=sorted(import_findings.DISPOSITIONS))
    parser.add_argument("--actor")
    parser.add_argument("--rationale")
    parser.add_argument("--group", help="optional local grouping or work reference (no external write)")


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
        if (args.record or args.decide) and (not args.owner or not args.project_owned or (args.record and args.decide)):
            raise GraphError("Choose one explicit record/decision operation and project-owned local owner")
        if (args.expected_sha256 is None)!=(args.expected_size is None):
            raise GraphError("Supply both prior ledger revision fields")
        expected=None if args.expected_sha256 is None else ObjectRef(args.expected_sha256,args.expected_size)
        if args.owner is not None:
            if args.owner not in workspaces:
                raise GraphError("Owner is not an authorized local workspace")
            if args.record:
                result=import_findings.refresh(workspaces,args.owner,expected=expected,unavailable=unavailable,routes=routes)
            elif args.decide:
                result=import_findings.decide(workspaces,args.owner,args.decide,expected=expected,
                    observation=args.observation,disposition=args.disposition,actor=args.actor,rationale=args.rationale,
                    group=args.group,unavailable=unavailable,routes=routes)
            else:
                result=import_findings.status(workspaces[args.owner],reconcile(workspaces,unavailable=unavailable,routes=routes),args.owner)
            renderer=import_findings.render
        else:
            result=reconcile(workspaces,unavailable=unavailable,routes=routes)
            renderer=render_reconciliation
        output=json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+"\n" if args.format=="json" else renderer(result)
        if hasattr(sys.stdout, "buffer"):
            sys.stdout.buffer.write(output.encode("utf-8"))
            sys.stdout.buffer.flush()
        else:
            sys.stdout.write(output)
        return 0
    except (OSError, ValueError, ContextCanonError) as exc:
        print(f"contextcanon reconcile: error: {exc}", file=sys.stderr, flush=True)
        return 2
