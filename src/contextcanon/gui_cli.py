"""Optional local GUI entry; headless CLI has no GUI dependency."""
from pathlib import Path
import sys


def add_gui_parser(sub):
    parser = sub.add_parser("gui", help="serve the local Light GUI for explicit authorized workspaces")
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--port", type=int, default=8765, choices=range(1024, 65536),
                        metavar="1024..65535")
    parser.add_argument("--edit-scope", action="append", default=[],
                        help="explicitly enable local authoring in one authorized typed workspace; repeatable")
    processing = parser.add_mutually_exclusive_group()
    processing.add_argument("--processing-manifest", type=Path, help="explicit independent Change Management processing scope")
    processing.add_argument("--processing-config", type=Path, help="same explicit processing configuration as headless CLI")
    parser.add_argument("--processing-routes", type=Path, help="explicit candidate routes for processing scope")
    parser.add_argument("--work-edit-scope", action="append", default=[], help="explicitly authorize project-owned work record writes; repeatable")
    parser.add_argument("--durable-edit-scope", action="append", default=[], help="explicitly persist Context edits in project checkpoint; subset of --edit-scope")
    parser.add_argument("--durable-work-scope", action="append", default=[], help="explicitly persist project-owned Work evidence; subset of --work-edit-scope")
    parser.add_argument("--assets", type=Path, help="explicit trusted built frontend directory for development")


def handle_gui_args(args):
    from .parser import ContextCanonError
    try:
        from .gui_server import launch
    except ImportError as exc:
        print(f"GUI dependencies missing; install contextcanon[gui]: {exc}", file=sys.stderr)
        return 2
    try:
        manifest, routes = args.processing_manifest, args.processing_routes
        if args.processing_config is not None:
            from .processing_config import processing_paths
            manifest, routes = processing_paths(manifest=manifest, routes=routes, config=args.processing_config)
        launch(args.manifest, port=args.port, assets=args.assets, edit_scopes=args.edit_scope,
               processing_manifest=manifest,processing_routes=routes,work_edit_scopes=args.work_edit_scope,
               durable_edit_scopes=args.durable_edit_scope,durable_work_scopes=args.durable_work_scope)
        return 0
    except KeyboardInterrupt:
        print("ContextCanon GUI stopped.", file=sys.stderr)
        return 0
    except (ContextCanonError, OSError, ValueError) as exc:
        print(f"contextcanon gui: error: {exc}", file=sys.stderr)
        return 2
