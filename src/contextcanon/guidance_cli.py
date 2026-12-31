"""Read-only descriptive guidance, with optional explicit object observation."""
import json
from pathlib import Path
import sys
from . import process_guidance as guidance
from .graph_cli import load_workspaces
from .parser import ContextCanonError
from .dependency_core import GraphError
from .work_status import load_routes


def add_guidance_parser(sub):
    p=sub.add_parser("guidance",help="describe states and next actions without executing them")
    p.add_argument("process",choices=sorted(guidance.CATALOG))
    p.add_argument("--state")
    p.add_argument("--manifest",type=Path)
    p.add_argument("--scope")
    p.add_argument("--id")
    p.add_argument("--routes",type=Path)
    p.add_argument("--format",choices=("markdown","json"),default="markdown")


def handle_guidance_args(args):
    try:
        if args.manifest is not None:
            if not args.scope or not args.id or args.state is not None:
                raise GraphError("Object guidance requires explicit scope and ID, not a supplied state")
            workspaces,unavailable,_=load_workspaces(args.manifest)
            value=guidance.for_object(workspaces,args.scope,args.process,args.id,
                                     unavailable=unavailable,routes=load_routes(args.routes))
        else:
            if args.scope or args.id or args.routes:
                raise GraphError("Object guidance requires explicit manifest")
            value=guidance.describe(args.process,args.state)
        output=json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2)+"\n" if args.format=="json" else guidance.render(value)
        if hasattr(sys.stdout,"buffer"):
            sys.stdout.buffer.write(output.encode("utf-8"))
            sys.stdout.buffer.flush()
        else:
            sys.stdout.write(output)
        return 0
    except (OSError,ValueError,ContextCanonError) as exc:
        print(f"contextcanon guidance: error: {exc}",file=sys.stderr,flush=True)
        return 2
