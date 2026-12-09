"""Generic, deterministic dependency graph over explicitly authorized observations.

No ContextCanon domain types, filesystem discovery, network, policy, acceptance,
or UI state. Graphs and indexes are disposable projections; domain authorities
supply identities, revisions, coverage, relationship meanings and observations.
"""
from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from enum import StrEnum
from heapq import merge
import re
from typing import Iterable
from urllib.parse import quote, unquote

_KIND = re.compile(r"[a-z][a-z0-9-]*")


class GraphError(ValueError):
    pass


def _text(value: str, label: str) -> None:
    if (not isinstance(value, str) or not value or value != value.strip()
            or any(ord(c) < 32 or ord(c) == 127 for c in value)):
        raise GraphError(f"Invalid {label}")


def _kind(value: str) -> None:
    if not isinstance(value, str) or not _KIND.fullmatch(value):
        raise GraphError(f"Invalid graph kind: {value!r}")


def _encode(prefix: str, *parts: str) -> str:
    return prefix + ":" + "/".join(quote(p, safe="") for p in parts)


def _decode(prefix: str, address: str, count: int) -> tuple[str, ...]:
    if not isinstance(address, str) or not address.startswith(prefix + ":"):
        raise GraphError(f"Expected {prefix} address")
    try:
        parts = tuple(unquote(p, errors="strict") for p in address[len(prefix)+1:].split("/"))
    except UnicodeError as exc:
        raise GraphError("Invalid graph address encoding") from exc
    if len(parts) != count or _encode(prefix, *parts) != address:
        raise GraphError("Noncanonical or invalid graph address")
    return parts


@dataclass(frozen=True, order=True)
class ObjectId:
    """Stable logical identity; never a title, physical locator or revision."""
    kind: str
    namespace: str
    local_id: str

    def __post_init__(self):
        _kind(self.kind)
        _text(self.namespace, "object namespace")
        _text(self.local_id, "object ID")

    @property
    def address(self) -> str:
        return _encode("cc", self.kind, self.namespace, self.local_id)

    @classmethod
    def parse(cls, address: str) -> ObjectId:
        return cls(*_decode("cc", address, 3))


@dataclass(frozen=True)
class OccurrenceId:
    """One observable instance of an object in a loaded/declared scope.

    Slot is a stable occurrence discriminator supplied by the domain (e.g.
    authored or an accepted consumer binding), not an inferred precedence.
    A missing revision means unknown, not an implicit latest version.
    """
    object: ObjectId
    scope: str
    slot: str
    revision: str | None

    def __post_init__(self):
        if not isinstance(self.object, ObjectId):
            raise GraphError("Occurrence requires a typed object ID")
        _text(self.scope, "scope ID")
        _text(self.slot, "occurrence slot")
        if self.revision is not None:
            _text(self.revision, "revision")

    @property
    def address(self) -> str:
        return _encode("occ", self.scope, self.slot, self.revision or "", self.object.address)

    @classmethod
    def parse(cls, address: str) -> OccurrenceId:
        scope, slot, revision, identity = _decode("occ", address, 4)
        return cls(ObjectId.parse(identity), scope, slot, revision or None)


class Availability(StrEnum):
    KNOWN = "known"
    UNKNOWN = "unknown"
    UNAVAILABLE = "unavailable"


@dataclass(frozen=True)
class Coverage:
    scope: str
    availability: Availability
    observation: str | None = None
    reason: str | None = None

    def __post_init__(self):
        _text(self.scope, "coverage scope")
        if not isinstance(self.availability, Availability):
            raise GraphError("Explicit coverage availability required")
        if self.observation is not None:
            _text(self.observation, "coverage observation")
        if self.availability != Availability.KNOWN and not self.reason:
            raise GraphError("Incomplete scope coverage needs a reason")


