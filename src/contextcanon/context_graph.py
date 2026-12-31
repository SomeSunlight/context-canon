"""Project typed Context observations onto the generic Dependency Core.

No filesystem discovery, package acceptance, network, or GUI state. Current
authoring, effective inheritance and immutable accepted carriers are different
occurrences. A logical ID is never silently resolved to its latest revision.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass, field, replace
from hashlib import sha256
import json
from pathlib import Path
from types import MappingProxyType
from typing import Mapping

from .dependency_core import (
    Availability, Coverage, DependencyGraph, Edge, EdgeBinding, GraphError,
    ObjectId, OccurrenceId, Selection, Vertex,
)
from .model import CompiledNode, CompiledPackage
from .package import compiled_package, package_content_files
from .snapshot_engine import ObjectRef
from .typed_nodes import rule_revision


def _canonical(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def _digest(value) -> str:
    return sha256(_canonical(value)).hexdigest()


def context_id(node_id: str) -> ObjectId:
    return ObjectId("context", "contextcanon", node_id)


def _package_revision(package: CompiledPackage) -> str:
    # Version text is not sufficient for exact package identity.
    return _digest([package.metadata.version, package.normalized_digest,
                    package.package_digest])


def _element_id(kind, item) -> ObjectId:
    return ObjectId(kind, item.origin_node_id, item.id)


def _aliases(*values):
    return tuple(dict.fromkeys(v for v in values if v))


def _slot(*parts):
    # Unambiguous even for author-defined IDs containing punctuation.
    return _canonical(parts).decode("utf-8")


@dataclass(frozen=True)
class Detail:
    role: str
    payload: bytes

    def data(self):
        """Return a fresh copy, never expose mutable graph authority."""
        return json.loads(self.payload)


@dataclass(frozen=True)
class ContextProjection:
    scope: str
    coverage: Coverage
    vertices: tuple[Vertex, ...]
    edges: tuple[Edge, ...]
    details: Mapping[OccurrenceId, Detail]
    current: tuple[OccurrenceId, ...]

    documents: Mapping[OccurrenceId, bytes] = field(default_factory=lambda: MappingProxyType({}))
    target_declarations: Mapping[str, bytes] = field(default_factory=lambda: MappingProxyType({}))
    document_locations: Mapping[OccurrenceId, tuple[OccurrenceId, str]] = field(default_factory=lambda: MappingProxyType({}))
    package_documents: Mapping[tuple[OccurrenceId, str], OccurrenceId] = field(default_factory=lambda: MappingProxyType({}))

    def graph(self) -> DependencyGraph:
        return DependencyGraph(self.vertices, self.edges, (self.coverage,))


class _Builder:
    def __init__(self, scope: str):
        self.scope = scope
        self.vertices = {}
        self.edges = {}
        self.details = {}
        self.current = {}
        self.documents = {}
        self.target_declarations = {}
        self.document_locations = {}
        self.package_documents = {}

    def add(self, identity, label, role, payload, *, slot, revision, owner=None,
            locator=None, aliases=(), availability=Availability.KNOWN):
        occurrence = OccurrenceId(identity, self.scope, slot, revision)
        vertex = Vertex(occurrence, label, availability,
                        owner.object if owner else None, locator, aliases, owner)
        detail = Detail(role, _canonical(payload))
        if occurrence in self.vertices:
            if self.vertices[occurrence] != vertex or self.details[occurrence] != detail:
                raise GraphError(f"Conflicting Context occurrence: {occurrence.address}")
        else:
            self.vertices[occurrence] = vertex
            self.details[occurrence] = detail
        return occurrence

    def document(self, occurrence, metadata, content, *, carrier, path):
        if content is None and metadata is None:
            return
        if content is None or metadata is None or ObjectRef.of(content) != ObjectRef(metadata.sha256, metadata.size):
            raise GraphError("Observed document bytes do not match exact package metadata")
        previous = self.documents.setdefault(occurrence, content)
        if previous != content:
            raise GraphError("Conflicting observed document bytes")
        location = (carrier, path)
        if self.document_locations.setdefault(occurrence, location) != location:
            raise GraphError("Conflicting observed document carrier")

    def package_files(self, carrier, owner, files, origins, contents):
        """Index all exact package content, including non-Topic closure files.

        Prefer an unambiguous existing Resource occurrence. Multiple authored
        identities at one physical package path are not silently collapsed:
        a neutral file occurrence is used for physical document navigation.
        """
        if contents is None:
            return
        existing = {}
        for occurrence, location in self.document_locations.items():
            if location[0] == carrier:
                existing.setdefault(location[1], []).append(occurrence)
        for path, metadata in sorted(files.items()):
            matches = existing.get(path, [])
            if len(matches) == 1:
                occurrence = matches[0]
            else:
                origin = origins.get(path)
                occurrence = self.add(
                    ObjectId("package-file", carrier.object.local_id, path),
                    Path(path).name, "package-file",
                    {"package_path": path, "file": asdict(metadata),
                     "origin": asdict(origin) if origin else None,
                     "carrier": carrier.address},
                    slot=_slot(carrier.object.address, carrier.slot, "package-file"),
                    revision=metadata.sha256, owner=owner,
                    locator=origin.repo_path if origin else path)
                self.document(occurrence, metadata, contents.get(path), carrier=carrier, path=path)
            self.package_documents[carrier, path] = occurrence

    def edge(self, kind, source, target, *, key="", binding=None):
        # Do not include endpoint revisions in the logical edge address.
        identity = _digest([kind, source.object.address, source.slot,
                            target.object.address, target.slot, key])
        edge = Edge(self.scope, identity, kind, source, target, binding)
        previous = self.edges.get(edge.address)
        if previous is not None and previous != edge:
            raise GraphError(f"Conflicting Context edge: {edge.address}")
        self.edges[edge.address] = edge
        return edge.address

    def unknown(self, identity, owner, slot, label, locator=None):
        return self.add(identity, label, "unresolved-navigation",
                        {"reason": "Exact target revision not observed"},
                        slot=slot, revision=None, owner=owner, locator=locator,
                        availability=Availability.UNKNOWN)

    def elements(self, carrier, owner, rules, topics, files, origins, *,
                 role, local_navigation=False, contents=None):
        """Project exported/effective material only; never infer applicability."""
        members = {}
        for rule in rules:
            identity = _element_id("rule", rule)
            item = self.add(identity, rule.title, role, asdict(rule),
                            slot=_slot(carrier.object.address, carrier.slot, role), revision=rule_revision(rule),
                            owner=owner, aliases=_aliases(rule.id,
                                rule.origin_node_name + "#" + rule.id))
            self.edge("contains" if role != "inherited" else "effective",
                      carrier, item)
            members[identity] = item

        for topic in topics:
            identity = _element_id("topic", topic)
            item = self.add(identity, topic.title, role, asdict(topic),
                            slot=_slot(carrier.object.address, carrier.slot, role), revision=_digest(asdict(topic)),
                            owner=owner, aliases=_aliases(topic.id,
                                topic.origin_node_name + "#" + topic.id))
            self.edge("contains" if role != "inherited" else "effective",
                      carrier, item)
            members[identity] = item
            target_counts = Counter()
            for index, target in enumerate(topic.targets):
                if target.kind == "resource":
                    origin = origins.get(target.locator)
                    # Registered IDs are stable. Unregistered paths have only
                    # provisional locator identity, not an invented stable ID.
                    origin_id = origin.node_id if origin else topic.origin_node_id
                    locator = origin.repo_path if origin else target.locator
                    rid = ObjectId("resource" if target.resource_id else "resource-path",
                                   origin_id, target.resource_id or locator)
                    file = files.get(target.locator)
                    revision = file.sha256 if file else None
                    target_occ = self.add(
                        rid, Path(locator).name or locator, "resource",
                        {"registered": target.resource_id is not None,
                         "origin": asdict(origin) if origin else None,
                         "package_path": target.locator,
                         "file": asdict(file) if file else None},
                        slot=_slot(carrier.object.address, carrier.slot, "resource"),
                        revision=revision, owner=owner, locator=locator,
                        aliases=_aliases(target.resource_id, locator),
                        availability=Availability.KNOWN if file else Availability.UNKNOWN)
                else:
                    target_id = (context_id(target.target_node_id) if target.target_node_id
                                 else ObjectId("context-locator", topic.origin_node_id,
                                               target.locator))
                    # Only authored current Topic navigation has a resolved
                    # live target in the same observation. Historical Topic
                    # targets have no recorded exact target revision.
                    target_occ = self.current.get(target_id) if local_navigation else None
                    if target_occ is None:
                        target_occ = self.unknown(
                            target_id, owner, _slot(carrier.object.address, carrier.slot, "navigation", target_id.address,
                                                   target.locator),
                            target.target_node_name or target.locator, target.locator)
                if target.kind == "resource" and contents is not None:
                    self.document(target_occ, file, contents.get(target.locator),
                                  carrier=carrier, path=target.locator)
                relation = "requires" if target.intent == "required" else "optional"
                # Distinct targets are identified independently of authored
                # ordering. Parallel identical endpoint/intent occurrences
                # are a multiset; no artificial identity for indistinguishable
                # duplicates. Registered Resource moves preserve their ID.
                key = (relation, target_occ.object, target_occ.slot)
                duplicate = target_counts[key]
                target_counts[key] += 1
                address = self.edge(relation, item, target_occ, key=str(duplicate))
                self.target_declarations[address] = _canonical({"index": index, **asdict(target)})
        return members

    def package(self, consumer, package, relationship, locator, contents=None):
        identity = context_id(package.metadata.id)
        revision = _package_revision(package)
        carrier = self.add(identity, package.metadata.name, "accepted-" + relationship,
                           {"node": asdict(package.metadata),
                            "normalized_digest": package.normalized_digest,
                            "package_digest": package.package_digest,
                            "imports": [asdict(p) for p in package.imports]},
                           slot=_slot("accepted", consumer.object.local_id, package.metadata.id),
                           revision=revision, owner=consumer, locator=locator,
                           aliases=_aliases(package.metadata.id, package.metadata.name))
        # No historical consumer baseline is invented from its current bytes.
        self.edge(relationship, consumer, carrier,
                  binding=EdgeBinding(None, revision, "exact-context-package"))
        if contents is not None:
            self.document(carrier, next(f for f in package.files if f.path == "CONTEXT.md"),
                          contents.get("CONTEXT.md"), carrier=carrier, path="CONTEXT.md")
        self.elements(carrier, consumer, package.rules, package.topics,
                      {f.path: f for f in package.files},
                      {o.path: o for o in package.resource_origins},
                      role="accepted-" + relationship, contents=contents)
        self.package_files(carrier, consumer, {f.path: f for f in package.files},
                           {o.path: o for o in package.resource_origins}, contents)
        return carrier


def tree_metadata(projection: ContextProjection):
    """Compare against the same project's observed origins, never remote latest."""
    details = projection.details
    current = {o.object: o for o in projection.current}
    local = {o.object: o for o, d in details.items() if d.role == "local"}
    result = {}
    for occurrence, detail in details.items():
        obj = occurrence.object
        status = None
        origin = None
        if obj.kind in ("rule", "topic"):
            label = obj.namespace + "#" + obj.local_id
            if detail.role in ("inherited", "accepted-parent", "accepted-reference"):
                origin = local.get(obj)
                if origin and origin.revision and occurrence.revision:
                    status = "match" if occurrence.revision == origin.revision else "different"
                else:
                    status = "unknown"
        elif obj.kind == "context":
            label = obj.local_id
            if detail.role.startswith("accepted-"):
                origin = current.get(obj)
                if origin:
                    a, b = detail.data(), details[origin].data()
                    same = (a["node"]["version"] == b["node"]["version"] and
                            a["normalized_digest"] == b["normalized_digest"] and
                            a["package_digest"] == b["package_digest"])
                    status = "match" if same else "different"
                else:
                    status = "unknown"
        else:
            continue
        data = detail.data()
        result[occurrence.address] = {"label": label, "comparison": status,
                                      "group": data.get("group"), "origin": data.get("origin_node_name"),
                                      "original": origin.address if origin else None}
    return result


