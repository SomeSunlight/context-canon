from __future__ import annotations

import re
from dataclasses import replace
from pathlib import Path, PurePosixPath

from .model import NodeMetadata, ParentRef, ParsedNode, RelationshipKind, Rule, RuleChange, SourceRef, Topic, TopicTarget
from .links import markdown_target_locator
from .source_help import explain_source_error, semantic_lines

NODE_COMMENT_RE = re.compile(r'<!--\s*ctx:node\s+(?P<attrs>.*?)\s*-->')
RULE_COMMENT_RE = re.compile(r'<!--\s*ctx:rule\s+(?P<attrs>.*?)\s*-->')
TOPIC_COMMENT_RE = re.compile(r'<!--\s*ctx:topic\s+(?P<attrs>.*?)\s*-->')
RESOURCE_COMMENT_RE = re.compile(r'<!--\s*ctx:resource\s+(?P<attrs>.*?)\s*-->')
SOURCE_COMMENT_RE = re.compile(r'<!--\s*ctx:source\s+(?P<attrs>.*?)\s*-->')
PARENT_COMMENT_RE = re.compile(r'<!--\s*ctx:parent\s+(?P<attrs>.*?)\s*-->')
CHANGE_COMMENT_RE = re.compile(r'<!--\s*ctx:change\s+(?P<attrs>.*?)\s*-->')
ATTR_RE = re.compile(r'([A-Za-z_][A-Za-z0-9_-]*)="([^"]*)"')
DIGEST_RE = re.compile(r'^[0-9a-f]{64}$')
SOURCE_RE = re.compile(
    r'^- \[(?P<name>[^]]+)\]\((?P<path>.+)\)\s+—\s+`(?P<version>[^`]+)`'
    r'(?:\s+—\s+`relationship=(?P<relationship>[^`]+)`)?\s*$'
)
RULE_RE = re.compile(r'^- \*\*(?P<title>.+?):\*\*\s+(?P<statement>.+?)\s*$')
CHANGE_TARGET_RE = re.compile(r'^- `(?P<source>.+?) / (?P<rule_id>[^`]+)`(?:\s+—\s+.*)?\s*$')
TARGET_RE = re.compile(r'^- (?P<label>Resource|Context Node):\s+`(?P<path>[^`]+)`\s*$')
RESOURCE_LINE_RE = re.compile(
    r'^(?P<indent>[ \t]*)- Resource:\s+`(?P<locator>[^`]+)`\s*$'
)


class ContextCanonError(ValueError):
    pass


def _attrs(text: str) -> dict[str, str]:
    return dict(ATTR_RE.findall(text))


def _find_ctx_attrs(lines: list[str], regex: re.Pattern[str], start: int = 0, end: int | None = None) -> dict[str, str] | None:
    end = len(lines) if end is None else end
    for line in lines[start:end]:
        match = regex.search(line)
        if match:
            return _attrs(match.group("attrs"))
    return None


def find_repo_root(node_root: Path) -> Path:
    current = node_root.resolve()
    for candidate in (current, *current.parents):
        if (candidate / ".git").exists():
            return candidate
    return current


def _section_range(
    sections: dict[str, tuple[int, int]],
    source_path: Path,
    canonical: str,
    legacy: str | None = None,
) -> tuple[int, int] | None:
    names = (canonical,) if legacy is None else (canonical, legacy)
    present = [(name, sections[name]) for name in names if name in sections]
    if len(present) > 1:
        joined = " and ".join(f"## {name}" for name, _ in present)
        raise ContextCanonError(
            f"{source_path}: ambiguous duplicate section aliases ({joined}); keep only ## {canonical}"
        )
    return present[0][1] if present else None


def require_legacy_authority(node_root: Path, *, inspect_projection=False) -> None:
    """Do not treat an active typed Node or generated compatibility view as authority."""
    root = node_root.resolve()
    typed = root / "CONTEXT.node.yaml"
    legacy = root / "CONTEXT.src.md"
    marked = False
    if legacy.is_file():
        with legacy.open("rb") as stream:
            marked = stream.read(128).startswith(b"<!-- contextcanon:generated-legacy-source -->")
    if inspect_projection:
        if not marked:
            raise ContextCanonError("Explicit projection inspection requires a generated legacy source")
    elif typed.exists() or typed.is_symlink() or marked:
        raise ContextCanonError(
            f"Typed Context authority at {root}; legacy authoring/build is disabled. "
            "Use the explicit typed workspace commands."
        )


