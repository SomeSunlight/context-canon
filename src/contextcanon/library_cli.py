"""Explicit personal Library registration and bounded, read-only discovery.

A registered source is not an adopted Parent/Reference or a write grant.
Discovery never activates a Node, loads knowledge or fetches the network.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import stat
import sys
from urllib.parse import urlsplit

from .dependency_core import GraphError
from .graph_cli import MANIFEST_SCHEMA, _mapping, load_workspaces
from .parser import ContextCanonError
from .typed_nodes import NODE_FILE
from .typed_workspace import LEGACY, _read, _root, _write


def discover(root: Path, *, max_depth=6, max_entries=20000):
    root = _root(root)
    if not 0 <= max_depth <= 32 or not 1 <= max_entries <= 100000:
        raise GraphError("Discovery bounds: depth 0..32, entries 1..100000")
    candidates, gaps = [], []
    todo = [(root, 0, None)]
    entries = 0
    while todo:
        directory, depth, repository = todo.pop()
        try:
            with os.scandir(directory) as scan:
                children = []
                for child in scan:
                    if entries >= max_entries:
                        gaps.append({"path": directory.relative_to(root).as_posix(), "reason": "entry limit"})
                        return {"root": str(root), "candidates": candidates, "complete": False,
                                "entries": entries, "gaps": gaps}
                    entries += 1
                    info = child.stat(follow_symlinks=False)
                    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
                        gaps.append({"path": Path(child.path).relative_to(root).as_posix(), "reason": "redirect not followed"})
                        continue
                    children.append((child.name, info.st_mode))
        except OSError as exc:
            gaps.append({"path": directory.relative_to(root).as_posix(), "reason": str(exc)})
            continue
        kinds = dict(children)
        if ".git" in kinds and (stat.S_ISDIR(kinds[".git"]) or stat.S_ISREG(kinds[".git"])):
            repository = directory
        formats = [name for name in (NODE_FILE, LEGACY) if name in kinds and stat.S_ISREG(kinds[name])]
        if formats:
            candidates.append({"path": directory.relative_to(root).as_posix(),
                               "repository": str(repository) if repository is not None else None,
                               "node_path": directory.relative_to(repository).as_posix() if repository is not None else None,
                               "formats": formats})
        for name, mode in sorted(children, reverse=True):
            if not stat.S_ISDIR(mode) or name.startswith(".") or name.casefold() in {"context", "node_modules", "__pycache__"}:
                continue
            child = directory / name
            if depth < max_depth:
                todo.append((child, depth + 1, repository))
            else:
                gaps.append({"path": child.relative_to(root).as_posix(), "reason": "depth limit"})
    return {"root": str(root), "candidates": sorted(candidates, key=lambda c: c["path"]),
            "complete": not gaps, "entries": entries, "gaps": gaps}


def _registry(manifest):
    manifest = Path(manifest).absolute()
    _root(manifest.parent)
    before = _read(manifest)
    if before is None:
        return manifest, before, {"schema": MANIFEST_SCHEMA, "workspaces": [], "unavailable": []}
    # Validate before changing anything, including all existing declarations.
    load_workspaces(manifest)
    return manifest, before, json.loads(before.decode("utf-8"), object_pairs_hook=_mapping)


def register(manifest, scope, *, repo=None, control=None, store=None, node_paths=(), remote=None):
    """Explicitly append a declaration; no overwrite, clone, activation or adoption."""
    from .snapshot_engine import LocalObjectStore
    from .typed_workspace import TypedWorkspace
    manifest, before, raw = _registry(manifest)
    if not isinstance(scope, str) or not scope.strip() or scope != scope.strip() or any(ord(c)<32 for c in scope):
        raise GraphError("Valid explicit scope required")
    if scope in {w["scope"] for w in (*raw["workspaces"], *raw["unavailable"])}:
        raise GraphError("Scope already registered; remove explicitly before replacing")
    if remote is not None:
        # Store an explicit sanitized HTTPS location only. No credential use or fetch.
        url = urlsplit(remote)
        if (url.scheme != "https" or not url.hostname or url.username or url.password
                or url.query or url.fragment or not url.path or any(ord(c)<32 for c in remote)):
            raise GraphError("Remote source requires an explicit HTTPS location without credentials, query or fragment")
        raw["unavailable"].append({"scope": scope, "availability": "unknown",
                                   "reason": "Registered remote; not observed or fetched: " + remote})
    else:
        if repo is None or control is None or store is None or not node_paths:
            raise GraphError("Local registration requires explicit repo, control, store and Node paths")
        workspace = TypedWorkspace(Path(repo), Path(control), LocalObjectStore(Path(store)),
                                   node_paths=node_paths)
        if any((manifest.parent / w["repo"]).resolve(strict=True) == workspace.repo for w in raw["workspaces"]):
            raise GraphError("Repository already registered")
        raw["workspaces"].append({"scope": scope, "repo": str(workspace.repo),
                                  "control": str(workspace.control), "store": str(workspace.store.root),
                                  "node_paths": list(workspace.paths)})
    _write(manifest, before, (json.dumps(raw, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    return {"registered": scope, "manifest": str(manifest), "observed": False}


def remove(manifest, scope):
    manifest, before, raw = _registry(manifest)
    if not any(w["scope"] == scope for w in (*raw["workspaces"], *raw["unavailable"])):
        raise GraphError("Scope is not registered")
    raw["workspaces"] = [w for w in raw["workspaces"] if w["scope"] != scope]
    raw["unavailable"] = [w for w in raw["unavailable"] if w["scope"] != scope]
    if "aliases" in raw:
        raw["aliases"] = [a for a in raw["aliases"] if a["scope"] != scope]
    _write(manifest, before, (json.dumps(raw, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    return {"removed": scope, "manifest": str(manifest), "source_deleted": False}


def add_library_parser(sub):
    parser = sub.add_parser("library", help="manage explicit personal source registration, not normative imports")
    commands = parser.add_subparsers(dest="library_command", required=True)
    inspect = commands.add_parser("inspect", help="inspect project format without writing")
    inspect.add_argument("--root", required=True, type=Path)
    scan = commands.add_parser("discover", help="bounded local candidate discovery (no adoption)")
    scan.add_argument("--root", required=True, type=Path)
    scan.add_argument("--max-depth", type=int, default=6)
    scan.add_argument("--max-entries", type=int, default=20000)
    local = commands.add_parser("register", help="register exact existing local directories and Node paths")
    remote = commands.add_parser("register-remote", help="record explicit HTTPS location as unobserved")
    forget = commands.add_parser("remove", help="remove only a personal registration, never project files")
    for cmd in (local, remote, forget):
        cmd.add_argument("--manifest", type=Path, required=True)
        cmd.add_argument("--scope", required=True)
    for name in ("repo", "control", "store"):
        local.add_argument("--"+name, required=True, type=Path)
    local.add_argument("--node", action="append", required=True)
    remote.add_argument("--url", required=True)


def handle_library_args(args):
    try:
        if args.library_command == "inspect":
            from .personal import inspect_project
            result = inspect_project(args.root)
        elif args.library_command == "discover":
            print("Scanning explicitly authorized local root within bounds...", file=sys.stderr, flush=True)
            result = discover(args.root, max_depth=args.max_depth, max_entries=args.max_entries)
        elif args.library_command == "register":
            result = register(args.manifest, args.scope, repo=args.repo, control=args.control,
                              store=args.store, node_paths=args.node)
        elif args.library_command == "register-remote":
            result = register(args.manifest, args.scope, remote=args.url)
        else:
            result = remove(args.manifest, args.scope)
        print(json.dumps(result, indent=2, ensure_ascii=False, sort_keys=True))
        return 0
    except (OSError, ValueError, ContextCanonError) as exc:
        print(f"contextcanon library: error: {exc}", file=sys.stderr, flush=True)
        return 2
