"""Optional local GUI entry; headless CLI has no GUI dependency."""
from pathlib import Path
import sys


def add_gui_parser(sub):
    parser = sub.add_parser("gui", help="serve the local Light GUI for explicit authorized workspaces")
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--port", type=int, default=8765, choices=range(1024, 65536),
                        metavar="1024..65535")
    parser.add_argument("--edit-scope", action="append", default=[],
                        help="explicitly enable local authoring in one authorized typed workspace; repeatable")
    parser.add_argument("--assets", type=Path, help="explicit trusted built frontend directory for development")


def handle_gui_args(args):
    from .parser import ContextCanonError
    try:
        from .gui_server import launch
    except ImportError as exc:
        print(f"GUI dependencies missing; install contextcanon[gui]: {exc}", file=sys.stderr)
        return 2
    try:
        launch(args.manifest, port=args.port, assets=args.assets, edit_scopes=args.edit_scope)
        return 0
    except (ContextCanonError, OSError, ValueError) as exc:
        print(f"contextcanon gui: error: {exc}", file=sys.stderr)
        return 2