def parse_node(
    node_root: Path,
    repo_root: Path | None = None,
    *,
    source_text: str | None = None,
    inspect_projection: bool = False,
) -> ParsedNode:
    if inspect_projection and source_text is not None:
        raise ContextCanonError("Projection inspection cannot override source bytes")
    require_legacy_authority(node_root, inspect_projection=inspect_projection)
    try:
        return _parse_node(node_root, repo_root, source_text=source_text)
    except ContextCanonError as exc:
        path = node_root.resolve() / "CONTEXT.src.md"
        if not path.is_file():
            raise
        text = source_text if source_text is not None else path.read_text(encoding="utf-8-sig")
        raise ContextCanonError(explain_source_error(str(exc), path, text)) from exc


def _parse_node(
    node_root: Path,
    repo_root: Path | None = None,
    *,
    source_text: str | None = None,
) -> ParsedNode:
    node_root = node_root.resolve()
    source_path = node_root / "CONTEXT.src.md"
    if not source_path.is_file():
        raise ContextCanonError(f"Not a Context Node root: {node_root} (missing CONTEXT.src.md)")

    repo_root = (repo_root or find_repo_root(node_root)).resolve()
    text = source_text if source_text is not None else source_path.read_text(encoding="utf-8")
    lines = semantic_lines(text)

    node_attrs = _find_ctx_attrs(lines, NODE_COMMENT_RE)
    if sum(bool(NODE_COMMENT_RE.search(line)) for line in lines) > 1:
        raise ContextCanonError(f"{source_path}: duplicate ctx:node metadata; keep one Node header")
    if not node_attrs or not all(node_attrs.get(key) for key in ("id", "name", "version")):
        raise ContextCanonError(f"{source_path}: missing compiler-managed ctx:node id/name/version metadata")
    name = node_attrs["name"].strip()
    adapters = tuple(filter(None, (part.strip() for part in node_attrs.get("adapters", "").split(","))))
    metadata = NodeMetadata(node_attrs["id"], name, node_attrs["version"], adapters)

    sections = _section_ranges(lines, source_path)
    overview = _parse_overview(lines, _section_range(sections, source_path, "Local Overview", "Overview"))
    state = _parse_overview(lines, _section_range(sections, source_path, "Local State", "State"))
    plan = _parse_overview(lines, _section_range(sections, source_path, "Local Plan", "Plan"))
    parents = _parse_parents(lines, _section_range(sections, source_path, "Parent Context Node", "Parent"), source_path)
    for parent in parents:
        if parent.id == metadata.id:
            raise ContextCanonError(f"{source_path}: Parent cannot be the Node itself")
    _ensure_unique([parent.id for parent in parents], f"{source_path}: duplicate Parent Node ID")
    sources = _parse_sources(
        lines,
        _section_range(sections, source_path, "Context Imports", "Sources"),
        source_path,
    )
    rules = _parse_rules(lines, _section_range(sections, source_path, "Local Rules", "Rules"), source_path, metadata)
    topics = _parse_topics(lines, _section_range(sections, source_path, "Local Topics", "Topics"), source_path, metadata)
    _validate_resource_identities(topics, source_path)
    changes = _parse_changes(lines, sections.get("Changes"), source_path)

    _ensure_unique([rule.id for rule in rules], f"{source_path}: duplicate Rule ID")
    _ensure_unique([topic.id for topic in topics], f"{source_path}: duplicate Topic ID")
    _ensure_unique(
        [f"{change.target_node_id}#{change.target_rule_id}" for change in changes],
        f"{source_path}: duplicate Change target",
    )
    return ParsedNode(
        root=node_root,
        repo_root=repo_root,
        metadata=metadata,
        sources=tuple(sources),
        rules=tuple(rules),
        topics=tuple(topics),
        parents=tuple(parents),
        changes=tuple(changes),
        overview=overview,
        state=state,
        plan=plan,
    )


def _section_ranges(lines: list[str], source_path: Path | None = None) -> dict[str, tuple[int, int]]:
    starts: list[tuple[str, int]] = []
    for i, line in enumerate(lines):
        if line.startswith("## "):
            starts.append((line[3:].strip(), i + 1))
    result: dict[str, tuple[int, int]] = {}
    for idx, (name, start) in enumerate(starts):
        if name in result:
            raise ContextCanonError(f"{source_path}:{start}: duplicate section ## {name}; keep a single section")
        end = starts[idx + 1][1] - 1 if idx + 1 < len(starts) else len(lines)
        result[name] = (start, end)
    return result