@dataclass(frozen=True)
class Vertex:
    identity: OccurrenceId
    label: str
    availability: Availability = Availability.KNOWN
    owner: ObjectId | None = None
    locator: str | None = None
    aliases: tuple[str, ...] = ()
    owner_occurrence: OccurrenceId | None = None

    def __post_init__(self):
        if not isinstance(self.identity, OccurrenceId):
            raise GraphError("Vertex requires occurrence identity")
        _text(self.label, "vertex label")
        if not isinstance(self.availability, Availability):
            raise GraphError("Explicit vertex availability required")
        if self.availability == Availability.KNOWN and self.identity.revision is None:
            raise GraphError("Known occurrence needs an exact revision")
        if self.owner is not None and not isinstance(self.owner, ObjectId):
            raise GraphError("Invalid owning object identity")
        if self.owner_occurrence is not None and (
                not isinstance(self.owner_occurrence, OccurrenceId)
                or self.owner_occurrence.scope != self.identity.scope
                or self.owner_occurrence.object != self.owner):
            raise GraphError("Invalid exact owner occurrence")
        if self.locator is not None:
            _text(self.locator, "vertex locator")
        if not isinstance(self.aliases, tuple) or len(set(self.aliases)) != len(self.aliases):
            raise GraphError("Aliases must be an immutable unique sequence")
        for alias in self.aliases:
            _text(alias, "alias")


@dataclass(frozen=True)
class EdgeBinding:
    """Independent endpoint baselines for a meaningful relationship.

    These are exact relevant revisions, not necessarily the revisions of the
    current observed endpoints. No implicit acceptance/compliance is inferred.
    """
    source_revision: str | None
    target_revision: str | None
    projection: str | None = None

    def __post_init__(self):
        for value in (self.source_revision, self.target_revision, self.projection):
            if value is not None:
                _text(value, "edge binding field")


@dataclass(frozen=True)
class Edge:
    scope: str
    local_id: str
    kind: str
    source: OccurrenceId
    target: OccurrenceId
    binding: EdgeBinding | None = None

    def __post_init__(self):
        _text(self.scope, "edge scope")
        _text(self.local_id, "edge identity")
        _kind(self.kind)
        if not isinstance(self.source, OccurrenceId) or not isinstance(self.target, OccurrenceId):
            raise GraphError("Edge requires two typed endpoints")
        if self.binding is not None and not isinstance(self.binding, EdgeBinding):
            raise GraphError("Invalid edge binding")

    @property
    def address(self) -> str:
        # Identity is independent of mutable endpoint revisions.
        return _encode("edge", self.scope, self.local_id)


@dataclass(frozen=True)
class Selection:
    """Explicit loaded scopes, optionally restricted to owning objects.

    Selection is independent of kind/text/edge filters. It is not a permission
    grant: callers may only select from the graph's authorized observations.
    """
    scopes: frozenset[str]
    owners: frozenset[ObjectId] | None = None
    owner_occurrences: frozenset[OccurrenceId] | None = None

    def __post_init__(self):
        if not isinstance(self.scopes, frozenset) or not self.scopes:
            raise GraphError("Nonempty explicit scope selection required")
        for scope in self.scopes:
            _text(scope, "selected scope")
        if self.owners is not None and (not isinstance(self.owners, frozenset)
                or any(not isinstance(owner, ObjectId) for owner in self.owners)):
            raise GraphError("Invalid owner selection")
        if self.owner_occurrences is not None and (
                not isinstance(self.owner_occurrences, frozenset)
                or any(not isinstance(o, OccurrenceId) or o.scope not in self.scopes
                       for o in self.owner_occurrences)):
            raise GraphError("Invalid exact owner selection")


class Direction(StrEnum):
    OUTGOING = "outgoing"
    INCOMING = "incoming"
    BOTH = "both"


class BoundaryReason(StrEnum):
    OUTSIDE_SELECTION = "outside-selection"
    UNKNOWN = "unknown"
    UNAVAILABLE = "unavailable"
    DEPTH_LIMIT = "depth-limit"
    NODE_LIMIT = "node-limit"
    EDGE_LIMIT = "edge-limit"


@dataclass(frozen=True)
class Visit:
    identity: OccurrenceId
    depth: int
    via_edge: str | None = None


@dataclass(frozen=True)
class Boundary:
    edge: str | None
    endpoint: OccurrenceId
    reason: BoundaryReason


@dataclass(frozen=True)
class Traversal:
    visits: tuple[Visit, ...]
    edges: tuple[Edge, ...]
    boundaries: tuple[Boundary, ...]
    coverage: tuple[Coverage, ...]
    truncated: bool

    @property
    def complete(self) -> bool:
        return (not self.truncated and not self.boundaries
                and all(c.availability == Availability.KNOWN for c in self.coverage))


