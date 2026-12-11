"""Explicit headless reconciliation; no GUI process required."""
import json
from pathlib import Path
import sys

from .dependency_core import GraphError
from .graph_cli import load_workspaces
from .parser import ContextCanonError
from .reconciliation import reconcile, render_reconciliation
from . import import_findings, work_status
from .snapshot_engine import ObjectRef


def add_reconciliation_parser(sub):
    p = sub.add_parser("reconcile", help="observe explicitly declared processing scope")
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--routes", type=Path)
    p.add_argument("--format", choices=("json", "markdown"), default="markdown")
    p.add_argument("--owner", help="exact local owner scope")
    operations = p.add_mutually_exclusive_group()
    operations.add_argument("--record", action="store_true", help="record import observations for one owner")
    operations.add_argument("--decide", help="exact current finding ID (not pin acceptance)")
    operations.add_argument("--cycle", action="store_true", help="record both owner-local ledgers")
    operations.add_argument("--check", action="store_true", help="read-only work freshness and optional output gate")
    p.add_argument("--work", action="store_true", help="combined current import and artifact status")
    p.add_argument("--publish", action="store_true", help="optional fixed .context/work-status.md")
    p.add_argument("--project-owned", action="store_true", help="explicit project-owned write authorization")
    p.add_argument("--write-through", action="store_true", help="persist each authorized ledger mutation before success")
    for prefix in ("expected", "expected-artifact", "expected-output"):
        p.add_argument("--" + prefix + "-sha256")
        p.add_argument("--" + prefix + "-size", type=int)
    p.add_argument("--observation")
    p.add_argument("--disposition", choices=sorted(import_findings.DISPOSITIONS))
    p.add_argument("--actor")
    p.add_argument("--rationale")
    p.add_argument("--group")


def _expected(args, prefix):
    digest, size = getattr(args, prefix + "_sha256"), getattr(args, prefix + "_size")
    if (digest is None) != (size is None):
        raise GraphError("Supply both revision fields for " + prefix)
    return None if digest is None else ObjectRef(digest, size)


def handle_reconciliation_args(args):
    try:
        print("Observing declared reconciliation scope...", file=sys.stderr, flush=True)
        workspaces, unavailable, _ = load_workspaces(args.manifest)
        routes = work_status.load_routes(args.routes)
        options = {"unavailable": unavailable, "routes": routes}
        combined = args.work or args.cycle or args.publish or args.check
        if args.write_through and not (args.project_owned and (args.record or args.decide or args.cycle)):
            raise GraphError("Write-through requires explicit project-owned ledger mutation")
        if args.check and (args.publish or args.project_owned):
            raise GraphError("Work check is read-only; no publication or write grant")
        if (args.record or args.decide or args.cycle or args.publish) and (not args.owner or not args.project_owned):
            raise GraphError("Explicit project-owned write authorization and local owner required")
        if combined and (not args.owner or args.record or args.decide):
            raise GraphError("Combined work status requires one owner; use separate import record/decision operation")
        expected = _expected(args, "expected")
        artifact_expected = _expected(args, "expected_artifact")
        output_expected = _expected(args, "expected_output")
        if args.owner is None:
            result, renderer = reconcile(workspaces, **options), render_reconciliation
        else:
            if args.owner not in workspaces:
                raise GraphError("Owner is not an authorized local workspace")
            w = workspaces[args.owner]
            if combined:
                if args.cycle:
                    result = work_status.record(workspaces, args.owner, expected_imports=expected,
                                                expected_artifacts=artifact_expected, write_through=args.write_through, **options)
                else:
                    result = work_status.observe(workspaces, args.owner, **options)
                if args.publish:
                    published = work_status.materialize(w, result, expected=output_expected)
                    print("Materialized " + published["path"] + " at " + published["sha256"],
                          file=sys.stderr, flush=True)
                if args.check:
                    result, renderer = work_status.check(w, result), work_status.render_check
                else:
                    renderer = work_status.render
            else:
                if args.record:
                    result = import_findings.refresh(workspaces, args.owner, expected=expected, write_through=args.write_through, **options)
                elif args.decide:
                    result = import_findings.decide(workspaces, args.owner, args.decide, expected=expected,
                        observation=args.observation, disposition=args.disposition, actor=args.actor,
                        rationale=args.rationale, group=args.group, write_through=args.write_through, **options)
                else:
                    result = import_findings.status(w, reconcile(workspaces, **options), args.owner)
                renderer = import_findings.render
        output = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n" if args.format == "json" else renderer(result)
        if hasattr(sys.stdout, "buffer"):
            sys.stdout.buffer.write(output.encode("utf-8"))
            sys.stdout.buffer.flush()
        else:
            sys.stdout.write(output)
        return 1 if args.check and not result["ok"] else 0
    except (OSError, ValueError, ContextCanonError) as exc:
        print(f"contextcanon reconcile: error: {exc}", file=sys.stderr, flush=True)
        return 2