def _parse_overview(lines: list[str], section: tuple[int, int] | None) -> str:
    if not section:
        return ""
    start, end = section
    body = list(lines[start:end])
    while body and not body[0].strip():
        body.pop(0)
    while body and not body[-1].strip():
        body.pop()
    return "\n".join(body)


def _parse_parents(lines: list[str], section: tuple[int, int] | None, source_path: Path) -> list[ParentRef]:
    if not section:
        return []
    start, end = section
    entries: list[tuple[int, re.Match[str]]] = []
    for i in range(start, end):
        match = SOURCE_RE.match(lines[i])
        if match:
            entries.append((i, match))
    if not entries:
        raise ContextCanonError(f"{source_path}: Parent section must contain at least one Parent entry")

    result: list[ParentRef] = []
    for index, (i, match) in enumerate(entries):
        if match.group("relationship") not in {None, "parent"}:
            raise ContextCanonError(f"{source_path}:{i+1}: a legacy Parent entry cannot declare relationship=reference; use Context Imports for explicit reclassification")
        block_end = entries[index + 1][0] if index + 1 < len(entries) else end
        attrs = _find_ctx_attrs(lines, PARENT_COMMENT_RE, i + 1, block_end)
        if not attrs or not attrs.get("id") or not attrs.get("version"):
            raise ContextCanonError(f"{source_path}:{i+1}: Parent needs ctx:parent id/version metadata")
        if attrs["version"] != match.group("version"):
            raise ContextCanonError(f"{source_path}:{i+1}: Parent display version and ctx:parent version differ")

        normalized_digest = attrs.get("normalized-digest")
        package_digest = attrs.get("package-digest")
        if not normalized_digest or not package_digest:
            raise ContextCanonError(
                f"{source_path}:{i+1}: Parent must pin both normalized-digest and package-digest"
            )
        if not DIGEST_RE.fullmatch(normalized_digest):
            raise ContextCanonError(f"{source_path}:{i+1}: invalid Parent normalized-digest")
        if not DIGEST_RE.fullmatch(package_digest):
            raise ContextCanonError(f"{source_path}:{i+1}: invalid Parent package-digest")
        if {"transport", "ref", "node-path"}.intersection(attrs):
            raise ContextCanonError(
                f"{source_path}:{i+1}: Parent transport metadata is not supported yet; the locator is candidate-discovery metadata only"
            )
        result.append(
            ParentRef(
                id=attrs["id"],
                name=match.group("name"),
                version=attrs["version"],
                locator=markdown_target_locator(match.group("path")),
                normalized_digest=normalized_digest,
                package_digest=package_digest,
            )
        )
    return sorted(result, key=lambda parent: (parent.id, parent.version, parent.normalized_digest, parent.package_digest))

