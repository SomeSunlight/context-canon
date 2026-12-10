"""Local I3 HTTP adapter. It does not own project semantics or write authority.

An explicit manifest grants the only repository access. Refresh observes those
same workspaces, never discovers/fetches/adopts new ones. Requests are tied to
one immutable observation and bounded result pages. Loopback + exact Host,
same-origin checks and a per-process bearer protect the local HTTP boundary.
"""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import hmac
import json
from pathlib import Path
import secrets
from threading import RLock
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .application_api import ApplicationObservation, QueryScope
from .context_graph import observe_workspace
from .dependency_core import Availability, Coverage, GraphError, Direction
from .graph_cli import load_workspaces
from .parser import ContextCanonError


class Query(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    observation: str = Field(min_length=64, max_length=64)
    operation: Literal["contexts", "nodes", "edges", "lookup", "detail", "search",
                       "navigate", "consumers", "document", "links", "download", "resolve-link", "effective-context", "effective-topic", "context-preview", "download-preview"]
    loaded: list[str] = Field(max_length=200)
    current: str | None = Field(default=None, max_length=8192)
    address: str | None = Field(default=None, max_length=8192)
    text: str | None = Field(default=None, max_length=1000)
    kinds: list[str] | None = Field(default=None, max_length=32)
    roles: list[str] | None = Field(default=None, max_length=32)
    incident: bool = False
    direction: Literal["outgoing", "incoming", "both"] = "both"
    offset: int = Field(default=0, ge=0, le=1_000_000)
    limit: int = Field(default=100, ge=1, le=250)

    @model_validator(mode="after")
    def valid(self):
        if len(set(self.loaded)) != len(self.loaded):
            raise ValueError("Duplicate loaded scopes")
        if self.operation in {"lookup", "detail", "navigate", "consumers", "document", "links", "download", "resolve-link", "effective-context", "effective-topic", "context-preview", "download-preview"} and not self.address:
            raise ValueError("Exact address or lookup term required")
        if self.operation in {"search", "resolve-link", "effective-topic"} and not self.text:
            raise ValueError("Search text required")
        return self


class Session:
    """One observed snapshot, personal selections supplied per query."""
    def __init__(self, manifest):
        self.workspaces, self.unavailable, self.aliases = load_workspaces(manifest)
        self.lock = RLock()
        self.app = None
        self.identity = None
        self.refresh()

    def refresh(self):
        with self.lock:
            projections, unavailable = [], list(self.unavailable)
            for scope, workspace in sorted(self.workspaces.items()):
                try:
                    projections.append(observe_workspace(scope, workspace))
                except (ContextCanonError, OSError, ValueError) as exc:
                    unavailable.append(Coverage(scope, Availability.UNAVAILABLE,
                                                reason=str(exc)))
            app = ApplicationObservation(projections, unavailable=unavailable,
                                         aliases=self.aliases)
            coverage = [asdict(c) for c in app.coverage]
            identity = hashlib.sha256(json.dumps(coverage, sort_keys=True,
                                                 ensure_ascii=False).encode()).hexdigest()
            self.app, self.identity = app, identity
            return self.library()

    def library(self):
        with self.lock:
            return {"observation": self.identity,
                    **self.app.contexts(self.app.all_loaded())}

    def query(self, query: Query):
        with self.lock:
            if query.observation != self.identity:
                raise HTTPException(409, "Observation changed. Refresh Library and select exact revision again.")
            app = self.app
            loaded = frozenset(query.loaded)
            if not loaded <= {c.scope for c in app.coverage}:
                raise GraphError("Query scope exceeds authorized observation")
            if query.current is not None:
                scope = app.current_context(query.current)
                if not scope.loaded <= loaded:
                    raise GraphError("Current Context is outside the selected loaded scopes")
            else:
                scope = QueryScope(loaded)
            kinds = frozenset(query.kinds) if query.kinds is not None else None
            roles = frozenset(query.roles) if query.roles is not None else None
            op = query.operation
            if op == "contexts":
                result = app.contexts(scope)
            elif op == "nodes":
                result = app.nodes(scope, kinds=kinds, roles=roles)
            elif op == "edges":
                result = app.edges(scope, kinds=kinds, incident=query.incident)
            elif op == "lookup":
                result = app.lookup(scope, query.address)
            elif op == "detail":
                result = app.detail(scope, query.address)
            elif op == "context-preview":
                result = app.context_preview(scope, query.address)
            elif op == "download-preview":
                return Response(app.context_preview_bytes(scope, query.address),
                                media_type="application/octet-stream",
                                headers={"Content-Disposition": "attachment"})
            elif op == "effective-context":
                result = app.effective_context(scope, query.address)
            elif op == "effective-topic":
                result = app.effective_topic(scope, query.address, query.text)
            elif op == "document":
                result = app.document(scope, query.address)
            elif op == "links":
                result = app.links(scope, query.address, kinds=kinds)
            elif op == "resolve-link":
                result = app.resolve_document_link(scope, query.address, query.text)
            elif op == "download":
                # Always attachment/octet-stream, never execute untrusted HTML.
                content = app.document_bytes(scope, query.address)
                return Response(content, media_type="application/octet-stream",
                                headers={"Content-Disposition": "attachment"})
            elif op == "search":
                # Shared API owns search semantics. Limit scan results; expose
                # a bound rather than silently claiming an exhaustive result.
                result = app.search(scope, query.text, kinds=kinds,
                                    limit=min(query.offset + query.limit + 1, 10000))
            elif op == "navigate":
                result = app.navigate(scope, query.address, direction=Direction(query.direction),
                                      kinds=kinds, max_depth=10, max_nodes=250, max_edges=1000)
            else:
                result = app.consumers(scope, query.address)
            field = ("links" if "links" in result else "nodes" if "nodes" in result else
                     "edges" if "edges" in result and op != "navigate" else None)
            if field:
                values = result[field]
                end = query.offset + query.limit
                result[field] = values[query.offset:end]
                result["page"] = {"offset": query.offset, "limit": query.limit,
                                  "observed_count": len(values),
                                  "has_more": end < len(values) or bool(result.get("truncated"))}
                if op == "search" and end >= 10000:
                    result["page"]["has_more"] = False
                    result["page"]["search_bound_reached"] = bool(result.get("truncated"))
            return {"observation": self.identity, **result}


def create_app(manifest: Path, *, host: str, token: str, assets: Path | None = None):
    if not token or len(token) < 32:
        raise ValueError("A strong per-process GUI session token is required")
    if not host.startswith("127.0.0.1:") or not host.split(":")[-1].isdigit():
        raise ValueError("Only explicit IPv4 loopback binding is supported")
    origin = "http://" + host
    session = Session(manifest)
    app = FastAPI(title="ContextCanon local Application API", version="1",
                  docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def boundary(request: Request, call_next):
        if request.headers.get("host") != host:
            return JSONResponse({"detail": "Invalid local Host"}, status_code=403)
        if request.headers.get("origin") not in (None, origin):
            return JSONResponse({"detail": "Invalid request Origin"}, status_code=403)
        if request.url.path.startswith("/api/"):
            supplied = request.headers.get("authorization", "")
            if not hmac.compare_digest(supplied.encode(), ("Bearer " + token).encode()):
                return JSONResponse({"detail": "Local session authentication required"}, status_code=401)
            if request.method == "POST":
                if request.headers.get("content-type", "").split(";")[0] != "application/json":
                    return JSONResponse({"detail": "JSON request required"}, status_code=415)
                # The server binds only loopback; reject large query bodies
                # before Pydantic parsing, including chunked transfer.
                length = request.headers.get("content-length")
                if length is None or not length.isdigit() or int(length) > 65536:
                    return JSONResponse({"detail": "Bounded Content-Length required"}, status_code=413)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; font-src 'self' data:; connect-src 'self'; "
            "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        return response

    @app.exception_handler(GraphError)
    async def graph_error(request, exc):
        return JSONResponse({"detail": str(exc)}, status_code=422)

    @app.get("/api/v1/library")
    def library():
        return session.library()

    @app.post("/api/v1/refresh")
    def refresh():
        return session.refresh()

    @app.post("/api/v1/query")
    def query(data: Query):
        return session.query(data)

    @app.get("/api/v1/openapi")
    def openapi():
        return app.openapi()

    if assets is not None:
        assets = assets.resolve(strict=True)
        if not (assets / "index.html").is_file() or not (assets / "assets").is_dir():
            raise ValueError("Built GUI assets are missing; build the frontend first")
        app.mount("/assets", StaticFiles(directory=assets / "assets", follow_symlink=False),
                  name="assets")

        @app.get("/")
        def index():
            return FileResponse(assets / "index.html")
    return app


def launch(manifest, *, port=8765, assets=None):
    import sys
    import uvicorn
    host = f"127.0.0.1:{port}"
    token = secrets.token_urlsafe(32)
    if assets is None:
        assets = Path(__file__).parent / "data" / "gui"
    print("Loading explicitly authorized Context observations...", file=sys.stderr, flush=True)
    app = create_app(manifest, host=host, token=token, assets=assets)
    # Fragment never enters HTTP request logs. Browser exchanges it for a
    # per-tab sessionStorage bearer and removes it from the visible route.
    print(f"Open ContextCanon in your browser: http://{host}/#session={token}", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=port, proxy_headers=False,
                access_log=False, server_header=False)