def project_contexts(scope: str, compiled: Mapping[Path, CompiledNode],
                     revisions: Mapping[Path, ObjectRef], *, accepted_contents=None, authorities=None) -> ContextProjection:
    """Build one explicitly loaded repository observation from the typed engine.

    Coverage is the successful declared observation, not the whole repository
    or network. The caller must report unavailable scopes separately.
    """
    if not compiled or set(compiled) != set(revisions):
        raise GraphError("Context projection requires nonempty exact observed Node scope")
    b = _Builder(scope)
    ordered = sorted(compiled.items(), key=lambda pair:
                     pair[0].relative_to(pair[1].parsed.repo_root).as_posix())
    roots = {node.parsed.repo_root for _, node in ordered}
    if len(roots) != 1:
        raise GraphError("One Context projection requires one repository root")
    repo = next(iter(roots))
    current = {}
    for path, node in ordered:
        if path != node.parsed.root or not path.is_relative_to(repo):
            raise GraphError("Observed Node path does not match compiled authority")
        identity = context_id(node.metadata.id)
        if identity in b.current:
            raise GraphError("Duplicate current Context identity in one loaded scope")
        revision = _digest([asdict(revisions[path]), node.normalized_digest,
                            node.package_digest])
        relative = path.relative_to(repo).as_posix()
        occurrence = b.add(identity, node.metadata.name, "current",
                           {"node": asdict(node.metadata), "path": relative,
                            "authority_revision": asdict(revisions[path]),
                            "normalized_digest": node.normalized_digest,
                            "package_digest": node.package_digest,
                            "overview": node.parsed.overview,
                            "state": node.parsed.state, "plan": node.parsed.plan},
                           slot="current", revision=revision, locator=relative,
                           aliases=_aliases(node.metadata.id, node.metadata.name, relative))
        b.current[identity] = occurrence
        current[path] = occurrence

    for path, node in ordered:
        owner = current[path]
        package = compiled_package(node)
        files = {f.path: f for f in package.files}
        origins = {o.path: o for o in package.resource_origins}
        contents = package_content_files(node)
        b.document(owner, files["CONTEXT.md"], contents["CONTEXT.md"], carrier=owner, path="CONTEXT.md")
        local = b.elements(owner, owner, node.local_rules, node.local_topics, files, origins,
                           role="local", local_navigation=True, contents=contents)
        if authorities is not None:
            # Only local occurrences use this owner's numbers. Accepted packages
            # never acquire aliases from another revision of their origin.
            for row in authorities[path].short_ids:
                occurrence = local.get(ObjectId(row.kind, node.metadata.id, row.id))
                if occurrence is not None:
                    vertex = b.vertices[occurrence]
                    b.vertices[occurrence] = replace(vertex, aliases=_aliases(
                        *vertex.aliases, f"#{row.number}", f"{node.metadata.id}#{row.number}"))
            for explanation in authorities[path].explanations:
                rule = local[ObjectId("rule", node.metadata.id, explanation.rule_id)]
                detail = {**asdict(explanation),
                          "current_rule_revision": rule.revision,
                          "rule_address": rule.address,
                          "stale": explanation.rule_revision != rule.revision}
                item = b.add(ObjectId("explanation", node.metadata.id, explanation.rule_id),
                             "Explanation · " + explanation.rule_id, "explanation", detail,
                             slot=_slot(owner.object.address, "explanation"),
                             revision=_digest(detail), owner=owner)
                b.edge("explains", rule, item,
                       binding=EdgeBinding(explanation.rule_revision, item.revision,
                                           "non-normative-explanation"))
        b.elements(owner, owner, node.inherited_rules, node.inherited_topics,
                               files, origins, role="inherited", contents=contents)
        b.package_files(owner, owner, files, origins, contents)
        if (len(node.parsed.parents) != len(node.parent_packages)
                or len(node.parsed.sources) != len(node.source_packages)):
            raise GraphError("Compiled imports lack exact carrier correspondence")
        for ref, parent in zip(node.parsed.parents, node.parent_packages):
            b.package(owner, parent, "parent", ref.locator,
                      (accepted_contents or {}).get((path, parent.metadata.id)))
        for ref, imported in zip(node.parsed.sources, node.source_packages):
            b.package(owner, imported, ref.relationship, ref.locator,
                      (accepted_contents or {}).get((path, imported.metadata.id)))

        # Explicit authored changes are not equivalent to effective Rules.
        for change in node.local_changes:
            rule_id = ObjectId("rule", change.target_node_id, change.target_rule_id)
            change_id = ObjectId("rule-change", node.metadata.id, rule_id.address)
            item = b.add(change_id, change.kind + " " + change.target_rule_id,
                         "local-change", asdict(change), slot="current",
                         revision=_digest(asdict(change)), owner=owner)
            b.edge("contains", owner, item)
            # Relate the action to all exact accepted normative occurrences.
            # A diamond remains multiple observations, not guessed precedence.
            candidates = [v.identity for v in b.vertices.values()
                          if v.owner_occurrence == owner and v.identity.object == rule_id
                          and b.details[v.identity].role == "accepted-parent"]
            if not candidates:
                candidates = [b.unknown(rule_id, owner, _slot("change-target", change_id.address),
                                        change.target_rule_id)]
            for target in candidates:
                b.edge(change.kind, item, target)
        for removal in node.removed_rules:
            identity = ObjectId("rule", removal.origin_node_id, removal.rule_id)
            item = b.add(identity, removal.rule_id, "removed", asdict(removal),
                         slot=_slot("removed", owner.object.local_id, removal.removed_by_node_id),
                         revision=_digest(asdict(removal)), owner=owner,
                         aliases=_aliases(removal.rule_id))
            b.edge("removed", owner, item)

    vertices = tuple(sorted(b.vertices.values(), key=lambda v: v.identity.address))
    edges = tuple(sorted(b.edges.values(), key=lambda e: e.address))
    coverage = Coverage(scope, Availability.KNOWN,
                        _digest([[(v.identity.address, asdict(v)) for v in vertices],
                                 [asdict(e) for e in edges],
                                 [[v.identity.address, b.details[v.identity].payload.hex()]
                                  for v in vertices],
                                 [[o.address, asdict(ObjectRef.of(content))]
                                  for o, content in sorted(b.documents.items(), key=lambda p: p[0].address)],
                                 [[o.address, carrier.address, path] for o, (carrier, path) in
                                  sorted(b.document_locations.items(), key=lambda p: p[0].address)],
                                 [[carrier.address, path, o.address] for (carrier, path), o in
                                  sorted(b.package_documents.items(), key=lambda p: (p[0][0].address, p[0][1]))]]))
    return ContextProjection(scope, coverage, vertices, edges,
                             MappingProxyType(dict(b.details)),
                             tuple(sorted(current.values(), key=lambda o: o.address)),
                             MappingProxyType(dict(b.documents)),
                             MappingProxyType(dict(b.target_declarations)),
                             MappingProxyType(dict(b.document_locations)),
                             MappingProxyType(dict(b.package_documents)))


def observe_workspace(scope, workspace) -> ContextProjection:
    compiled, revisions, packages, authorities = workspace.observe(include_packages=True, include_authorities=True)
    return project_contexts(scope, compiled, revisions, accepted_contents=packages, authorities=authorities)


def current_selection(occurrence: OccurrenceId) -> Selection:
    return Selection(frozenset((occurrence.scope,)),
                     owner_occurrences=frozenset((occurrence,)))