def _parse_sources(lines: list[str], section: tuple[int, int] | None, source_path: Path) -> list[SourceRef]:
    if not section:
        return []
    start, end = section
    result: list[SourceRef] = []
    i = start
    while i < end:
        match = SOURCE_RE.match(lines[i])
        if not match:
            if lines[i].lstrip().startswith("- "):
                raise ContextCanonError(f"{source_path}:{i+1}: unsupported Context import line: {lines[i].strip()}")
            i += 1
            continue
        raw_relationship = match.group("relationship")
        if raw_relationship is not None and raw_relationship not in {"parent", "reference"}:
            raise ContextCanonError(
                f"{source_path}:{i+1}: invalid Context import relationship {raw_relationship!r}; "
                "expected 'parent' or 'reference'"
            )

        attrs = _find_ctx_attrs(lines, SOURCE_COMMENT_RE, i + 1, min(i + 5, end))
        if not attrs or not attrs.get("id") or not attrs.get("version"):
            raise ContextCanonError(f"{source_path}:{i+1}: Source needs ctx:source id/version metadata")
        if attrs["version"] != match.group("version"):
            raise ContextCanonError(f"{source_path}:{i+1}: Source display version and ctx:source version differ")

        has_normalized = "normalized-digest" in attrs
        has_package = "package-digest" in attrs
        if has_normalized != has_package:
            raise ContextCanonError(
                f"{source_path}:{i+1}: immutable Source needs both normalized-digest and package-digest"
            )
        normalized_digest = attrs.get("normalized-digest")
        package_digest = attrs.get("package-digest")
        if has_normalized:
            if not DIGEST_RE.fullmatch(normalized_digest or ""):
                raise ContextCanonError(f"{source_path}:{i+1}: invalid Source normalized-digest")
            if not DIGEST_RE.fullmatch(package_digest or ""):
                raise ContextCanonError(f"{source_path}:{i+1}: invalid Source package-digest")

        transport_keys = {"transport", "ref", "node-path"}
        present_transport_keys = transport_keys.intersection(attrs)
        if present_transport_keys and present_transport_keys != transport_keys:
            missing = ", ".join(sorted(transport_keys - present_transport_keys))
            raise ContextCanonError(
                f"{source_path}:{i+1}: Source transport metadata is incomplete; missing {missing}"
            )

        transport = attrs.get("transport")
        transport_ref = attrs.get("ref")
        node_path = attrs.get("node-path")
        if transport is not None:
            if not has_normalized:
                raise ContextCanonError(
                    f"{source_path}:{i+1}: transported Source must pin normalized-digest and package-digest"
                )
            if transport != "git":
                raise ContextCanonError(f"{source_path}:{i+1}: unsupported Source transport: {transport}")
            if not transport_ref:
                raise ContextCanonError(f"{source_path}:{i+1}: Git Source ref must not be empty")
            _validate_node_path(node_path or "", source_path, i + 1)

        block_end = i + 1
        while block_end < end and SOURCE_RE.match(lines[block_end]) is None:
            block_end += 1
        why = None
        for detail_index, detail in enumerate(lines[i + 1 : block_end], i + 1):
            stripped = detail.strip()
            if stripped.startswith("Why:"):
                if not detail[:1].isspace() or why is not None or not stripped[4:].strip():
                    raise ContextCanonError(f"{source_path}:{detail_index+1}: Context import Why: must be indented, non-empty and appear once")
                why = stripped[4:].strip()

        relationship: RelationshipKind = raw_relationship or "parent"  # type: ignore[assignment]
        result.append(
            SourceRef(
                attrs["id"],
                match.group("name"),
                attrs["version"],
                markdown_target_locator(match.group("path")),
                normalized_digest,
                package_digest,
                transport,
                transport_ref,
                node_path,
                why,
                relationship,
            )
        )
        i += 1
    return result


def _validate_node_path(value: str, source_path: Path, line_number: int) -> None:
    if not value or "\\" in value:
        raise ContextCanonError(f"{source_path}:{line_number}: invalid Git Source node-path")
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts:
        raise ContextCanonError(f"{source_path}:{line_number}: invalid Git Source node-path: {value}")


def _parse_rules(lines: list[str], section: tuple[int, int] | None, source_path: Path, metadata: NodeMetadata) -> list[Rule]:
    if not section:
        return []
    start, end = section
    result: list[Rule] = []
    group = "Rules"
    i = start
    while i < end:
        line = lines[i]
        if line.startswith("### "):
            group = line[4:].strip()
            i += 1
            continue
        match = RULE_RE.match(line)
        if not match:
            if line.strip() and not line.strip().startswith("<!--"):
                raise ContextCanonError(f"{source_path}:{i+1}: unsupported Rule line: {line.strip()}")
            i += 1
            continue
        block_end = i + 1
        while block_end < end and not lines[block_end].startswith("- ") and not lines[block_end].startswith("### "):
            block_end += 1
        why = None
        attrs = None
        for detail_index, detail in enumerate(lines[i + 1:block_end], i + 1):
            stripped = detail.strip()
            if not stripped:
                continue
            if stripped.startswith("Why:"):
                if not detail[:1].isspace() or why is not None:
                    raise ContextCanonError(f"{source_path}:{detail_index+1}: Rule needs exactly one indented Why: rationale")
                why = stripped[4:].strip()
                continue
            comment = RULE_COMMENT_RE.search(detail)
            if comment:
                if attrs is not None:
                    raise ContextCanonError(f"{source_path}:{detail_index+1}: duplicate ctx:rule metadata")
                attrs = _attrs(comment.group("attrs"))
                continue
            if not stripped.startswith("<!--"):
                raise ContextCanonError(f"{source_path}:{detail_index+1}: unsupported Rule detail: {stripped}")
        if not why:
            raise ContextCanonError(f"{source_path}:{i+1}: Rule needs an indented Why: rationale")
        if not attrs or not attrs.get("id"):
            raise ContextCanonError(f"{source_path}:{i+1}: Rule needs compiler-managed ctx:rule ID")
        result.append(Rule(attrs["id"], match.group("title").strip(), match.group("statement").strip(), why, group, metadata.id, metadata.name))
        i = block_end
    return result


