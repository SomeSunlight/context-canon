"""Headless project-owned Artifact Tracker operations."""
import json
from pathlib import Path
import sys

from . import artifact_tracker as tracker
from .graph_cli import load_workspaces, _mapping
from .parser import ContextCanonError
from .snapshot_engine import ObjectRef
from .typed_nodes import TypedNodeError


def add_artifact_parser(sub):
    p = sub.add_parser("artifact", help="inspect or explicitly review project-owned artifact dependencies")
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--scope", required=True)
    p.add_argument("--format", choices=("json","markdown"), default="json")
    commands = p.add_subparsers(dest="artifact_command", required=True)
    commands.add_parser("status")
    for name in ("register","refresh","assess"):
        cmd = commands.add_parser(name)
        cmd.add_argument("--project-owned", action="store_true", required=True,
                         help="authorize local project-owned record and retained evidence writes")
        cmd.add_argument("--write-through",action="store_true")
        cmd.add_argument("--expected-sha256")
        cmd.add_argument("--expected-size", type=int)
        if name == "register":
            cmd.add_argument("--spec", type=Path, required=True)
        if name == "assess":
            cmd.add_argument("id")
            for key in ("finding","disposition","actor","rationale","evidence-path","evidence-sha256"):
                cmd.add_argument("--"+key,required=True)
            cmd.add_argument("--evidence-size",type=int,required=True)


def handle_artifact_args(args):
    try:
        print("Observing explicitly authorized artifact scope...",file=sys.stderr,flush=True)
        workspaces,_,_ = load_workspaces(args.manifest)
        if args.scope not in workspaces:
            raise TypedNodeError("Scope is not an authorized local workspace")
        w = workspaces[args.scope]
        if args.artifact_command == "status":
            result = tracker.observe(w)
        else:
            if (args.expected_sha256 is None) != (args.expected_size is None):
                raise TypedNodeError("Supply both prior ledger revision fields")
            expected = None if args.expected_sha256 is None else ObjectRef(args.expected_sha256,args.expected_size)
            if args.artifact_command == "register":
                result = tracker.register(w,json.loads(args.spec.read_text(encoding="utf-8"),object_pairs_hook=_mapping),
                                          expected=expected,write_through=args.write_through)
            elif args.artifact_command == "refresh":
                result = tracker.refresh(w,expected=expected,write_through=args.write_through)
            else:
                result = tracker.assess(w,args.id,expected=expected,finding=args.finding,
                    disposition=args.disposition,actor=args.actor,rationale=args.rationale,
                    evidence_path=args.evidence_path,evidence_revision=ObjectRef(args.evidence_sha256,args.evidence_size),write_through=args.write_through)
        output = json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+"\n" if args.format=="json" else tracker.render(result)
        if hasattr(sys.stdout,"buffer"):
            sys.stdout.buffer.write(output.encode("utf-8"))
            sys.stdout.buffer.flush()
        else:
            sys.stdout.write(output)
        return 0
    except (OSError,ValueError,ContextCanonError) as exc:
        print(f"contextcanon artifact: error: {exc}",file=sys.stderr,flush=True)
        return 2
