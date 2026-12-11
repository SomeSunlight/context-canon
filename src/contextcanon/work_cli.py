"""Headless work authority and derived projections; no GUI dependency."""
import json
from pathlib import Path
import sys

from . import work_records
from .graph_cli import load_workspaces, _mapping
from .parser import ContextCanonError
from .snapshot_engine import ObjectRef
from .typed_nodes import TypedNodeError


def add_work_parser(sub):
    p = sub.add_parser("work", help="explicit owner-local Issue and Decision records")
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--manifest", type=Path)
    source.add_argument("--processing-config", type=Path, help="explicit processing configuration for work and handoffs")
    p.add_argument("--scope", help="exact local owner; optional only for index")
    p.add_argument("--format", choices=("json", "markdown"), default="json")
    commands = p.add_subparsers(dest="work_command", required=True)
    idx = commands.add_parser("index",help="search Issue and Decision records across explicit loaded scope")
    idx.add_argument("--loaded",action="append",required=True)
    idx.add_argument("--node")
    idx.add_argument("--text",default="")
    idx.add_argument("--kind",choices=("all","issue","decision"),default="all")
    idx.add_argument("--decision-state",choices=("all","pending","answered","applied"),default="all")
    idx.add_argument("--offset",type=int,default=0)
    idx.add_argument("--limit",type=int,default=100)
    for name in ("state", "plan", "history"):
        commands.add_parser(name)
    brief = commands.add_parser("brief", help="fresh portable task/continuation observation")
    brief.add_argument("id")
    brief.add_argument("--input", action="append", default=[], help="explicit repo-relative file; repeatable, no directory scan")
    brief.add_argument("--routes", type=Path)
    cmd = commands.add_parser("apply")
    cmd.add_argument("--project-owned", action="store_true", required=True)
    cmd.add_argument("--write-through", action="store_true", help="persist this native event in the project checkpoint before success")
    cmd.add_argument("--expected-sha256")
    cmd.add_argument("--expected-size", type=int)
    cmd.add_argument("--command", dest="command_file", type=Path, required=True)
    cmd.add_argument("--actor", required=True)
    cmd.add_argument("--rationale", required=True)
    cmd.add_argument("--evidence", type=Path)
    closure=commands.add_parser("close-reviewed",help="explicit native Issue closure with exact evidence")
    closure.add_argument("id")
    closure.add_argument("--project-owned",action="store_true",required=True)
    closure.add_argument("--write-through",action="store_true")
    closure.add_argument("--expected-sha256",required=True)
    closure.add_argument("--expected-size",type=int,required=True)
    closure.add_argument("--actor",required=True)
    closure.add_argument("--rationale",required=True)
    closure.add_argument("--proof",type=Path,required=True,help="JSON criteria, evidence and optional task review identity")
    closure.add_argument("--routes",type=Path)
    commands.add_parser("tasks", help="recorded optional task attempts and review history")
    for name in ("task-prepare","task-submit","task-review"):
        task = commands.add_parser(name)
        task.add_argument("id")
        task.add_argument("--project-owned",action="store_true",required=True)
        task.add_argument("--write-through",action="store_true")
        task.add_argument("--expected-sha256")
        task.add_argument("--expected-size",type=int)
        task.add_argument("--actor",required=True)
        task.add_argument("--rationale",required=True)
        task.add_argument("--routes",type=Path)
        if name=="task-prepare":
            task.add_argument("--issue",required=True)
            task.add_argument("--input",action="append",default=[])
        elif name=="task-submit":
            task.add_argument("--result",type=Path,required=True)
        else:
            task.add_argument("--disposition",choices=("accepted","rejected"),required=True)
            task.add_argument("--criterion",choices=("met","not-met"),action="append",required=True)
    external = commands.add_parser("external-read", help="explicit provider observation, no implicit writes")
    external.add_argument("id")
    source = external.add_mutually_exclusive_group(required=True)
    source.add_argument("--fetch", action="store_true", help="explicit read-only gh API call to configured host")
    source.add_argument("--response", type=Path, help="import an exact provider JSON response obtained by a human or harness")
    external.add_argument("--record", action="store_true")
    external.add_argument("--write-through", action="store_true", help="retain explicitly recorded evidence in the project checkpoint")
    external.add_argument("--project-owned", action="store_true")
    external.add_argument("--expected-sha256")
    external.add_argument("--expected-size", type=int)
    external.add_argument("--actor")
    external.add_argument("--rationale")