def _parse_changes(lines: list[str], section: tuple[int, int] | None, source_path: Path) -> list[RuleChange]:
    if not section:
        return []
    start, end = section
    result: list[RuleChange] = []
    kind: str | None = None
    i = start
    while i < end:
        line = lines[i]
        stripped_line = line.strip()
        if not stripped_line or stripped_line.startswith("<!--"):
            i += 1
            continue
        if line.startswith("### "):
            heading = line[4:].strip()
            if heading not in {"Remove", "Override"}:
                raise ContextCanonError(f"{source_path}:{i+1}: unsupported Changes heading: {heading}")
            kind = heading.lower()
            i += 1
            continue

        match = CHANGE_TARGET_RE.match(line)
        if not match:
            raise ContextCanonError(f"{source_path}:{i+1}: unsupported Changes line: {stripped_line}")
        if kind is None:
            raise ContextCanonError(f"{source_path}:{i+1}: Change appears before ### Remove or ### Override")

        block_end = i + 1
        while block_end < end and not lines[block_end].startswith("- `") and not lines[block_end].startswith("### "):
            block_end += 1

        why = None
        statement = None
        attrs = None
        for detail in lines[i + 1:block_end]:
            stripped = detail.strip()
            if not stripped:
                continue
            if stripped.startswith("Why:"):
                why = stripped[4:].strip()
                continue
            if stripped.startswith("New rule:"):
                statement = stripped[len("New rule:"):].strip()
                continue
            comment = CHANGE_COMMENT_RE.search(detail)
            if comment:
                attrs = _attrs(comment.group("attrs"))
                continue
            if stripped.startswith("<!--"):
                continue
            raise ContextCanonError(f"{source_path}:{i+1}: unsupported Change detail: {stripped}")

        if not why:
            raise ContextCanonError(f"{source_path}:{i+1}: Change needs an indented Why: rationale")
        if not attrs or not attrs.get("op") or not attrs.get("source-id") or not attrs.get("rule-id"):
            raise ContextCanonError(
                f"{source_path}:{i+1}: Change needs ctx:change op/source-id/rule-id metadata"
            )
        if attrs["op"] != kind:
            raise ContextCanonError(f"{source_path}:{i+1}: Change heading and ctx:change op differ")
        if attrs["rule-id"] != match.group("rule_id"):
            raise ContextCanonError(f"{source_path}:{i+1}: visible Rule ID and ctx:change rule-id differ")
        if kind == "override" and not statement:
            raise ContextCanonError(f"{source_path}:{i+1}: Override needs an indented New rule: statement")
        if kind == "remove" and statement:
            raise ContextCanonError(f"{source_path}:{i+1}: Remove must not define New rule:")

        result.append(
            RuleChange(
                kind=kind,  # type: ignore[arg-type]
                target_node_id=attrs["source-id"],
                target_node_name=match.group("source").strip(),
                target_rule_id=attrs["rule-id"],
                statement=statement,
                why=why,
            )
        )
        i = block_end
    return result


