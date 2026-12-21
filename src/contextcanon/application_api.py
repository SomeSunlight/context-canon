"""I2 shared, headless read API. GUI/CLI/HTTP adapters consume this contract.

An application observation is immutable-by-interface. Loading/refresh is
explicit; a filter cannot discover, accept, mutate or broaden authorized data.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import json
from typing import Iterable

from .context_graph import ContextProjection, current_selection, observe_workspace
from .dependency_core import (
    Availability, Coverage, DependencyGraph, Direction, GraphError, ObjectId,
    OccurrenceId, Selection,
)

SCHEMA = "contextcanon/graph-query/v1"


def _vertex(v, detail):
    return {
        "address": v.identity.address,
        "object": v.identity.object.address,
        "kind": v.identity.object.kind,
        "scope": v.identity.scope,
        "revision": v.identity.revision,
        "slot": v.identity.slot,
        "label": v.label,
        "availability": v.availability.value,
        "owner": v.owner.address if v.owner else None,
        "owner_occurrence": v.owner_occurrence.address if v.owner_occurrence else None,
        "locator": v.locator,
        "aliases": list(v.aliases),
        "role": detail.role,
    }


def _edge(e):
    return {
        "address": e.address, "scope": e.scope, "kind": e.kind,
        "source": e.source.address, "target": e.target.address,
        "binding": asdict(e.binding) if e.binding else None,
    }


@dataclass(frozen=True)
class QueryScope:
    """An independent scope selection, not a view/filter or authorization."""
    loaded: frozenset[str]
    current: OccurrenceId | None = None
    selected: frozenset[OccurrenceId] | None = None


class ApplicationObservation:
    def __init__(self, projections: Iterable[ContextProjection], *,
                 unavailable: Iterable[Coverage] = (), aliases=()):
        projections = tuple(projections)
        unavailable = tuple(unavailable)
        if any(c.availability == Availability.KNOWN for c in unavailable):
            raise GraphError("Unavailable scope cannot claim known coverage")
        self.coverage = tuple(sorted(
            (*[p.coverage for p in projections], *unavailable), key=lambda c: c.scope))
        # Explicit per-scope shorthand registration. No heuristic Node-name
        # abbreviation or collapse of multiple logical/accepted occurrences.
        declared = {c.scope for c in self.coverage}
        by_identity = {}
        for scope, alias, identity in aliases:
            if scope not in declared or not isinstance(identity, ObjectId):
                raise GraphError("Alias registration outside declared scope or invalid identity")
            if (not isinstance(alias, str) or not alias or alias != alias.strip()
                    or any(ord(c) < 32 or ord(c) == 127 for c in alias)
                    or alias.startswith(("cc:", "occ:", "edge:"))):
                raise GraphError("Invalid explicit alias")
            by_identity.setdefault((scope, identity), set()).add(alias)
        def decorated(v):
            extra = by_identity.get((v.identity.scope, v.identity.object), ())
            return replace(v, aliases=tuple(dict.fromkeys((*v.aliases, *sorted(extra)))))
        self._graph = DependencyGraph(
            (decorated(v) for p in projections for v in p.vertices),
            (e for p in projections for e in p.edges), self.coverage)
        self._alias_targets = tuple(sorted((scope, alias, identity.address)
                                           for (scope, identity), names in by_identity.items()
                                           for alias in names))
        self._details = {o: d for p in projections for o, d in p.details.items()}
        self._target_declarations = {a: d for p in projections for a, d in p.target_declarations.items()}
        self._document_locations = {o: loc for p in projections for o, loc in p.document_locations.items()}
        self._package_documents = {key: o for p in projections for key, o in p.package_documents.items()}
        self._documents = {o: content for p in projections for o, content in p.documents.items()}
        self._current = frozenset(o for p in projections for o in p.current)
        self._scopes = frozenset(c.scope for c in self.coverage)
        if not self._scopes:
            raise GraphError("No explicitly declared application scope")

    @classmethod
    def load(cls, workspaces, *, unavailable=(), aliases=()):
        """Explicit scope->workspace input; fail closed on a failed observation.

        Do not silently drop failed workspaces. The caller may explicitly
        supply unavailable coverage for a scope not observed in this cycle.
        """
        return cls((observe_workspace(scope, w) for scope, w in sorted(workspaces.items())),
                   unavailable=unavailable, aliases=aliases)

    def all_loaded(self) -> QueryScope:
        return QueryScope(self._scopes)

    def current_context(self, address: str) -> QueryScope:
        occurrence = OccurrenceId.parse(address)
        if occurrence not in self._current:
            raise GraphError("Current Context must be an exact observed authored occurrence")
        return QueryScope(frozenset((occurrence.scope,)), occurrence)

    def _view(self, scope: QueryScope):
        if not isinstance(scope, QueryScope) or not scope.loaded <= self._scopes:
            raise GraphError("Query scope exceeds authorized observation")
        if scope.current is not None:
            if scope.current not in self._current or scope.loaded != {scope.current.scope}:
                raise GraphError("Invalid exact Current Context selection")
            return self._graph.select(current_selection(scope.current))
        if scope.selected is not None and any(
                owner not in self._current or owner.scope not in scope.loaded for owner in scope.selected):
            raise GraphError("Invalid selected Context")
        return self._graph.select(Selection(scope.loaded, owner_occurrences=scope.selected))

    def _response(self, scope, view, **data):
        return {"schema": SCHEMA,
                "scope": {"loaded": sorted(scope.loaded),
                          "current": scope.current.address if scope.current else None},
                "coverage": [asdict(c) for c in view.coverage],
                **data}

    def contexts(self, scope: QueryScope):
        """Show Parents first without substituting current knowledge for accepted pins."""
        view = self._view(scope)
        result = self._response(scope, view, nodes=[
            _vertex(v, self._details[v.identity]) for v in view.vertices()
            if v.identity in self._current])
        roots = {(n["scope"], n["object"]): n for n in result["nodes"]}
        parents = {key: set() for key in roots}
        for edge in view.edges(kinds=frozenset({"parent"})):
            child = edge.scope, edge.source.object.address
            parent = edge.scope, edge.target.object.address
            if child in parents and parent in roots:
                parents[child].add(parent)
        ordered = []
        while parents:
            ready = [k for k, deps in parents.items() if not deps.intersection(parents)]
            # Historical bindings can form a cycle when projected onto current IDs.
            for key in sorted(ready or list(parents), key=lambda k: (k[0], roots[k]["label"], k[1])):
                ordered.append(roots[key])
                del parents[key]
        return {**result, "nodes": ordered}

    def nodes(self, scope: QueryScope, *, kinds=None, roles=None, tree=False):
        view = self._view(scope)
        vertices = view.vertices(kinds=kinds)
        if tree:
            # Projection details are inserted in compiler presentation order.
            position = {key: i for i, key in enumerate(self._details)}
            groups = ("accepted-parent", "accepted-reference", "inherited", "local")
            rank = {role: i for i, role in enumerate(groups)}
            vertices = sorted(vertices, key=lambda v: (
                rank.get(self._details[v.identity].role, len(groups)), position[v.identity]))
        return self._response(scope, view, nodes=[
            _vertex(v, self._details[v.identity]) for v in vertices
            if roles is None or self._details[v.identity].role in roles])

    def edges(self, scope: QueryScope, *, kinds=None, incident=False):
        view = self._view(scope)
        return self._response(scope, view, edges=[
            _edge(e) for e in view.edges(kinds=kinds, incident=incident)])

    def lookup(self, scope: QueryScope, address_or_alias: str):
        view = self._view(scope)
        matches = view.lookup(address_or_alias)
        observed = {(v.identity.scope, v.identity.object.address) for v in matches}
        declared = {(s, identity) for s, alias, identity in self._alias_targets
                    if s in scope.loaded and alias == address_or_alias
                    and (scope.current is None or (s, identity) in observed)}
        status = ("ambiguous" if len(matches) > 1 or len(observed | declared) > 1
                  else "unique" if matches else "unknown")
        return self._response(scope, view, status=status,
                              nodes=[_vertex(v, self._details[v.identity]) for v in matches],
                              declared_alias_targets=[{"scope": s, "object": identity,
                                                       "observed": (s, identity) in observed}
                                                      for s, identity in sorted(declared)])

    def detail(self, scope: QueryScope, address: str):
        view = self._view(scope)
        occurrence = OccurrenceId.parse(address)
        matches = [v for v in view.lookup(address) if v.identity == occurrence]
        if len(matches) != 1:
            raise GraphError("Exact occurrence is not in selected observation")
        v = matches[0]
        detail = self._details[occurrence]
        return self._response(scope, view, node=_vertex(v, detail), detail=detail.data())

    def effective_context(self, scope: QueryScope, address: str):
        """Resolved knowledge for one explicitly selected current Context.

        The compiler already composed Parents/overrides/removals. This is a
        view of its effective occurrences, never recomposition from raw YAML,
        accepted carrier inspection, or live-provider fallback. Reference
        Topics are separately informational; Reference Rules never apply.
        """
        selected = self.detail(scope, address)
        if selected["node"]["role"] != "current":
            raise GraphError("Effective Context requires an exact current authored Context")
        current = self.current_context(address)
        result = self.detail(current, address)
        view = self._view(current)

        def row(v):
            detail = self._details[v.identity]
            return {"node": _vertex(v, detail), "detail": detail.data()}

        def topic(v):
            return {**row(v), "targets": self.links(
                current, v.identity.address,
                kinds=frozenset(("requires", "optional")))["links"]}

        vertices = view.vertices()
        rules = [row(v) for v in vertices
                 if v.identity.object.kind == "rule"
                 and self._details[v.identity].role in ("local", "inherited")]
        topics = [topic(v) for v in vertices
                  if v.identity.object.kind == "topic"
                  and self._details[v.identity].role in ("local", "inherited")]
        direct = self.links(current, address, kinds=frozenset(("parent", "reference")))["links"]
        imports = []
        references = []
        by_address = {v.identity.address: v for v in vertices}
        contains = view.edges(kinds=frozenset(("contains",)))
        for link in direct:
            carrier = link["target"]
            info = {**link, "package": self.detail(current, carrier["address"])["detail"]}
            imports.append(info)
            if link["edge"]["kind"] == "reference":
                members = [by_address[e.target.address] for e in contains
                           if e.source.address == carrier["address"]
                           and e.target.address in by_address
                           and e.target.object.kind == "topic"]
                references.append({"node": carrier, "package": info["package"],
                                   "topics": [topic(v) for v in members]})
        return {**result, "effective": {
            "rules": rules, "topics": topics, "imports": imports,
            "references": references,
            "removed_rules": [row(v) for v in vertices if self._details[v.identity].role == "removed"],
            "local_changes": [row(v) for v in vertices if self._details[v.identity].role == "local-change"],
        }}

    def context_preview_bytes(self, scope: QueryScope, address: str) -> bytes:
        """Exactly the default agent CLI output, not the historical package."""
        from .consumption_view import render_brief
        return render_brief(self.effective_context(scope, address)).encode("utf-8")

    def context_preview(self, scope: QueryScope, address: str):
        """Read-only preview of the same bytes; large output remains downloadable."""
        from .snapshot_engine import ObjectRef
        content = self.context_preview_bytes(scope, address)
        return {**self.detail(scope, address), "preview": {
            "format": "markdown", "name": "effective-context.md",
            "revision": asdict(ObjectRef.of(content)),
            "text": content.decode("utf-8") if len(content) <= 512 * 1024 else None,
        }}

    def rule_explanation(self, scope: QueryScope, address: str):
        """Targeted non-normative read; never substitute a live provider annotation."""
        result = self.detail(scope, address)
        if result["node"]["kind"] != "rule":
            raise GraphError("Explanation requires an exact Rule occurrence")
        explanation = {"status": "unavailable", "node": None, "detail": None}
        if result["node"]["role"] == "local":
            links = self.links(scope, address, kinds=frozenset(("explains",)))["links"]
            if len(links) > 1:
                raise GraphError("Ambiguous Rule Explanation")
            if links:
                annotation = self.detail(scope, links[0]["target"]["address"])
                explanation = {"status": "stale" if annotation["detail"]["stale"] else "current",
                               "node": annotation["node"], "detail": annotation["detail"]}
            else:
                explanation["status"] = "not-authored"
        return {**result, "explanation": explanation}

    def effective_topic(self, scope: QueryScope, address: str, selector: str):
        """Exact alias or occurrence in effective or directly referenced Topics."""
        result = self.effective_context(scope, address)
        effective = result["effective"]
        candidates = [(t, "effective") for t in effective["topics"]]
        candidates.extend((t, "informational-reference")
                          for ref in effective["references"] for t in ref["topics"])
        matches = [(t, role) for t, role in candidates
                   if selector in (t["node"]["address"], t["node"]["object"], *t["node"]["aliases"])]
        if len(matches) != 1:
            if not matches:
                raise GraphError("Topic not found in effective or direct Reference Context")
            raise GraphError("Ambiguous Topic; choose exact occurrence: "
                             + ", ".join(t["node"]["address"] for t, _ in matches))
        topic, role = matches[0]
        return {k: v for k, v in result.items() if k != "effective"} | {
            "topic": topic, "applicability": role}

    def document(self, scope: QueryScope, address: str):
        """Exact observed content, never a filesystem path or a latest lookup."""
        from .snapshot_engine import ObjectRef
        result = self.detail(scope, address)
        occurrence = OccurrenceId.parse(address)
        content = self._documents.get(occurrence)
        if content is None:
            return {**result, "document": {"status": "unavailable"}}
        ref = ObjectRef.of(content)
        name = "CONTEXT.md" if result["node"]["kind"] == "context" else result["node"]["label"]
        # Bounded inline preview, exact bytes available separately by address.
        try:
            preview = content.decode("utf-8") if len(content) <= 512 * 1024 else None
        except UnicodeDecodeError:
            preview = None
        location = self._document_locations.get(occurrence)
        return {**result, "document": {"status": "available", "revision": asdict(ref),
                                      "carrier": location[0].address if location else None,
                                      "package_path": location[1] if location else None,
                                      "name": name, "text": preview,
                                      "format": "markdown" if name.lower().endswith(".md") else "text"}}

    def observed_package_files(self, scope: QueryScope, carrier_address: str):
        """Exact observed package documents, including relative link closure.

        An unavailable carrier stays unavailable. No live source reads or
        synthetic package reconstruction. Selection bounds are checked for
        both carrier and every physical file occurrence.
        """
        result = self.detail(scope, carrier_address)
        if result["node"]["kind"] != "context":
            raise GraphError("Package files require an exact Context carrier")
        carrier = OccurrenceId.parse(carrier_address)
        return {path: self.document_bytes(scope, occurrence.address)
                for (owner, path), occurrence in sorted(
                    self._package_documents.items(), key=lambda item: item[0][1])
                if owner == carrier}

    def resolve_document_link(self, scope: QueryScope, address: str, href: str):
        """Resolve one URI only inside the exact observed source package.

        No live file access, global alias search, latest fallback or network.
        """
        from .document_links import package_target
        result = self.detail(scope, address)
        source = OccurrenceId.parse(address)
        location = self._document_locations.get(source)
        if location is None:
            return {**result, "resolution": {"status": "unavailable", "target": None}}
        carrier, path = location
        status, target_path, fragment = package_target(path, href)
        target = None
        if status == "resolved-path":
            occurrence = self._package_documents.get((carrier, target_path))
            if occurrence is None:
                status = "not-in-package"
            else:
                target = self.detail(scope, occurrence.address)["node"]
                status = "resolved"
        return {**result, "resolution": {"status": status, "target": target,
                                         "package_path": target_path, "fragment": fragment}}

    def document_bytes(self, scope: QueryScope, address: str):
        self.detail(scope, address)
        content = self._documents.get(OccurrenceId.parse(address))
        if content is None:
            raise GraphError("Exact document bytes are not observed")
        return content

    def links(self, scope: QueryScope, address: str, *, kinds=None):
        """Direct observed relationships, including explicit scope boundaries."""
        result = self.detail(scope, address)
        view = self._view(scope)
        rows = []
        for edge in view.edges(incident=True, kinds=kinds):
            if edge.source.address != address:
                continue
            target = self._graph.select(Selection(scope.loaded)).lookup(edge.target.address)
            if len(target) != 1:
                raise GraphError("Observed relationship target missing")
            v = target[0]
            rows.append({"edge": _edge(edge), "target": _vertex(v, self._details[v.identity]),
                         "in_scope": bool(view.lookup(edge.target.address)),
                         "declaration": json.loads(self._target_declarations[edge.address])
                                        if edge.address in self._target_declarations else None})
        rows.sort(key=lambda row: (row["declaration"]["index"] if row["declaration"] else -1,
                                   row["edge"]["address"]))
        return {**result, "links": rows}

    def search(self, scope: QueryScope, text: str, *, kinds=None, limit=100):
        """Search visible labels, aliases, locators and element text."""
        if type(limit) is not int or limit < 1 or not isinstance(text, str):
            raise GraphError("Invalid search text or limit")
        view = self._view(scope)
        needle = text.strip().casefold()
        matches = []
        for v in view.vertices(kinds=kinds):
            d = self._details[v.identity]
            values = (v.label, v.identity.address, v.identity.object.address,
                      v.identity.object.local_id, v.locator or "", *v.aliases,
                      d.payload.decode("utf-8"))
            if any(needle in value.casefold() for value in values):
                matches.append(_vertex(v, d))
                if len(matches) > limit:
                    break
        return self._response(scope, view, nodes=matches[:limit],
                              truncated=len(matches) > limit)

    def navigate(self, scope: QueryScope, start: str, *, direction: Direction,
                 kinds=None, max_depth=20, max_nodes=1000, max_edges=5000):
        view = self._view(scope)
        walk = view.traverse(OccurrenceId.parse(start), direction=direction,
                             kinds=kinds, max_depth=max_depth,
                             max_nodes=max_nodes, max_edges=max_edges)
        return self._response(
            scope, view, visits=[{"address": v.identity.address, "depth": v.depth,
                                  "via_edge": v.via_edge} for v in walk.visits],
            edges=[_edge(e) for e in walk.edges],
            boundaries=[{"edge": b.edge, "endpoint": b.endpoint.address,
                         "reason": b.reason.value} for b in walk.boundaries],
            truncated=walk.truncated, complete=walk.complete)

    def usages(self, scope: QueryScope, address: str):
        """All occurrences and direct incoming references to an exact logical ID."""
        view = self._view(scope)
        matches = view.occurrences(ObjectId.parse(address))
        ids = {v.identity for v in matches}
        sources = {edge.source for edge in view.edges() if edge.target in ids}
        return self._response(scope, view, nodes=[
            _vertex(v, self._details[v.identity]) for v in view.vertices()
            if v.identity in ids or v.identity in sources])

    def consumers(self, scope: QueryScope, object_address: str):
        """Known direct consumers across exact accepted occurrences of one ID.

        Not transitive impact, global discovery, applicability or compliance.
        The accepted revision is returned for each consumer independently.
        """
        view = self._view(scope)
        identity = ObjectId.parse(object_address)
        matching = {v.identity for v in view.occurrences(identity)}
        return self._response(scope, view,
                              edges=[_edge(e) for e in view.edges(
                                  kinds=frozenset(("parent", "reference")))
                                     if e.target in matching],
                              completeness="declared-observation-only")
