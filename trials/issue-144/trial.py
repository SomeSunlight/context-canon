"""Disposable trial: authoritative YAML, typed application service, CLI and HTTP."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import secrets
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Literal
from uuid import uuid4

import yaml
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

ROOT = Path(__file__).resolve().parent
MARKER = "contextcanon-144-disposable-v1"
PART = r"[a-z][a-z0-9-]{0,39}"
KEY = re.compile(PART + "--" + PART + r"\Z")
MAX_BYTES = 1_000_000
MAX_NODES = 1000


class Failure(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Element(Strict):
    id: str = Field(pattern=r"^[a-f0-9]{32}$")
    number: int = Field(ge=1)
    kind: Literal["Rule", "Recommendation", "Resource", "Question"]
    title: str = Field(min_length=1, max_length=200)
    text: str = Field(max_length=50000)
    details: dict = Field(default_factory=dict)


class Edge(Strict):
    kind: Literal["Parent", "Reference"]
    target: str = Field(pattern="^" + PART + "--" + PART + "$")


class Node(Strict):
    id: str = Field(pattern="^" + PART + "$")
    revision: str = Field(pattern="^" + PART + "$")
    editable: bool
    alias: str = Field(pattern=r"^[A-Z][A-Z0-9]{0,9}$")
    title: str = Field(min_length=1, max_length=200)
    next_number: int = Field(ge=1)
    imports: list[Edge]
    elements: list[Element]

    @property
    def key(self):
        return self.id + "--" + self.revision

    @model_validator(mode="after")
    def unique(self):
        nums = [e.number for e in self.elements]
        ids = [e.id for e in self.elements]
        edges = [(e.kind, e.target) for e in self.imports]
        if (len(set(nums)) != len(nums) or len(set(ids)) != len(ids)
                or len(set(edges)) != len(edges)
                or self.next_number <= max(nums, default=0)):
            raise ValueError("duplicate identity/edge or invalid next_number")
        return self


class Command(Strict):
    key: str
    expected: str = Field(pattern=r"^[a-f0-9]{64}$")
    action: Literal["add", "edit", "remove", "link", "unlink"]
    element_id: str | None = None
    kind: Literal["Rule", "Recommendation", "Resource", "Question"] = "Rule"
    title: str = ""
    text: str = ""
    details: dict = Field(default_factory=dict)
    edge: Edge | None = None


class UniqueLoader(yaml.SafeLoader):
    pass


def mapping(loader, node):
    pairs = loader.construct_pairs(node, deep=True)
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError("duplicate YAML key: " + str(k))
        result[k] = v
    return result


UniqueLoader.add_constructor("tag:yaml.org,2002:map", mapping)


def serialize(node):
    return yaml.safe_dump(node.model_dump(mode="json"), sort_keys=False,
                          allow_unicode=True).encode("utf-8")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def checked_file(path):
    if path.is_symlink() or not path.is_file():
        raise Failure("Missing or unsafe file: " + path.name, 404)
    if path.stat().st_size > MAX_BYTES:
        raise Failure("File exceeds trial size limit: " + path.name)
    return path.read_bytes()


class Workspace:
    def __init__(self, root):
        root = Path(root).absolute()
        if any(p.is_symlink() for p in [root, *root.parents]):
            raise Failure("Symlink workspace paths are not supported")
        self.root = root.resolve()
        if checked_file(self.root / ".trial-workspace").decode() != MARKER:
            raise Failure("Not an explicitly initialized trial workspace")
        self.nodes = self.root / "nodes"
        if self.nodes.is_symlink() or not self.nodes.is_dir():
            raise Failure("Missing or unsafe nodes directory")

    def path(self, key):
        if not KEY.fullmatch(key):
            raise Failure("Invalid node key")
        return self.nodes / (key + ".yaml")

    def read(self, key):
        raw = checked_file(self.path(key))
        try:
            node = Node.model_validate(yaml.load(raw, Loader=UniqueLoader))
            # Reject YAML types that cannot travel through the JSON API.
            json.dumps(node.model_dump(mode="json"), allow_nan=False)
        except (ValueError, TypeError, yaml.YAMLError, RecursionError) as exc:
            raise Failure("Invalid YAML/model in " + key + ": " + str(exc), 422) from exc
        if node.key != key:
            raise Failure("File and node identity differ: " + key, 422)
        return node, digest(raw)

    def catalog(self):
        paths = sorted(self.nodes.glob("*.yaml"))
        if len(paths) > MAX_NODES:
            raise Failure("Trial node limit exceeded")
        return {p.stem: self.read(p.stem)[0] for p in paths}

    def show(self, key):
        node, revision = self.read(key)
        return {"node": node.model_dump(mode="json"), "key": key, "expected": revision}

    def summary(self, node):
        return {"key": node.key, "title": node.title, "alias": node.alias,
                "revision": node.revision, "editable": node.editable}

    def project(self, search=""):
        return [self.summary(n) for n in self.catalog().values()
                if search.casefold() in (n.title + " " + n.alias + " " + n.key).casefold()]

    def neighbors(self, key, direction="imports"):
        nodes = self.catalog()
        if key not in nodes:
            raise Failure("Unknown node " + key, 404)
        if direction == "imports":
            pairs = [(e.target, e.kind) for e in nodes[key].imports]
        elif direction == "consumers":
            pairs = [(n.key, e.kind) for n in nodes.values() for e in n.imports if e.target == key]
        else:
            raise Failure("Unknown direction")
        return [{"key": k, "kind": kind, "available": k in nodes,
                 "node": self.summary(nodes[k]) if k in nodes else None}
                for k, kind in sorted(pairs)]

    def scope(self, key):
        nodes = self.catalog()
        if key not in nodes:
            raise Failure("Unknown scope " + key, 404)
        seen, missing, todo = set(), set(), [key]
        while todo:
            k = todo.pop()
            if k in seen:
                continue
            seen.add(k)
            if k not in nodes:
                missing.add(k)
            else:
                todo.extend(e.target for e in nodes[k].imports)
        return nodes, sorted(seen - missing), sorted(missing)

    def resolve(self, key, address="", completion=False):
        nodes, reachable, missing = self.scope(key)
        matches = []
        for k in reachable:
            node = nodes[k]
            for e in node.elements:
                short = ("" if k == key else node.alias) + "#" + str(e.number)
                if (short.upper().startswith(address.upper()) if completion
                        else short.upper() == address.upper()):
                    matches.append({"address": short, "key": k, "node_id": node.id,
                                    "revision": node.revision, "element_id": e.id,
                                    "kind": e.kind, "title": e.title})
        # Missing imports mean we cannot claim uniqueness of a qualified reference.
        incomplete = bool(missing) and not address.startswith("#")
        status = ("incomplete" if incomplete else "ambiguous" if len(matches) > 1
                  else "resolved" if matches else "not-found")
        return {"status": status, "matches": matches[:100], "total": len(matches),
                "missing": missing}

    @contextmanager
    def lock(self):
        lock = self.root / ".write-lock"
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError as exc:
            raise Failure("Workspace busy; retry after writer exits", 409) from exc
        try:
            os.close(fd)
            yield
        finally:
            lock.unlink()

    def candidate(self, cmd):
        old, actual = self.read(cmd.key)
        if actual != cmd.expected:
            raise Failure("Stale file revision; reload before applying", 409)
        if not old.editable:
            raise Failure("Historical fixture revision is read-only", 409)
        new = old.model_copy(deep=True)
        if cmd.action == "add":
            # Preview and apply derive the same trial identity from the exact base and command.
            identity = digest((cmd.key + cmd.expected + str(new.next_number)).encode())[:32]
            new.elements.append(Element(id=identity, number=new.next_number, kind=cmd.kind,
                                        title=cmd.title, text=cmd.text, details=cmd.details))
            new.next_number += 1
        elif cmd.action in ("edit", "remove"):
            index = next((i for i, e in enumerate(new.elements) if e.id == cmd.element_id), None)
            if index is None:
                raise Failure("Element not found", 404)
            if cmd.action == "remove":
                new.elements.pop(index)
            else:
                e = new.elements[index]
                new.elements[index] = Element(id=e.id, number=e.number, kind=cmd.kind,
                                              title=cmd.title, text=cmd.text, details=cmd.details)
        else:
            if cmd.edge is None:
                raise Failure("Missing edge")
            if cmd.action == "unlink":
                if cmd.edge not in new.imports:
                    raise Failure("Edge not found", 404)
                new.imports.remove(cmd.edge)
            else:
                nodes = self.catalog()
                if cmd.edge.target not in nodes:
                    raise Failure("Unavailable target", 404)
                if cmd.edge.kind == "Parent":
                    todo, seen = [cmd.edge.target], set()
                    while todo:
                        k = todo.pop()
                        if k == cmd.key:
                            raise Failure("Parent cycle rejected")
                        if k not in seen:
                            seen.add(k)
                            if k not in nodes:
                                raise Failure("Cannot verify Parent cycle: missing target " + k)
                            todo.extend(e.target for e in nodes[k].imports if e.kind == "Parent")
                new.imports.append(cmd.edge)
        return old, Node.model_validate(new.model_dump(mode="json"))

    def command(self, cmd, apply=False):
        def result(old, new):
            return {"key": cmd.key, "before": old.model_dump(mode="json"),
                    "after": new.model_dump(mode="json"), "expected": digest(serialize(new)),
                    "applied": apply}
        if not apply:
            return result(*self.candidate(cmd))
        with self.lock():
            old, new = self.candidate(cmd)
            path = self.path(cmd.key)
            fd, temp = tempfile.mkstemp(prefix=".trial-", suffix=".tmp", dir=self.nodes)
            try:
                with os.fdopen(fd, "wb") as stream:
                    stream.write(serialize(new))
                    stream.flush()
                    os.fsync(stream.fileno())
                if digest(checked_file(path)) != cmd.expected:
                    raise Failure("File changed during write; reload", 409)
                os.replace(temp, path)
            finally:
                if os.path.exists(temp):
                    os.unlink(temp)
            return result(old, new)


def fixture_nodes():
    def element(identity, number, kind, title, text, details=None):
        return Element(id=f"{identity:032x}", number=number, kind=kind, title=title,
                       text=text, details=details or {})
    def node(id, rev, alias, title, edges, elements, editable=True):
        return Node(id=id, revision=rev, alias=alias, title=title, editable=editable,
                    next_number=max((e.number for e in elements), default=0)+1,
                    imports=[Edge(kind=k, target=t) for k, t in edges], elements=elements)
    return [
        node("dispatcher", "draft", "LD", "Llama Dispatcher", [
            ("Parent", "github--draft"), ("Parent", "defaults--draft"),
            ("Reference", "foundation--r1")], [
            element(1, 1, "Rule", "Keep secrets out of sandboxes", "Never store productive provider credentials inside the sandbox."),
            element(2, 2, "Question", "Which workflow applies?", "Compare DW#17 across both paths."),
            element(3, 3, "Resource", "Synthetic configuration", "Illustrative only.", {"path": "example.yaml", "tags": ["local", "trial"]})]),
        node("github", "draft", "GH", "GitHub workflow", [("Parent", "workflow--r1")],
             [element(4, 1, "Recommendation", "Review before merge", "Keep the owner gate explicit.")]),
        node("defaults", "draft", "DF", "Defaults", [("Parent", "workflow--r2")],
             [element(5, 1, "Rule", "Use safe defaults", "Prefer explicit local configuration.")]),
        node("workflow", "r1", "DW", "Development Workflow", [],
             [element(6, 17, "Rule", "Record recovery knowledge", "Record important decisions in PLAN.")], False),
        node("workflow", "r2", "DW", "Development Workflow", [],
             [element(6, 17, "Rule", "Record recovery knowledge", "Record important decisions in PLAN and STATE."),
              element(7, 18, "Recommendation", "Batch verification", "Run focused checks before full CI.")], False),
        node("foundation", "r1", "F", "Foundation", [],
             [element(8, 3, "Rule", "Stable identity", "Identity survives renames and reorder.")], False),
    ]


def init(root):
    root = Path(root).absolute()
    if root.exists() or root.is_symlink() or any(p.is_symlink() for p in root.parents):
        raise Failure("Choose a NEW workspace directory; existing data is never overwritten")
    root.mkdir(parents=False)
    (root / "nodes").mkdir()
    for n in fixture_nodes():
        (root / "nodes" / (n.key + ".yaml")).write_bytes(serialize(n))
    (root / ".trial-workspace").write_text(MARKER, encoding="utf-8")


def make_app(workspace, token, port, static=True):
    app = FastAPI(title="ContextCanon #144 trial", docs_url=None, redoc_url=None,
                  openapi_url=None)
    origin = f"http://127.0.0.1:{port}"

    @app.middleware("http")
    async def guard(request: Request, call_next):
        if request.headers.get("host") != f"127.0.0.1:{port}":
            return JSONResponse({"detail": "Invalid Host"}, 403)
        if request.headers.get("origin") not in (None, origin):
            return JSONResponse({"detail": "Invalid Origin"}, 403)
        if request.url.path.startswith("/api/"):
            if not secrets.compare_digest(request.headers.get("x-trial-token", ""), token):
                return JSONResponse({"detail": "Trial access token required"}, 401)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    @app.exception_handler(Failure)
    async def failure(request, exc):
        return JSONResponse({"detail": str(exc)}, exc.status)

    @app.exception_handler(ValidationError)
    async def validation(request, exc):
        return JSONResponse({"detail": str(exc)}, 422)

    @app.get("/api/project")
    def project(search: str = ""):
        return workspace.project(search)

    @app.get("/api/node/{key}")
    def show(key: str):
        return workspace.show(key)

    @app.get("/api/graph/{key}")
    def graph(key: str, direction: Literal["imports", "consumers"] = "imports"):
        return workspace.neighbors(key, direction)

    @app.get("/api/resolve/{key}")
    def resolve(key: str, address: str = "", completion: bool = False):
        return workspace.resolve(key, address, completion)

    @app.post("/api/preview")
    def preview(command: Command):
        return workspace.command(command)

    @app.post("/api/apply")
    def apply(command: Command):
        return workspace.command(command, True)

    @app.get("/api/openapi.json")
    def schema():
        return app.openapi()

    if static:
        app.mount("/", StaticFiles(directory=ROOT / "dist", html=True), name="ui")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    sub = parser.add_subparsers(dest="op", required=True)
    sub.add_parser("init")
    p = sub.add_parser("project")
    p.add_argument("--search", default="")
    p = sub.add_parser("show")
    p.add_argument("key")
    p = sub.add_parser("graph")
    p.add_argument("key")
    p.add_argument("--direction", choices=["imports", "consumers"], default="imports")
    for name in ("resolve", "complete"):
        p = sub.add_parser(name)
        p.add_argument("key")
        p.add_argument("address")
    for name in ("preview", "apply"):
        p = sub.add_parser(name)
        p.add_argument("file", type=Path)
    p = sub.add_parser("serve")
    p.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    try:
        if args.op == "init":
            init(args.workspace)
            result = {"workspace": str(args.workspace), "initialized": True}
        else:
            ws = Workspace(args.workspace)
            if args.op == "serve":
                import uvicorn
                if not (ROOT / "dist" / "index.html").is_file():
                    raise Failure("Build GUI first: npm install && npm run build")
                token = secrets.token_urlsafe(32)
                print(f"Open http://127.0.0.1:{args.port}/#{token}", flush=True)
                print(f"UX sketch: http://127.0.0.1:{args.port}/ux.html", flush=True)
                uvicorn.run(make_app(ws, token, args.port), host="127.0.0.1", port=args.port)
                return
            if args.op == "project":
                result = ws.project(args.search)
            elif args.op == "show":
                result = ws.show(args.key)
            elif args.op == "graph":
                result = ws.neighbors(args.key, args.direction)
            elif args.op in ("resolve", "complete"):
                result = ws.resolve(args.key, args.address, args.op == "complete")
            else:
                result = ws.command(Command.model_validate_json(args.file.read_bytes()), args.op == "apply")
        print(json.dumps(result, ensure_ascii=True, indent=2))
    except (Failure, ValidationError, OSError, ValueError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=True), file=sys.stderr)
        sys.exit(3 if isinstance(exc, Failure) and exc.status == 409 else 2)


if __name__ == "__main__":
    main()