def _parse_topics(lines: list[str], section: tuple[int, int] | None, source_path: Path, metadata: NodeMetadata) -> list[Topic]:
    if not section:
        return []
    start, end = section
    topic_starts = [i for i in range(start, end) if lines[i].startswith("### ")]
    first_topic = topic_starts[0] if topic_starts else end
    for i in range(start, first_topic):
        if lines[i].strip() and not lines[i].strip().startswith("<!--"):
            raise ContextCanonError(f"{source_path}:{i+1}: Topic must start with ### Title")
    result: list[Topic] = []
    for index, topic_start in enumerate(topic_starts):
        topic_end = topic_starts[index + 1] if index + 1 < len(topic_starts) else end
        title = lines[topic_start][4:].strip()
        if not title:
            raise ContextCanonError(f"{source_path}:{topic_start+1}: Topic needs a title after ###")
        block = lines[topic_start + 1:topic_end]
        attrs = _find_ctx_attrs(block, TOPIC_COMMENT_RE)
        if sum(bool(TOPIC_COMMENT_RE.search(line)) for line in block) > 1:
            raise ContextCanonError(f"{source_path}:{topic_start+1}: duplicate ctx:topic metadata; keep one Topic ID")
        if not attrs or not attrs.get("id"):
            raise ContextCanonError(f"{source_path}:{topic_start+1}: Topic needs compiler-managed ctx:topic ID")

        condition_lines: list[str] = []
        targets: list[TopicTarget] = []
        intent = None
        resource_target_index = None
        for offset, raw in enumerate(block):
            line_number = topic_start + offset + 2
            stripped = raw.strip()
            if not stripped or stripped.startswith("<!--"):
                continue
            if stripped == "Required:":
                intent = "required"
                resource_target_index = None
                continue
            if stripped == "Optional:":
                intent = "optional"
                resource_target_index = None
                continue
            if stripped.startswith("Why:"):
                if resource_target_index is None or not raw[:1].isspace():
                    raise ContextCanonError(f"{source_path}:{line_number}: Why: must be indented below a Resource target")
                why = stripped[len("Why:"):].strip()
                if not why:
                    raise ContextCanonError(f"{source_path}:{line_number}: Resource Why: must not be empty")
                target = targets[resource_target_index]
                if target.why is not None:
                    raise ContextCanonError(f"{source_path}:{line_number}: duplicate Resource Why:")
                targets[resource_target_index] = replace(target, why=why)
                continue
            resource_match = RESOURCE_LINE_RE.match(stripped)
            target_match = resource_match or TARGET_RE.match(stripped)
            if target_match:
                if intent is None:
                    raise ContextCanonError(f"{source_path}:{line_number}: Topic target appears before Required:/Optional:")
                kind = "resource" if resource_match else "context-node"
                resource_id = None
                if kind == "resource":
                    for following in block[offset + 1:]:
                        following_stripped = following.strip()
                        if not following_stripped:
                            continue
                        if following[:1].isspace() and following_stripped.startswith("Why:"):
                            continue
                        comment = RESOURCE_COMMENT_RE.search(following)
                        if comment:
                            resource_attrs = _attrs(comment.group("attrs"))
                            resource_id = resource_attrs.get("id")
                            if not resource_id:
                                raise ContextCanonError(
                                    f"{source_path}:{topic_start+offset+2}: ctx:resource needs a stable id"
                                )
                        break
                targets.append(
                    TopicTarget(
                        kind=kind,
                        locator=target_match.group("locator" if resource_match else "path"),
                        intent=intent,
                        resource_id=resource_id,
                    )
                )
                resource_target_index = len(targets) - 1 if kind == "resource" else None
                continue
            if intent is None and not stripped.startswith(("- Resource:", "- Context Node:")):
                condition_lines.append(stripped)
            else:
                raise ContextCanonError(f"{source_path}:{line_number}: unsupported Topic line: {stripped}")
        if not condition_lines:
            raise ContextCanonError(f"{source_path}:{topic_start+1}: Topic needs a condition")
        if not targets:
            raise ContextCanonError(f"{source_path}:{topic_start+1}: Topic needs at least one target")
        result.append(Topic(attrs["id"], title, " ".join(condition_lines), tuple(targets), metadata.id, metadata.name))
    return result


def _validate_resource_identities(topics: list[Topic], source_path: Path) -> None:
    by_id: dict[str, str] = {}
    by_locator: dict[str, str] = {}
    for topic in topics:
        for target in topic.targets:
            if target.kind != "resource" or target.resource_id is None:
                continue
            previous_locator = by_id.get(target.resource_id)
            if previous_locator is not None and previous_locator != target.locator:
                raise ContextCanonError(
                    f"{source_path}: Resource ID {target.resource_id} is attached to both "
                    f"{previous_locator!r} and {target.locator!r}"
                )
            previous_id = by_locator.get(target.locator)
            if previous_id is not None and previous_id != target.resource_id:
                raise ContextCanonError(
                    f"{source_path}: Resource {target.locator!r} has multiple stable IDs "
                    f"({previous_id} and {target.resource_id})"
                )
            by_id[target.resource_id] = target.locator
            by_locator[target.locator] = target.resource_id

def _ensure_unique(values: list[str], prefix: str) -> None:
    seen: set[str] = set()
    for value in values:
        if value in seen:
            raise ContextCanonError(f"{prefix}: {value}")
        seen.add(value)
