"""Read-only CLI adapter for the shared I2 graph query API."""
from __future__ import annotations

import json
from pathlib import Path
import sys

from .application_api import ApplicationObservation
from .dependency_core import Availability, Coverage, Direction, GraphError, ObjectId
from .parser import ContextCanonError
from .snapshot_engine import LocalObjectStore
from .typed_workspace import TypedWorkspace

MANIFEST_SCHEMA = "contextcanon/loaded-workspaces/v1"


def _mapping(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise GraphError(f"Duplicate workspace manifest field: {key}")
        result[key] = value
    return result


def load_workspaces(manifest: Path):
    """The user explicitly authorizes the roots in this manifest.

    Only explicitly authorized isolated workspaces are constructed here.
    Query/build require activation; lifecycle operations are separate explicit
    CLI commands. No inferred discovery, network or automatic migration.
    """
    manifest = manifest.resolve(strict=True)
    raw = json.loads(manifest.read_text(encoding="utf-8"), object_pairs_hook=_mapping)
    if (not isinstance(raw, dict) or not {"schema", "workspaces", "unavailable"} <= raw.keys()
            or not raw.keys() <= {"schema", "workspaces", "unavailable", "aliases"}
            or raw["schema"] != MANIFEST_SCHEMA
            or not isinstance(raw["workspaces"], list)
            or not isinstance(raw["unavailable"], list)
            or not isinstance(raw.get("aliases", []), list)):
        raise GraphError("Invalid explicit loaded-workspaces manifest")
    workspaces = {}
    unavailable = []
    seen = set()
    roots = set()

    def claim(scope):
        if not isinstance(scope, str) or not scope.strip() or scope in seen:
            raise GraphError("Invalid or duplicate loaded scope")
        seen.add(scope)

    def path(value):
        if not isinstance(value, str) or not value:
            raise GraphError("Explicit workspace directory path required")
        return manifest.parent / value

    for w in raw["workspaces"]:
        if not isinstance(w, dict) or set(w) != {"scope", "repo", "control", "store", "node_paths"}:
            raise GraphError("Invalid workspace declaration")
        claim(w["scope"])
        if not isinstance(w["node_paths"], list) or not all(isinstance(p, str) for p in w["node_paths"]):
            raise GraphError("Explicit Node paths required")
        repo = path(w["repo"])
        root = repo.resolve(strict=True)
        if root in roots:
            raise GraphError("Repository declared more than once")
        roots.add(root)
        workspaces[w["scope"]] = TypedWorkspace(repo, path(w["control"]),
                                               LocalObjectStore(path(w["store"])),
                                               node_paths=w["node_paths"])
    for u in raw["unavailable"]:
        if not isinstance(u, dict) or set(u) != {"scope", "availability", "reason"}:
            raise GraphError("Invalid unavailable scope declaration")
        claim(u["scope"])
        unavailable.append(Coverage(u["scope"], Availability(u["availability"]),
                                    reason=u["reason"]))
    aliases = []
    for entry in raw.get("aliases", []):
        if (not isinstance(entry, dict) or set(entry) != {"scope", "alias", "object"}
                or not isinstance(entry["scope"], str) or entry["scope"] not in seen
                or not isinstance(entry["alias"], str)):
            raise GraphError("Invalid explicit scope alias declaration")
        aliases.append((entry["scope"], entry["alias"], ObjectId.parse(entry["object"])))
    return workspaces, tuple(unavailable), tuple(aliases)


def load_observation(manifest: Path):
    workspaces, unavailable, aliases = load_workspaces(manifest)
    return ApplicationObservation.load(workspaces, unavailable=unavailable, aliases=aliases)


def add_graph_parser(sub):
    parser = sub.add_parser("graph", help="query explicitly loaded typed Context workspaces (read-only)")
    parser.add_argument("--manifest", required=True, type=Path,
                        help="authorized loaded-workspaces JSON manifest")
    parser.add_argument("--current", help="exact authored Context occurrence address")
    parser.add_argument("--json", action="store_true", help="emit shared API response as JSON")
    commands = parser.add_subparsers(dest="graph_command", required=True)
    commands.add_parser("contexts", help="list loaded current Contexts and exact addresses")
    nodes = commands.add_parser("nodes", help="raw graph Nodes")
    nodes.add_argument("--kind", action="append")
    nodes.add_argument("--role", action="append")
    edges = commands.add_parser("edges", help="raw graph Edges")
    edges.add_argument("--kind", action="append")
    edges.add_argument("--incident", action="store_true")
    lookup = commands.add_parser("lookup", help="resolve exact logical/occurrence address or alias")
    lookup.add_argument("address")
    detail = commands.add_parser("detail", help="inspect exact occurrence")
    detail.add_argument("address")
    document = commands.add_parser("document", help="inspect exact observed document metadata and bounded text")
    document.add_argument("address")
    links = commands.add_parser("links", help="list exact outgoing relationships with scope boundaries")
    links.add_argument("address")
    links.add_argument("--kind", action="append")
    resolve = commands.add_parser("resolve-link", help="resolve URI within exact observed document package")
    resolve.add_argument("address")
    resolve.add_argument("href")
    export = commands.add_parser("export", help="write exact observed document bytes to stdout; diagnostics to stderr")
    export.add_argument("address")
    search = commands.add_parser("search", help="search knowledge and identities in selected scope")
    search.add_argument("text")
    search.add_argument("--kind", action="append")
    search.add_argument("--limit", type=int, default=100)
    walk = commands.add_parser("navigate", help="bounded deterministic graph traversal")
    walk.add_argument("address")
    walk.add_argument("--direction", choices=[d.value for d in Direction], required=True)
    walk.add_argument("--kind", action="append")
    walk.add_argument("--max-depth", type=int, default=20)
    walk.add_argument("--max-nodes", type=int, default=1000)
    walk.add_argument("--max-edges", type=int, default=5000)
    consumers = commands.add_parser("consumers", help="known direct consumers of a logical Context identity")
    consumers.add_argument("address")


def _human(result):
    lines = ["Scope: " + (result["scope"]["current"] or ", ".join(result["scope"]["loaded"]))]
    for c in result["coverage"]:
        lines.append(f"Coverage {c['scope']}: {c['availability']}"
                     + (f" ({c['reason']})" if c["reason"] else ""))
    if "status" in result:
        lines.append("Lookup: " + result["status"])
    for node in result.get("nodes", []):
        rev = node["revision"][:12] if node["revision"] else "unknown"
        lines.extend((f"{node['label']} [{node['kind']}; {node['role']}; {rev}; {node['scope']}]",
                      "  " + node["address"]))
    for edge in result.get("edges", []):
        lines.extend((f"{edge['kind']} [{edge['address']}]",
                      "  " + edge["source"], "  -> " + edge["target"]))
        if edge["binding"]:
            lines.append("  binding: " + json.dumps(edge["binding"], ensure_ascii=False))
    if "node" in result:
        lines.append(json.dumps(result["node"], ensure_ascii=False, indent=2))
        lines.append(json.dumps(result["detail"], ensure_ascii=False, indent=2))
    if "resolution" in result:
        lines.append(json.dumps(result["resolution"], ensure_ascii=False, indent=2))
    if "document" in result:
        lines.append(json.dumps(result["document"], ensure_ascii=False, indent=2))
    for link in result.get("links", []):
        lines.append(json.dumps(link, ensure_ascii=False, indent=2))
    for visit in result.get("visits", []):
        lines.append(f"Depth {visit['depth']}: {visit['address']}")
    for boundary in result.get("boundaries", []):
        lines.append(f"Boundary {boundary['reason']}: {boundary['endpoint']}")
    if result.get("truncated"):
        lines.append("Truncated: increase an explicit query limit to continue.")
    if "complete" in result:
        lines.append("Complete within declared scope: " + str(result["complete"]))
    if "completeness" in result:
        lines.append("Coverage claim: " + result["completeness"])
    return "\n".join(lines)


def handle_graph_args(args) -> int:
    try:
        # A potentially long load must be visible, without contaminating JSON.
        print("Loading explicitly authorized typed Context observations...", file=sys.stderr, flush=True)
        app = load_observation(args.manifest)
        scope = app.current_context(args.current) if args.current else app.all_loaded()
        command = args.graph_command
        kinds = frozenset(args.kind) if getattr(args, "kind", None) else None
        if command == "contexts":
            result = app.contexts(scope)
        elif command == "nodes":
            result = app.nodes(scope, kinds=kinds,
                               roles=frozenset(args.role) if args.role else None)
        elif command == "edges":
            result = app.edges(scope, kinds=kinds, incident=args.incident)
        elif command == "lookup":
            result = app.lookup(scope, args.address)
        elif command == "detail":
            result = app.detail(scope, args.address)
        elif command == "document":
            result = app.document(scope, args.address)
        elif command == "links":
            result = app.links(scope, args.address, kinds=kinds)
        elif command == "resolve-link":
            result = app.resolve_document_link(scope, args.address, args.href)
        elif command == "export":
            if args.json:
                raise GraphError("Exact byte export cannot be combined with --json")
            sys.stdout.buffer.write(app.document_bytes(scope, args.address))
            return 0
        elif command == "search":
            result = app.search(scope, args.text, kinds=kinds, limit=args.limit)
        elif command == "navigate":
            result = app.navigate(scope, args.address, direction=Direction(args.direction),
                                  kinds=kinds, max_depth=args.max_depth,
                                  max_nodes=args.max_nodes, max_edges=args.max_edges)
        elif command == "consumers":
            result = app.consumers(scope, args.address)
        else:
            raise GraphError("Unknown graph command")
        print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2)
              if args.json else _human(result))
        return 0
    except (OSError, ValueError, ContextCanonError) as exc:
        print(f"contextcanon graph: error: {exc}", file=sys.stderr)
        return 2
