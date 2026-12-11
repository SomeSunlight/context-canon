"""Explicit project-owned source, interpretation and learning commands."""
import json
from pathlib import Path
import sys

from . import knowledge_records as knowledge
from .graph_cli import load_workspaces, _mapping
from .parser import ContextCanonError
from .snapshot_engine import ObjectRef
from .typed_nodes import TypedNodeError


def add_knowledge_parser(sub):
    p=sub.add_parser("knowledge",help="local immutable sources, excerpts, interpretations and lessons")
    p.add_argument("--manifest",type=Path,required=True)
    p.add_argument("--scope",required=True)
    p.add_argument("--format",choices=("json","markdown"),default="json")
    commands=p.add_subparsers(dest="knowledge_command",required=True)
    commands.add_parser("status")
    for name in ("apply","prepare-promotion","apply-promotion"):
        cmd=commands.add_parser(name)
        cmd.add_argument("--project-owned",action="store_true",required=True)
        if name!="apply-promotion":
            cmd.add_argument("--write-through",action="store_true",help="persist exact project-owned ledger before success")
        cmd.add_argument("--expected-sha256")
        cmd.add_argument("--expected-size",type=int)
        cmd.add_argument("--actor",required=True)
        cmd.add_argument("--rationale",required=True)
        if name=="apply":
            cmd.add_argument("--command",dest="command_file",type=Path,required=True)
        else:
            cmd.add_argument("id")
        if name=="prepare-promotion":
            cmd.add_argument("--rule-id",required=True)
            cmd.add_argument("--authority-sha256",required=True)
            cmd.add_argument("--authority-size",type=int,required=True)


def handle_knowledge_args(args):
    try:
        print("Observing explicitly authorized knowledge records...",file=sys.stderr,flush=True)
        workspaces,_,_=load_workspaces(args.manifest)
        if args.scope not in workspaces:
            raise TypedNodeError("Scope is not an authorized local workspace")
        w=workspaces[args.scope]
        if args.knowledge_command=="status":
            result=knowledge.observe(w)
        else:
            if (args.expected_sha256 is None)!=(args.expected_size is None):
                raise TypedNodeError("Supply both prior knowledge revision fields")
            expected=None if args.expected_sha256 is None else ObjectRef(args.expected_sha256,args.expected_size)
            options={"expected":expected,"actor":args.actor,"rationale":args.rationale}
            if args.knowledge_command!="apply-promotion":
                options["write_through"]=args.write_through
            if args.knowledge_command=="apply":
                result=knowledge.apply(w,json.loads(args.command_file.read_text(encoding="utf-8"),object_pairs_hook=_mapping),**options)
            elif args.knowledge_command=="prepare-promotion":
                result=knowledge.prepare_promotion(w,args.id,authority=ObjectRef(args.authority_sha256,args.authority_size),
                                                   rule_id=args.rule_id,**options)
            else:
                result=knowledge.apply_promotion(w,args.id,**options)
        output=json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+"\n" if args.format=="json" else knowledge.render(result)
        if hasattr(sys.stdout,"buffer"):
            sys.stdout.buffer.write(output.encode("utf-8"))
            sys.stdout.buffer.flush()
        else:
            sys.stdout.write(output)
        return 0
    except (OSError,ValueError,ContextCanonError,TypeError,KeyError,AttributeError) as exc:
        print(f"contextcanon knowledge: error: {exc}",file=sys.stderr,flush=True)
        return 2
