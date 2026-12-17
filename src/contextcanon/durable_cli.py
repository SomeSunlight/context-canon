"""Explicit durable checkpoint/restore CLI for disposable MVR qualification."""
import json
from pathlib import Path
import sys

from .durable_workspace import checkpoint, restore_checkpoint
from .graph_cli import load_workspaces
from .parser import ContextCanonError
from .snapshot_engine import ObjectRef
from .typed_nodes import TypedNodeError


def add_durable_parser(sub):
    parser = sub.add_parser("durable", help="explicit Git-portable typed-workspace checkpoint (isolated MVR)")
    commands = parser.add_subparsers(dest="durable_command", required=True)
    save = commands.add_parser("checkpoint", help="retain authorized project-owned evidence; never stage or commit")
    save.add_argument("--manifest", required=True, type=Path)
    save.add_argument("--scope", required=True)
    save.add_argument("--project-owned", required=True, action="store_true",
                      help="confirm evidence in this scope is authorized to enter project Git history")
    save.add_argument("--expected-sha256")
    save.add_argument("--expected-size", type=int)
    recover = commands.add_parser("recover-write", help="recover an interrupted authorized write from its originating runtime")
    recover.add_argument("--manifest", required=True, type=Path)
    recover.add_argument("--scope", required=True)
    recover.add_argument("--project-owned", required=True, action="store_true")
    recover.add_argument("--cancel", action="store_true", help="cancel only an exact pending reviewed domain transition; never undo a completed write")
    load = commands.add_parser("restore", help="reconstruct external runtime from an exact checkout")
    load.add_argument("--repo", required=True, type=Path)
    load.add_argument("--destination", required=True, type=Path)


def handle_durable_args(args):
    try:
        print("Validating exact project-owned durable evidence...", file=sys.stderr, flush=True)
        if args.durable_command == "checkpoint":
            workspaces, _, _ = load_workspaces(args.manifest)
            if args.scope not in workspaces:
                raise TypedNodeError("Scope is not an authorized local workspace")
            if (args.expected_sha256 is None) != (args.expected_size is None):
                raise TypedNodeError("Supply both exact prior index revision fields")
            expected = None if args.expected_sha256 is None else ObjectRef(args.expected_sha256, args.expected_size)
            result = checkpoint(workspaces[args.scope], expected=expected)
        elif args.durable_command == "recover-write":
            from .durable_transaction import recover_write
            workspaces, _, _ = load_workspaces(args.manifest)
            if args.scope not in workspaces:
                raise TypedNodeError("Scope is not an authorized local workspace")
            result = recover_write(workspaces[args.scope], cancel=args.cancel)
        else:
            result = restore_checkpoint(args.repo, args.destination)
        print(json.dumps(result, indent=2, ensure_ascii=False, sort_keys=True))
        return 0
    except (OSError, ValueError, ContextCanonError) as exc:
        print(f"contextcanon durable: error: {exc}", file=sys.stderr, flush=True)
        return 2