def handle_work_args(args):
    try:
        print("Observing explicitly authorized work records...", file=sys.stderr, flush=True)
        from .processing_config import processing_paths
        from .work_status import load_routes
        manifest, route_file = processing_paths(manifest=args.manifest, routes=getattr(args, "routes", None),
                                                config=args.processing_config)
        workspaces, unavailable, _ = load_workspaces(manifest)
        routes = load_routes(route_file)
        if args.work_command=="index":
            from .work_index import index
            result=index(workspaces,loaded=args.loaded,unavailable=unavailable,owner_scope=args.scope,
                owner_node=args.node,term=args.text,kind=args.kind,decision_state=args.decision_state,
                offset=args.offset,limit=args.limit)
            if args.format=="json":
                sys.stdout.write(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
            else:
                sys.stdout.write("# Scoped work index\n\n")
                for row in result["rows"]:
                    sys.stdout.write(f"- {row['scope']} · {row['owner']} · {row['id']} · {row['status']} · {row['title']}\n")
            return 0
        if args.scope not in workspaces:
            raise TypedNodeError("Scope is not an authorized local workspace")
        w = workspaces[args.scope]
        if args.work_command == "apply":
            if (args.expected_sha256 is None) != (args.expected_size is None):
                raise TypedNodeError("Supply both prior work revision fields")
            expected = None if args.expected_sha256 is None else ObjectRef(args.expected_sha256, args.expected_size)
            command = json.loads(args.command_file.read_text(encoding="utf-8"), object_pairs_hook=_mapping)
            if args.evidence is not None and args.evidence.stat().st_size > work_records.artifact_tracker.MAX_FILE:
                raise TypedNodeError("External observation evidence too large")
            result = work_records.apply(w, command, expected=expected, actor=args.actor, rationale=args.rationale,
                                        evidence=args.evidence.read_bytes() if args.evidence is not None else None,
                                        write_through=args.write_through)
        elif args.work_command=="close-reviewed":
            from . import work_closure,work_status
            proof=json.loads(args.proof.read_text(encoding="utf-8"),object_pairs_hook=_mapping)
            work_records.fields(proof,"criteria evidence task")
            result=work_closure.close(workspaces,args.scope,args.id,expected=ObjectRef(args.expected_sha256,args.expected_size),
                actor=args.actor,rationale=args.rationale,unavailable=unavailable,routes=routes,write_through=args.write_through,**proof)
        elif args.work_command == "tasks" or args.work_command.startswith("task-"):
            from . import task_records, work_status
            if args.work_command=="tasks":
                result=task_records.observe(w)
            else:
                if (args.expected_sha256 is None)!=(args.expected_size is None):
                    raise TypedNodeError("Supply both prior task revision fields")
                expected=None if args.expected_sha256 is None else ObjectRef(args.expected_sha256,args.expected_size)
                options={"expected":expected,"actor":args.actor,"rationale":args.rationale,
                         "unavailable":unavailable,"routes":routes,"write_through":args.write_through}
                if args.work_command=="task-prepare":
                    result=task_records.prepare(workspaces,args.scope,args.id,args.issue,inputs=args.input,**options)
                elif args.work_command=="task-submit":
                    result=task_records.submit(workspaces,args.scope,args.id,json.loads(args.result.read_text(encoding="utf-8"),object_pairs_hook=_mapping),**options)
                else:
                    result=task_records.review(workspaces,args.scope,args.id,disposition=args.disposition,criteria=args.criterion,**options)
            if args.format=="markdown":
                sys.stdout.write("# Recorded task attempts (freshness not rechecked)\n\n")
                for row in result["tasks"]:
                    sys.stdout.write(f"- {row['id']} · {row['issue']} · {row['recorded_state']}\n")
                return 0
        elif args.work_command == "brief":
            from . import task_brief, work_status
            result = task_brief.brief(workspaces, args.scope, args.id, inputs=args.input,
                                      unavailable=unavailable, routes=routes)
        elif args.work_command == "external-read":
            from .issue_provider import fetch, normalize, MAX_RESPONSE
            current = work_records.observe(w)
            row = next((i for i in current["issues"] if i["spec"]["id"] == args.id), None)
            if row is None or row["authority"] is None:
                raise TypedNodeError("Exact external Issue link required")
            if args.write_through and not args.record:
                raise TypedNodeError("Write-through requires explicit recording authorization")
            if args.record and (not args.project_owned or not args.actor or not args.rationale):
                raise TypedNodeError("Explicit project-owned recording grant, actor and rationale required")
            if args.fetch:
                obs, evidence = fetch(row["authority"])
                freshness = "observed-by-explicit-fetch"
            else:
                if args.response.stat().st_size > MAX_RESPONSE:
                    raise TypedNodeError("Provider response too large")
                evidence = args.response.read_bytes()
                obs = normalize(row["authority"], evidence)
                freshness = "imported-response-freshness-unknown"
            if args.record:
                if (args.expected_sha256 is None) != (args.expected_size is None):
                    raise TypedNodeError("Supply both prior work revision fields")
                expected = None if args.expected_sha256 is None else ObjectRef(args.expected_sha256, args.expected_size)
                current = work_records.apply(w, {"op":"observe-external","id":args.id,"observation":obs},
                    expected=expected,actor=args.actor,rationale=args.rationale,evidence=evidence,write_through=args.write_through)
            result = {"id":args.id,"observation":obs,"freshness":freshness,"recorded":args.record,
                      "ledger_revision":current["ledger_revision"]}
            if args.format == "markdown":
                sys.stdout.write(f"External Issue {args.id}: {obs['state']} ({freshness})\n")
                return 0
        else:
            result = work_records.observe(w)
        output = (json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
                  if args.format == "json" else task_brief.render(result) if args.work_command == "brief" else work_records.render(result, args.work_command))
        if hasattr(sys.stdout, "buffer"):
            sys.stdout.buffer.write(output.encode("utf-8"))
            sys.stdout.buffer.flush()
        else:
            sys.stdout.write(output)
        return 0
    except (OSError, ValueError, ContextCanonError, TypeError, KeyError, AttributeError) as exc:
        print(f"contextcanon work: error: {exc}", file=sys.stderr, flush=True)
        return 2