@dataclass(frozen=True)
class SearchResult:
    matches: tuple[Vertex, ...]
    coverage: tuple[Coverage, ...]
    truncated: bool


class DependencyGraph:
    """Immutable-by-interface indexed projection, with deterministic iteration."""

    def __init__(self, vertices: Iterable[Vertex], edges: Iterable[Edge],
                 coverage: Iterable[Coverage]):
        self._coverage = {}
        for c in coverage:
            if not isinstance(c, Coverage) or c.scope in self._coverage:
                raise GraphError("Duplicate or invalid scope coverage")
            self._coverage[c.scope] = c
        self._vertices = {}
        for v in vertices:
            if not isinstance(v, Vertex) or v.identity in self._vertices:
                raise GraphError("Duplicate or invalid graph occurrence")
            if v.identity.scope not in self._coverage:
                raise GraphError("Undeclared vertex scope")
            self._vertices[v.identity] = v
        for v in self._vertices.values():
            if v.owner_occurrence is not None and v.owner_occurrence not in self._vertices:
                raise GraphError("Exact owner must be an observed occurrence")
        self._edges = {}
        outgoing, incoming = defaultdict(list), defaultdict(list)
        for e in edges:
            if not isinstance(e, Edge) or e.address in self._edges:
                raise GraphError("Duplicate or invalid edge identity")
            if e.scope not in self._coverage:
                raise GraphError("Undeclared edge scope")
            if e.source not in self._vertices or e.target not in self._vertices:
                raise GraphError("Edge endpoint must be explicitly observed, including unknown placeholders")
            self._edges[e.address] = e
            outgoing[e.source].append(e)
            incoming[e.target].append(e)
        self._out = {v: tuple(sorted(es, key=lambda e: e.address)) for v, es in outgoing.items()}
        self._in = {v: tuple(sorted(es, key=lambda e: e.address)) for v, es in incoming.items()}
        self._ordered = tuple(sorted(self._vertices.values(), key=lambda v: v.identity.address))
        self._ordered_edges = tuple(sorted(self._edges.values(), key=lambda e: e.address))

    def select(self, selection: Selection) -> GraphView:
        if not selection.scopes <= self._coverage.keys():
            raise GraphError("Selection includes undeclared scope")
        if selection.owner_occurrences is not None and not selection.owner_occurrences <= self._vertices.keys():
            raise GraphError("Selection includes unobserved owner occurrence")
        return GraphView(self, selection)


def _limit(value: int, name: str, *, minimum: int = 1):
    if type(value) is not int or value < minimum:
        raise GraphError(f"Invalid {name}")


