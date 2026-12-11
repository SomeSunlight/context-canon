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
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--manifest", type=Path)
    source.add_argument("--processing-config", type=Path, help="explicit reusable processing scope and routes")
    p.add_argument("--routes", type=Path)
    p.add_argument("--format", choices=("json", "markdown"), default="markdown")
    p.add_argument("--owner", help="exact local owner scope")
    operations = p.add_mutually_exclusive_group()
    operations.add_argument("--record", action="store_true", help="record import observations for one owner")
    operations.add_argument("--decide", help="exact current finding ID (not pin acceptance)")
    operations.add_argument("--cycle", action="store_true", help="record both owner-local ledgers")
    operations.add_argument("--check", action="store_true", help="read-only work freshness and optional output gate")
    operations.add_argument("--cycle-owner", action="append", metavar="SCOPE",
                            help="explicit owner to refresh in one deterministic multi-owner cycle; repeatable")
    operations.add_argument("--check-all", action="store_true", help="read-only check of all declared processing owners")
    operations.add_argument("--local-invalidation", action="store_true",
                            help="read-only local mutation invalidation hints for one explicit owner; no route freshness claim")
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
        from .processing_config import processing_paths
        manifest, route_file = processing_paths(manifest=args.manifest, routes=args.routes,
                                                config=args.processing_config)
        workspaces, unavailable, _ = load_workspaces(manifest)
        routes = work_status.load_routes(route_file)
        options = {"unavailable": unavailable, "routes": routes}
        if args.local_invalidation:
            if (args.owner not in workspaces or args.project_owned or args.write_through or args.publish or args.work
                    or args.observation or args.disposition or args.actor or args.rationale or args.group
                    or any(getattr(args, prefix + "_" + field) is not None
                           for prefix in ("expected", "expected_artifact", "expected_output")
                           for field in ("sha256", "size"))):
                raise GraphError("Local invalidation requires one explicit owner and no write or decision options")
            from .local_invalidation import observe, render
            result = observe(workspaces[args.owner])
            output = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n" if args.format == "json" else render(result) + "\n"
            if hasattr(sys.stdout, "buffer"):
                sys.stdout.buffer.write(output.encode("utf-8"))
                sys.stdout.buffer.flush()
            else:
                sys.stdout.write(output)
            return 0
        if args.cycle_owner or args.check_all:
            if (args.owner or args.publish or args.work or args.observation or args.disposition
                    or args.actor or args.rationale or args.group or any(
                        getattr(args, prefix + "_" + field) is not None
                        for prefix in ("expected", "expected_artifact", "expected_output")
                        for field in ("sha256", "size"))):
                raise GraphError("Multi-owner refresh/check uses explicit owner selection and internally observed ledger revisions")
            if args.check_all:
                if args.project_owned or args.write_through:
                    raise GraphError("Multi-owner check is read-only; no write grant")
                result = work_status.check_many(workspaces, **options)
            else:
                if not args.project_owned:
                    raise GraphError("Multi-owner refresh requires explicit project-owned write authorization")
                result = work_status.record_many(workspaces, args.cycle_owner,
                                                 write_through=args.write_through, **options)
            output = (json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
                      if args.format == "json" else work_status.render_many(result))
            if hasattr(sys.stdout, "buffer"):
                sys.stdout.buffer.write(output.encode("utf-8"))
                sys.stdout.buffer.flush()
            else:
                sys.stdout.write(output)
            return 1 if args.check_all and not result["ok"] else 0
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
