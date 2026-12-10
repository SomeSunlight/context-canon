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
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--scope", required=True)
    p.add_argument("--format", choices=("json", "markdown"), default="json")
    commands = p.add_subparsers(dest="work_command", required=True)
    for name in ("state", "plan", "history"):
        commands.add_parser(name)
    cmd = commands.add_parser("apply")
    cmd.add_argument("--project-owned", action="store_true", required=True)
    cmd.add_argument("--expected-sha256")
    cmd.add_argument("--expected-size", type=int)
    cmd.add_argument("--command", type=Path, required=True)
    cmd.add_argument("--actor", required=True)
    cmd.add_argument("--rationale", required=True)
    cmd.add_argument("--evidence", type=Path)


def handle_work_args(args):
    try:
        print("Observing explicitly authorized work records...", file=sys.stderr, flush=True)
        workspaces, _, _ = load_workspaces(args.manifest)
        if args.scope not in workspaces:
            raise TypedNodeError("Scope is not an authorized local workspace")
        w = workspaces[args.scope]
        if args.work_command == "apply":
            if (args.expected_sha256 is None) != (args.expected_size is None):
                raise TypedNodeError("Supply both prior work revision fields")
            expected = None if args.expected_sha256 is None else ObjectRef(args.expected_sha256, args.expected_size)
            command = json.loads(args.command.read_text(encoding="utf-8"), object_pairs_hook=_mapping)
            if args.evidence is not None and args.evidence.stat().st_size > work_records.artifact_tracker.MAX_FILE:
                raise TypedNodeError("External observation evidence too large")
            result = work_records.apply(w, command, expected=expected, actor=args.actor, rationale=args.rationale,
                                        evidence=args.evidence.read_bytes() if args.evidence is not None else None)
        else:
            result = work_records.observe(w)
        output = (json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
                  if args.format == "json" else work_records.render(result, args.work_command))
        if hasattr(sys.stdout, "buffer"):
            sys.stdout.buffer.write(output.encode("utf-8"))
            sys.stdout.buffer.flush()
        else:
            sys.stdout.write(output)
        return 0
    except (OSError, ValueError, ContextCanonError, TypeError, KeyError, AttributeError) as exc:
        print(f"contextcanon work: error: {exc}", file=sys.stderr, flush=True)
        return 2