class GraphView:
    """Scoped query facade; filters never silently enlarge or redefine scope."""

    def __init__(self, graph: DependencyGraph, selection: Selection):
        self._graph = graph
        self.selection = selection
        self.coverage = tuple(graph._coverage[s] for s in sorted(selection.scopes))

    def _inside(self, vertex: Vertex) -> bool:
        return (vertex.identity.scope in self.selection.scopes
                and (self.selection.owners is None or vertex.owner in self.selection.owners
                     or vertex.identity.object in self.selection.owners)
                and (self.selection.owner_occurrences is None
                     or vertex.identity in self.selection.owner_occurrences
                     or vertex.owner_occurrence in self.selection.owner_occurrences))

    def vertices(self, *, kinds: frozenset[str] | None = None) -> tuple[Vertex, ...]:
        return tuple(v for v in self._graph._ordered if self._inside(v)
                     and (kinds is None or v.identity.object.kind in kinds))

    def edges(self, *, kinds: frozenset[str] | None = None,
              incident: bool = False) -> tuple[Edge, ...]:
        result = []
        for e in self._graph._ordered_edges:
            if e.scope not in self.selection.scopes or (kinds is not None and e.kind not in kinds):
                continue
            left = self._inside(self._graph._vertices[e.source])
            right = self._inside(self._graph._vertices[e.target])
            if (left or right) if incident else (left and right):
                result.append(e)
        return tuple(result)

    def occurrences(self, identity: ObjectId) -> tuple[Vertex, ...]:
        return tuple(v for v in self.vertices() if v.identity.object == identity)

    def lookup(self, address_or_alias: str) -> tuple[Vertex, ...]:
        """Exact addresses or exact aliases; ambiguity is returned, never guessed."""
        _text(address_or_alias, "lookup")
        return tuple(v for v in self.vertices()
                     if address_or_alias in (v.identity.address, v.identity.object.address, *v.aliases))

    def search(self, text: str, *, kinds: frozenset[str] | None = None,
               limit: int = 100) -> SearchResult:
        _limit(limit, "search limit")
        if not isinstance(text, str):
            raise GraphError("Search text must be a string")
        needle = text.strip().casefold()
        matches = []
        for v in self.vertices(kinds=kinds):
            values = (v.label, v.identity.object.local_id, v.identity.object.address,
                      v.identity.address, *(v.aliases or ()))
            if any(needle in value.casefold() for value in values):
                matches.append(v)
                if len(matches) > limit:
                    return SearchResult(tuple(matches[:limit]), self.coverage, True)
        return SearchResult(tuple(matches), self.coverage, False)

    def traverse(self, start: OccurrenceId, *, direction: Direction,
                 kinds: frozenset[str] | None = None, max_depth: int = 20,
                 max_nodes: int = 1000, max_edges: int = 5000) -> Traversal:
        """Stable breadth-first traversal, shortest first-discovery evidence.

        Parallel edges are retained. Cycles never enqueue a vertex twice.
        Out-of-selection and unknown/unavailable endpoints stay explicit.
        Limits bound examined edges and enqueued nodes; no claim of completeness
        when any bound or unknown boundary was encountered.
        """
        for value, label, minimum in ((max_depth, "depth", 0), (max_nodes, "nodes", 1),
                                      (max_edges, "edges", 1)):
            _limit(value, label, minimum=minimum)
        if not isinstance(direction, Direction):
            raise GraphError("Explicit traversal direction required")
        graph = self._graph
        origin = graph._vertices.get(start)
        if origin is None or not self._inside(origin):
            raise GraphError("Traversal start is not within selected scope")
        queue = deque([Visit(start, 0)])
        visited = {start}
        visits, traversed, boundaries = [], {}, []
        examined = 0
        truncated = False
        while queue:
            visit = queue.popleft()
            visits.append(visit)
            vertex = graph._vertices[visit.identity]
            if vertex.availability != Availability.KNOWN:
                reason = (BoundaryReason.UNKNOWN if vertex.availability == Availability.UNKNOWN
                          else BoundaryReason.UNAVAILABLE)
                boundaries.append(Boundary(visit.via_edge, vertex.identity, reason))
                continue
            outgoing = graph._out.get(visit.identity, ()) if direction in (Direction.OUTGOING, Direction.BOTH) else ()
            incoming = graph._in.get(visit.identity, ()) if direction in (Direction.INCOMING, Direction.BOTH) else ()
            previous_address = None
            edge_exhausted = False
            for edge in merge(outgoing, incoming, key=lambda e: e.address):
                if edge.address == previous_address:  # self-loop in BOTH
                    continue
                previous_address = edge.address
                endpoint = edge.target if edge.source == visit.identity else edge.source
                if examined >= max_edges:
                    boundaries.append(Boundary(edge.address, endpoint, BoundaryReason.EDGE_LIMIT))
                    truncated = edge_exhausted = True
                    break
                examined += 1
                if kinds is not None and edge.kind not in kinds:
                    continue
                other = graph._vertices[endpoint]
                if edge.scope not in self.selection.scopes or not self._inside(other):
                    boundaries.append(Boundary(edge.address, endpoint, BoundaryReason.OUTSIDE_SELECTION))
                    continue
                traversed[edge.address] = edge
                if endpoint in visited:
                    continue
                if visit.depth >= max_depth:
                    boundaries.append(Boundary(edge.address, endpoint, BoundaryReason.DEPTH_LIMIT))
                    truncated = True
                    continue
                if len(visited) >= max_nodes:
                    boundaries.append(Boundary(edge.address, endpoint, BoundaryReason.NODE_LIMIT))
                    truncated = True
                    continue
                visited.add(endpoint)
                queue.append(Visit(endpoint, visit.depth + 1, edge.address))
            if edge_exhausted:
                # Retain already discovered visits, but don't expand more edges.
                visits.extend(queue)
                break
        return Traversal(tuple(visits), tuple(traversed[k] for k in sorted(traversed)),
                         tuple(boundaries), self.coverage, truncated)
