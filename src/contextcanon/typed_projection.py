"""Read-only legacy source projection of the typed Node authority.

Original Markdown bytes are separately sealed evidence, not a template.
This compatibility projection preserves representable legacy semantics. A
typed edit that cannot be expressed by the old grammar fails explicitly at
this export boundary; it does not silently truncate the typed source.
"""
from __future__ import annotations

from .links import markdown_link_target
from .typed_nodes import NODE_FILE, NodeAuthority, TypedNodeError

MARKER = "<!-- contextcanon:generated-legacy-source -->"


def _line(value: str, label: str) -> str:
    if "\r" in value or "\n" in value or "<!--" in value or "-->" in value:
        raise TypedNodeError(f"{label} cannot be represented in legacy single-line syntax")
    return value


def _attr(value: str) -> str:
    if '"' in value:
        raise TypedNodeError("A legacy metadata attribute cannot contain a quotation mark")
    return _line(value, "Metadata")


def _metadata(kind: str, **attrs: str) -> str:
    return "<!-- ctx:" + kind + " " + " ".join(
        f'{key.replace("_", "-")}="{_attr(value)}"' for key, value in attrs.items()
    ) + " -->"


def _import_line(ref, relationship: str | None = None) -> str:
    name = _line(ref.name, "Import name")
    version = _line(ref.version, "Import version")
    locator = _line(markdown_link_target(ref.locator), "Import locator")
    if "]" in name or "\x60" in version or not locator:
        raise TypedNodeError("Import display name/version/locator is not legacy-representable")
    suffix = "" if relationship is None else f" — \x60relationship={relationship}\x60"
    return f"- [{name}]({locator}) — \x60{version}\x60{suffix}"


def render_legacy_source(node: NodeAuthority) -> bytes:
    """Generate compatibility Markdown without reading the legacy source."""
    node.validate()
    m = node.metadata
    attrs = {"id": m.id, "name": m.name, "version": m.version}
    if m.adapters:
        attrs["adapters"] = ",".join(m.adapters)
    lines = [
        MARKER,
        f"# {_line(m.name, 'Node name')} — Local Context Source (generated)",
        _metadata("node", **attrs),
        "",
        "> **GENERATED COMPATIBILITY VIEW — DO NOT EDIT.**",
        f"> Authoritative Node source: [{NODE_FILE}]({NODE_FILE}).",
        "> The exact accepted local import bindings live in that structured source.",
        "",
    ]

    if node.parents:
        lines += ["## Parent Context Node", ""]
        for ref in node.parents:
            lines += [_import_line(ref), "  " + _metadata(
                "parent", id=ref.id, version=ref.version,
                normalized_digest=ref.normalized_digest,
                package_digest=ref.package_digest), ""]
    if node.sources:
        lines += ["## Context Imports", ""]
        for ref in node.sources:
            fields = {"id": ref.id, "version": ref.version}
            if ref.is_pinned:
                fields.update(normalized_digest=ref.normalized_digest,
                              package_digest=ref.package_digest)
            if ref.has_transport:
                fields.update(transport=ref.transport, ref=ref.transport_ref,
                              node_path=ref.node_path)
            lines.append(_import_line(ref, ref.relationship))
            if ref.why is not None:
                lines.append("  Why: " + _line(ref.why, "Import rationale"))
            lines += ["  " + _metadata("source", **fields), ""]

    for title, prose in (("Local Overview", node.overview),
                         ("Local State", node.state), ("Local Plan", node.plan)):
        if prose:
            if any(line.startswith("## ") for line in prose.splitlines()):
                raise TypedNodeError(f"{title} contains a conflicting legacy section heading")
            lines += ["## " + title, "", prose, ""]

    if node.rules:
        lines += ["## Local Rules", ""]
        group = None
        for rule in node.rules:
            if group != rule.group:
                group = rule.group
                lines += ["### " + _line(group, "Rule group"), ""]
            title = _line(rule.title, "Rule title")
            if ":**" in title:
                raise TypedNodeError("Rule title contains legacy title delimiter")
            lines += [
                f"- **{title}:** {_line(rule.statement, 'Rule statement')}",
                "  Why: " + _line(rule.why, "Rule rationale"),
                "  " + _metadata("rule", id=rule.id), "",
            ]

    if node.changes:
        lines += ["## Changes", ""]
        kind = None
        for change in node.changes:
            if kind != change.kind:
                kind = change.kind
                lines += ["### " + kind.title(), ""]
            name = _line(change.target_node_name, "Change target name")
            rule_id = _line(change.target_rule_id, "Change target Rule ID")
            if "\x60" in name or "\x60" in rule_id or " / " in name:
                raise TypedNodeError("Change target is not legacy-representable")
            lines.append(f"- \x60{name} / {rule_id}\x60")
            if change.statement is not None:
                lines.append("  New rule: " + _line(change.statement, "Override statement"))
            lines += ["  Why: " + _line(change.why, "Change rationale"),
                      "  " + _metadata("change", op=change.kind,
                                       source_id=change.target_node_id,
                                       rule_id=change.target_rule_id), ""]

    if node.topics:
        lines += ["## Local Topics", ""]
        for topic in node.topics:
            lines += ["### " + _line(topic.title, "Topic title"), "",
                      _line(topic.condition, "Topic condition"), ""]
            intent = None
            for target in topic.targets:
                if intent != target.intent:
                    intent = target.intent
                    lines.append(intent.title() + ":")
                locator = _line(target.locator, "Topic locator")
                if "\x60" in locator:
                    raise TypedNodeError("Topic locator contains legacy backtick delimiter")
                label = "Resource" if target.kind == "resource" else "Context Node"
                lines.append(f"- {label}: \x60{locator}\x60")
                if target.why is not None:
                    lines.append("  Why: " + _line(target.why, "Resource rationale"))
                if target.resource_id is not None:
                    lines.append("  " + _metadata("resource", id=target.resource_id))
            lines += [_metadata("topic", id=topic.id), ""]
    return ("\n".join(lines).rstrip() + "\n").encode("utf-8")
