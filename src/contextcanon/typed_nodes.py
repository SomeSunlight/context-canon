"""Versioned, human-owned typed Node input for the MVR (opt-in I1).

The legacy parser is used only by conversion. The compiler receives ParsedNode
domain objects, not regenerated Markdown. No live activation or file mutation
is performed here.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, fields, is_dataclass, replace
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import json
from hashlib import sha256
from types import UnionType
from typing import Literal, Union, get_args, get_origin, get_type_hints

import yaml

from .model import (
    NodeMetadata, PackageDependency, ParentRef, ParsedNode, Rule, RuleChange,
    SourceRef, Topic, GroupedTopic, TopicTarget,
)
from .package import load_package
from .parser import ContextCanonError, parse_node, _validate_resource_identities
from .snapshot_engine import LocalObjectStore, ObjectRef, capture
from .source_help import semantic_lines, FORMATS, ALIASES

SCHEMA = "contextcanon/node/v1"
NODE_FILE = "CONTEXT.node.yaml"
_DIGEST = re.compile(r"[0-9a-f]{64}")


class TypedNodeError(ContextCanonError):
    pass


class _StrictLoader(yaml.SafeLoader):
    """No aliases, merge keys or duplicate mapping entries."""

    def compose_node(self, parent, index):
        if self.check_event(yaml.AliasEvent):
            raise TypedNodeError("YAML aliases are not allowed in Node authority")
        return super().compose_node(parent, index)

    def construct_mapping(self, node, deep=False):
        result = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if type(key) is not str or key in result or key == "<<":
                raise TypedNodeError(f"Invalid or duplicate YAML key: {key!r}")
            result[key] = self.construct_object(value_node, deep=deep)
        return result


def _decode(kind, value, path):
    """Strict structural decoding of existing domain dataclasses; no coercion."""
    origin, args = get_origin(kind), get_args(kind)
    if origin in (UnionType, Union) and type(None) in args:
        return None if value is None else _decode(
            next(arg for arg in args if arg is not type(None)), value, path)
    if origin is Literal:
        if type(value) is not str or value not in args:
            raise TypedNodeError(f"{path}: expected one of {args!r}")
        return value
    if origin is tuple and len(args) == 2 and args[1] is Ellipsis:
        if type(value) is not list:
            raise TypedNodeError(f"{path}: expected sequence")
        return tuple(_decode(args[0], v, f"{path}[{i}]") for i, v in enumerate(value))
    if kind is Topic and isinstance(value, dict) and "group" in value:
        kind = GroupedTopic
    if is_dataclass(kind):
        if type(value) is not dict:
            raise TypedNodeError(f"{path}: expected mapping")
        hints = get_type_hints(kind)
        keys = {f.name for f in fields(kind)}
        if set(value) != keys:
            raise TypedNodeError(f"{path}: missing {sorted(keys - set(value))}; "
                                 f"unknown {sorted(set(value) - keys)}")
        return kind(**{f.name: _decode(hints[f.name], value[f.name], f"{path}.{f.name}")
                       for f in fields(kind)})
    if kind in (str, int) and type(value) is kind:
        return value
    raise TypedNodeError(f"{path}: expected {kind!r}")


def _plain(value):
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    return value


class _ReadableDumper(yaml.SafeDumper):
    def ignore_aliases(self, data):
        return True


def _string(dumper, value):
    return dumper.represent_scalar("tag:yaml.org,2002:str", value,
                                   style="|" if "\n" in value else None)


_ReadableDumper.add_representer(str, _string)


def rule_revision(rule: Rule) -> str:
    """Exact Rule content identity, shared with observed Rule occurrences."""
    return sha256(json.dumps(asdict(rule), ensure_ascii=False, sort_keys=True,
                             separators=(",", ":")).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class RuleExplanation:
    rule_id: str
    rule_revision: str
    text: str


@dataclass(frozen=True)
class DiscoveryLocation:
    source_id: str
    kind: Literal["local", "git"]
    location: str
    node_path: str
    discovery_ref: str | None = None

    def policy(self):
        return {"kind": self.kind, "location": self.location, "node_path": self.node_path,
                "discovery_ref": self.discovery_ref}

    def validate(self):
        from urllib.parse import urlsplit
        fields = (self.location, self.node_path) + ((self.discovery_ref,) if self.discovery_ref is not None else ())
        if any(not isinstance(v, str) or not v.strip() or v.startswith("-")
               or any(ord(c) < 32 for c in v) for v in fields):
            raise TypedNodeError("Invalid discovery location, Node path or ref")
        path = PurePosixPath(self.node_path)
        if (self.kind not in {"local", "git"} or path.is_absolute() or ".." in path.parts
                or ":" in self.node_path or "\\" in self.node_path or path.as_posix() != self.node_path
                or (self.kind == "local" and self.discovery_ref is not None)):
            raise TypedNodeError("Discovery needs a repository-relative Node path and Git-only ref")
        if self.kind == "git":
            if "::" in self.location:
                raise TypedNodeError("Unsupported Git discovery repository")
            url = urlsplit(self.location)
            if (url.scheme and url.scheme not in {"https", "ssh", "file"}
                    and not PureWindowsPath(self.location).drive
                    and not re.match(r"^[\w.-]+@[\w.-]+:", self.location)):
                raise TypedNodeError("Unsupported Git discovery repository")
            if url.password or url.query or url.fragment or (url.scheme == "https" and url.username):
                raise TypedNodeError("Keep credentials outside authored Git discovery locations")


@dataclass(frozen=True)
class ShortId:
    number: int
    kind: Literal["rule", "topic"]
    id: str


_GENERATED = re.compile(
    r"(?:(?:RULE|TOPIC|ONB)-[a-f0-9]{12}|[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12})",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class NodeAuthority:
    metadata: NodeMetadata
    sources: tuple[SourceRef, ...]
    rules: tuple[Rule, ...]
    topics: tuple[Topic, ...]
    parents: tuple[ParentRef, ...]
    changes: tuple[RuleChange, ...]
    overview: str
    state: str
    plan: str
    # Explicit accepted exact bindings for formerly unpinned local imports.
    # Separate from authored locator/relationship and from current provider.
    accepted_local: tuple[PackageDependency, ...]
    explanations: tuple[RuleExplanation, ...] = ()
    discovery: tuple[DiscoveryLocation, ...] | None = None

    # The owner retains bindings even when the corresponding item is removed.
    short_ids: tuple[ShortId, ...] = ()

    def numbered(self):
        """Allocate only for generated IDs. Never derive an address on read."""
        rows = list(self.short_ids)
        known = {(row.kind, row.id) for row in rows}
        items = [("rule", r.id) for r in self.rules] + [("topic", t.id) for t in self.topics]
        reserved = {identity for _, identity in items}
        number = max((row.number for row in rows), default=0)
        for kind, identity in items:
            if (kind, identity) in known or not _GENERATED.fullmatch(identity):
                continue
            number += 1
            while f"#{number}" in reserved:
                number += 1
            rows.append(ShortId(number, kind, identity))
        return replace(self, short_ids=tuple(rows))

    def parsed(self, node_root: Path, repo_root: Path) -> ParsedNode:
        self.validate()
        return ParsedNode(root=node_root.resolve(), repo_root=repo_root.resolve(),
                          metadata=self.metadata, sources=self.sources,
                          rules=self.rules, topics=self.topics, parents=self.parents,
                          changes=self.changes, overview=self.overview,
                          state=self.state, plan=self.plan)

    def validate(self) -> None:
        def require(condition, message):
            if not condition:
                raise TypedNodeError(message)

        def nonempty(*values):
            return all(isinstance(v, str) and v.strip() for v in values)

        def unique(values, name):
            values = list(values)
            require(len(values) == len(set(values)), f"Duplicate {name}")

        def digest(value):
            return isinstance(value, str) and _DIGEST.fullmatch(value) is not None

        def pin(ref):
            require(digest(ref.normalized_digest) and digest(ref.package_digest),
                    f"Incomplete/invalid exact binding: {ref.id}")

        m = self.metadata
        require(nonempty(m.id, m.name, m.version), "Missing Node identity")
        unique(m.adapters, "adapter")
        existing = {item.id for item in (*self.rules, *self.topics)}
        numbers = set()
        for row in self.short_ids:
            require(type(row.number) is int and row.number > 0 and
                    row.kind in ("rule", "topic") and nonempty(row.id), "Invalid short ID")
            label = f"#{row.number}"
            require(row.number not in numbers and label not in existing,
                    f"Conflicting short ID {label}. Preserve both technical IDs and resolve the branch conflict before continuing.")
            numbers.add(row.number)
        unique(((row.kind, row.id) for row in self.short_ids), "short ID binding")
        require(set(m.adapters) <= {"agents", "goose"}, "Unsupported adapter")
        for item in (*self.rules, *self.topics):
            if isinstance(item, GroupedTopic):
                require(nonempty(item.group) and len(item.group.splitlines()) == 1, "Expected a one-line Topic group")
        imports = (*self.parents, *self.sources)
        unique((ref.id for ref in imports), "import identity")
        if self.discovery is not None:
            unique((row.source_id for row in self.discovery), "typed discovery source")
            pinned = {ref.id for ref in imports if ref.is_pinned}
            for row in self.discovery:
                require(row.source_id in pinned, "Discovery requires an existing exact direct pin")
                row.validate()
        for ref in imports:
            require(nonempty(ref.id, ref.name, ref.version, ref.locator)
                    and ref.id != m.id, "Invalid import identity or self import")
            if isinstance(ref, ParentRef):
                pin(ref)
                continue
            require((ref.normalized_digest is None) == (ref.package_digest is None),
                    f"Incomplete exact pin: {ref.id}")
            if ref.is_pinned:
                pin(ref)
            transport = (ref.transport, ref.transport_ref, ref.node_path)
            if any(v is not None for v in transport):
                require(ref.is_pinned and ref.transport == "git"
                        and nonempty(ref.transport_ref, ref.node_path),
                        f"Invalid transport metadata: {ref.id}")
                p = PurePosixPath(ref.node_path)
                require(not p.is_absolute() and ".." not in p.parts
                        and "\\" not in ref.node_path, "Invalid transport Node path")
            require(ref.why is None or nonempty(ref.why), "Empty import rationale")
        unique((b.id for b in self.accepted_local), "accepted local binding")
        bindings = {b.id: b for b in self.accepted_local}
        local = {r.id: r for r in self.sources if not r.is_pinned}
        require(set(bindings) == set(local), "Missing or extra accepted local binding")
        for identity, ref in local.items():
            b = bindings[identity]
            pin(b)
            require(b.version == ref.version and b.relationship == ref.relationship
                    and nonempty(b.name), f"Local accepted binding mismatch: {identity}")

        unique((r.id for r in self.rules), "Rule ID")
        unique((t.id for t in self.topics), "Topic ID")
        unique((e.rule_id for e in self.explanations), "Rule Explanation")
        for explanation in self.explanations:
            require(explanation.rule_id in {r.id for r in self.rules}
                    and digest(explanation.rule_revision) and nonempty(explanation.text),
                    "Invalid local Rule Explanation")
        for obj in (*self.rules, *self.topics):
            require((obj.origin_node_id, obj.origin_node_name) == (m.id, m.name),
                    f"Local element has foreign origin: {obj.id}")
        for rule in self.rules:
            require(nonempty(rule.id, rule.title, rule.statement, rule.why, rule.group)
                    and not rule.modifications, f"Invalid local Rule: {rule.id}")
        for topic in self.topics:
            require(nonempty(topic.id, topic.title, topic.condition) and bool(topic.targets),
                    f"Invalid Topic: {topic.id}")
            for target in topic.targets:
                require(nonempty(target.locator), "Missing Topic locator")
                require(target.target_node_id is None and target.target_node_name is None,
                        "Authored targets may not claim resolved Node identity")
                if target.kind == "context-node":
                    require(target.resource_id is None and target.why is None,
                            "Context Node target carries Resource-only fields")
                else:
                    require(target.resource_id is None or nonempty(target.resource_id),
                            "Invalid Resource ID")
                    require(target.why is None or nonempty(target.why), "Empty Resource rationale")
        _validate_resource_identities(self.topics, Path(NODE_FILE))
        unique(((c.target_node_id, c.target_rule_id) for c in self.changes), "Change target")
        for change in self.changes:
            require(nonempty(change.target_node_id, change.target_node_name,
                             change.target_rule_id, change.why), "Invalid Change")
            require((change.kind == "remove" and change.statement is None)
                    or (change.kind == "override" and nonempty(change.statement)),
                    "Invalid Change statement")

    def encode(self) -> bytes:
        self.validate()
        payload = _plain(asdict(self))
        if self.discovery is None:
            del payload["discovery"]  # Pre-migration authority retains exact original bytes.
        if not self.short_ids:
            del payload["short_ids"]
        if not self.explanations:
            del payload["explanations"]  # Preserve existing empty-schema authority bytes.
        return yaml.dump({"schema": SCHEMA, **payload},
                         Dumper=_ReadableDumper, sort_keys=False,
                         allow_unicode=True, width=100).encode("utf-8")

    @classmethod
    def decode(cls, content: bytes) -> NodeAuthority:
        try:
            raw = yaml.load(content.decode("utf-8"), Loader=_StrictLoader)
            from .schema_compatibility import require_schema
            require_schema(raw, (SCHEMA,), TypedNodeError)
            del raw["schema"]
            raw.setdefault("short_ids", [])
            raw.setdefault("explanations", [])
            raw.setdefault("discovery", None)
            result = _decode(cls, raw, "node")
            result.validate()
            return result
        except (yaml.YAMLError, UnicodeError, RecursionError) as exc:
            raise TypedNodeError(f"Invalid Node YAML: {exc}") from exc


@dataclass(frozen=True)
class Conversion:
    authority: NodeAuthority
    original: ObjectRef
    warnings: tuple[str, ...]


def convert_legacy(node_root: Path, repo_root: Path, store: LocalObjectStore) -> Conversion:
    """Read legacy source once; seal its exact bytes for recovery, never alter it."""
    source = node_root / "CONTEXT.src.md"
    raw = source.read_bytes()
    # Match legacy read_text newline behavior without losing the original bytes.
    text = raw.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    parsed = parse_node(node_root, repo_root, source_text=text)
    local = [r for r in parsed.sources if not r.is_pinned]
    bindings = []
    if local:
        published = load_package(node_root)
        if published.metadata.id != parsed.metadata.id:
            raise TypedNodeError("Published Node identity differs from authored identity")
        for ref in local:
            matches = [b for b in published.sources
                       if b.id == ref.id and b.version == ref.version
                       and b.relationship == ref.relationship]
            if len(matches) != 1:
                raise TypedNodeError(f"Cannot recover exact accepted local binding: {ref.id}")
            bindings.append(matches[0])
    node = NodeAuthority(parsed.metadata, parsed.sources, parsed.rules, parsed.topics,
                         parsed.parents, parsed.changes, parsed.overview, parsed.state,
                         parsed.plan, tuple(bindings))
    node.validate()
    # The old parser ignores non-semantic source presentation. Do not claim a
    # lossless presentation conversion: retain all original bytes and explicitly
    # report ignored sections/preamble for later review/compatibility projection.
    warnings = ["Original source presentation and comments retained in sealed evidence, "
                "not all represented as editable typed fields."]
    known = set(FORMATS) | set(ALIASES) | {"Parent", "Parent Context Node"}
    for line in semantic_lines(text):
        if line.startswith("## ") and line[3:].strip() not in known:
            warnings.append("Unrepresented legacy section: " + line[3:].strip())
    if source.read_bytes() != raw:
        raise TypedNodeError("Legacy source changed during conversion")
    return Conversion(node, capture(store, {"CONTEXT.src.md": raw}), tuple(warnings))
