from __future__ import annotations

from dataclasses import replace
import hashlib
import json
import os
import posixpath
from pathlib import Path
import re
from typing import Callable, Mapping, TYPE_CHECKING

from .links import local_markdown_targets, markdown_link_target
from .model import CompiledNode, CompiledPackage, PackageDependency, ParentRef, Rule, RuleChange, RuleModification, RuleRemoval, SourceRef, Topic, TopicTarget
from .package import (
    compiled_package,
    exported_resource_files,
    load_package,
    package_content_files,
    package_digest,
    render_package_manifest,
    semantic_digest_for_node,
)
from .version_store import accepted_package_path, package_key
from .resource_layout import ORIGINS_PATH, resource_namespace, render_origins
from .model import ResourceOrigin
from .parser import ContextCanonError, parse_node
from .render import render_adapters, render_machine_yaml, render_official
if TYPE_CHECKING:
    from .typed_nodes import NodeAuthority

COMPILER_VERSION = "0.8.0"

CONTEXT_FOLDER_README = """# Generated Context package resources

> [!CAUTION]
> **GENERATED DIRECTORY — DO NOT EDIT THESE FILES.**
> Start with [`../CONTEXT.md`](../CONTEXT.md), the compact Official Context entry for this Node.

This `CONTEXT/` directory exists because the Node has deeper Topic resources that should be available **without loading them into every task**.

## Why `references/` may look like duplicate documentation

`references/` contains exact materialized copies of effective Topic resources. The first path component after `CONTEXT/references/` is a compact origin token; full Node identity and original repository paths are authenticated in `../.context/resource-origins.json`. Remaining paths normally preserve authoring-Node-relative directories. Cross-Node links widen the common base enough to keep exact relative links valid. This namespace lets inherited Topic resources coexist without Parent-order precedence.

For example:

```text
nodes/internal/framework-development/docs/architecture.md
        ↓ deterministic materialization
CONTEXT/references/<origin-token>/docs/architecture.md
```

The first path is the authored source. The second path is generated package content and is **not another maintenance surface**.

The copy is intentional: it makes the Official Context Package self-contained, so the package can later be published or consumed without needing the original authoring repository layout. In a standalone package the original source path may no longer exist; the materialized copy is what preserves the reviewed resource bytes.

When an exact Markdown Resource links back to its owning Node's generated `CONTEXT.md`, ContextCanon materializes a tiny generated bridge at that linked location instead of copying whatever generated output happened to be on disk. The bridge points to this package's top-level Official Context. This keeps the Resource's exact bytes and link shape usable without making package identity depend on a previous build.

`contextcanon build` refreshes generated package files. `contextcanon check` reports drift when committed generated output no longer matches the authored source and compiler.
"""


class Compiler:
    def __init__(
        self,
        repo_root: Path,
        *,
        legacy_carriers: bool | None = None,
        node_authorities: Mapping[Path, NodeAuthority] | None = None,
        package_resolver: Callable | None = None,
        carrier_tokens: Mapping[Path, dict[str, str]] | None = None,
        source_overrides: dict[Path, str] | None = None,
        file_overrides: dict[Path, bytes | None] | None = None,
        package_overrides: dict[tuple[Path, str], tuple[CompiledPackage, dict[str, bytes]]] | None = None,
    ):
        self.repo_root = repo_root.resolve()
        self._legacy_carriers = legacy_carriers
        if package_resolver is not None and (node_authorities is None or package_overrides):
            raise ContextCanonError("Sealed resolution requires typed input and no package overrides")
        self._package_resolver = package_resolver
        self._carrier_tokens = {} if carrier_tokens is None else carrier_tokens
        # Explicit closed input mode. An empty typed map is not legacy mode.
        self._node_authorities = None if node_authorities is None else {
            path.resolve(): node for path, node in node_authorities.items()
        }
        if self._node_authorities is not None:
            if source_overrides:
                raise ContextCanonError("Typed authority cannot be mixed with legacy source overrides")
            if len(self._node_authorities) != len(node_authorities):
                raise ContextCanonError("Aliased typed Node roots")
            for path, node in self._node_authorities.items():
                if not path.is_relative_to(self.repo_root):
                    raise ContextCanonError(f"Typed Node root escapes repository: {path}")
                node.validate()
        self._cache: dict[Path, CompiledNode] = {}
        self._active: list[Path] = []
        self._node_ids: dict[str, Path] = {}
        self._source_overrides = {
            path.resolve(): text for path, text in (source_overrides or {}).items()
        }
        self._file_overrides = {
            path.resolve(): content for path, content in (file_overrides or {}).items()
        }
        self._package_overrides = {
            # Normalize legacy digest-keyed preview callers at this boundary;
            # an override can only replace its own complete Node binding.
            (root.resolve(), package_key(value[0])): value
            for (root, _identity), value in (package_overrides or {}).items()
        }

    def _has_node(self, root: Path) -> bool:
        if self._node_authorities is not None:
            return root.resolve() in self._node_authorities
        return (root / "CONTEXT.src.md").is_file()

    def _parse_input(self, root: Path, repo_root: Path):
        if self._node_authorities is not None:
            authority = self._node_authorities.get(root.resolve())
            if authority is None:
                raise ContextCanonError(f"No typed Node authority for {root}")
            return authority.parsed(root.resolve(), self.repo_root)
        return parse_node(root, repo_root, source_text=self._source_overrides.get(root))

    def compile(self, node_root: Path) -> CompiledNode:
        node_root = node_root.resolve()
        if node_root in self._cache:
            return self._cache[node_root]
        if node_root in self._active:
            cycle = " -> ".join(str(path) for path in (*self._active, node_root))
            raise ContextCanonError(f"Source dependency cycle: {cycle}")
        self._active.append(node_root)
        try:
            parsed = self._parse_input(node_root, self.repo_root)
            previous = self._node_ids.get(parsed.metadata.id)
            if previous is not None and previous != node_root:
                raise ContextCanonError(f"Node ID {parsed.metadata.id} is used by both {previous} and {node_root}")
            self._node_ids[parsed.metadata.id] = node_root

            compiled = CompiledNode(parsed=parsed, legacy_carriers=self._legacy_carriers)
            composition_packages: list[CompiledPackage] = []
            context_resource_sets: list[dict[str, bytes]] = []
            imported_origins: list[tuple[CompiledPackage, dict[str, bytes]]] = []
            parent_ids: set[str] = set()
            for parent in parsed.parents:
                parent_package, parent_resources = self._load_pinned_dependency(
                    node_root, parent, relation="Parent"
                )
                if parent_package.metadata.id == compiled.metadata.id:
                    raise ContextCanonError(f"{node_root}: Parent cannot be the Node itself")
                compiled.parent_packages.append(parent_package)
                composition_packages.append(parent_package)
                context_resource_sets.append(parent_resources)
                imported_origins.append((parent_package, parent_resources))
                parent_ids.add(parent.id)

            seen_source_ids: set[str] = set()
            for source in parsed.sources:
                if source.id in parent_ids:
                    raise ContextCanonError(
                        f"{node_root}: Node {source.id} cannot be both semantic Parent and ordinary Source"
                    )
                if source.id in seen_source_ids:
                    raise ContextCanonError(
                        f"{node_root}: duplicate Source Node ID {source.id}; each Source may be composed only once"
                    )
                seen_source_ids.add(source.id)

                if source.is_pinned:
                    package, package_resources = self._load_pinned_dependency(
                        node_root, source, relation="Source"
                    )
                    compiled.source_packages.append(package)
                    if source.relationship == "parent":
                        composition_packages.append(package)
                    context_resource_sets.append(package_resources)
                    imported_origins.append((package, package_resources))
                    continue

                if self._package_resolver is not None:
                    # The accepted snapshot is sufficient even when the live
                    # provider is unavailable. A locator is not an acceptance.
                    source_root = (node_root / source.locator).resolve()
                    if source_root.name == "CONTEXT.md":
                        source_root = source_root.parent
                    if not self._is_within_repo(source_root):
                        raise ContextCanonError(f"Source locator escapes repository: {source.locator}")
                    available = self._node_authorities.get(source_root)
                    if available is not None and available.metadata.id != source.id:
                        raise ContextCanonError(f"{node_root}: Source locator has a different Node identity")
                    accepted = next(b for b in self._node_authorities[node_root].accepted_local
                                    if b.id == source.id)
                    source_package, source_resources = self._load_pinned_dependency(
                        node_root, accepted, relation="accepted typed local import")
                else:
                    source_root = self._resolve_source_root(node_root, source.locator)
                    source_node = self.compile(source_root)
                    if source_node.metadata.id != source.id:
                        raise ContextCanonError(
                            f"{node_root}: Source {source.name} expects Node ID {source.id}, got {source_node.metadata.id}"
                        )
                    source_package, source_resources = self._local_source_package(
                        node_root, compiled.metadata.id, source, source_node
                    )
                compiled.source_packages.append(source_package)
                if source.relationship == "parent":
                    composition_packages.append(source_package)
                context_resource_sets.append(source_resources)
                imported_origins.append((source_package, source_resources))

            compiled.imported_contexts = self._compose_imported_contexts(
                composition_packages,
                compiled.metadata.id,
                compiled.metadata.name,
            )
            source_whys = {
                source.id: source.why
                for source in parsed.sources
                if source.relationship == "parent" and source.why
            }
            if source_whys:
                compiled.imported_contexts = [
                    replace(dependency, why=source_whys.get(dependency.id, dependency.why))
                    for dependency in compiled.imported_contexts
                ]
            compiled.inherited_rules, compiled.removed_rules = self._compose_inherited_rule_state(
                composition_packages,
                compiled.metadata.name,
            )
            compiled.local_changes = list(parsed.changes)
            compiled.inherited_rules, compiled.removed_rules = self._apply_rule_changes(
                compiled.inherited_rules,
                compiled.removed_rules,
                compiled.local_changes,
                compiled.metadata.id,
                compiled.metadata.name,
            )
            compiled.local_rules = list(parsed.rules)
            self._validate_visible_rule_ids(compiled)

            compiled.inherited_topics = self._compose_inherited_topics(
                composition_packages,
                compiled.metadata.name,
            )
            compiled.local_topics, local_resources = self._compile_local_topics(compiled)
            self._validate_visible_topic_ids(
                compiled.inherited_topics,
                compiled.local_topics,
                compiled.metadata.name,
            )
            compiled.resources = self._collect_resources(
                compiled.metadata.name,
                local_resources,
                context_resource_sets,
            )
            for package, resource_set in imported_origins:
                for origin in package.resource_origins:
                    if origin.path not in resource_set:
                        continue
                    previous = compiled.resource_origins.get(origin.path)
                    if previous is not None and previous != origin:
                        raise ContextCanonError(f"Resource origin conflict at {origin.path}")
                    compiled.resource_origins[origin.path] = origin
            if compiled.resource_origins:
                compiled.resources[ORIGINS_PATH] = render_origins(compiled.resource_origins)
            compiled.resources = dict(sorted(compiled.resources.items()))
            compiled.normalized_digest = semantic_digest_for_node(compiled)
            compiled.carrier_tokens = self._carrier_tokens.get(node_root, {}).copy()
            compiled.official_markdown = render_official(
                compiled, self.repo_root,
                node_loader=self._parse_input if self._node_authorities is not None else parse_node,
            )
            compiled.package_digest = package_digest(package_content_files(compiled))
            compiled.package_manifest = render_package_manifest(compiled, COMPILER_VERSION)
            compiled.adapters = render_adapters(compiled)
            compiled.machine_yaml = render_machine_yaml(compiled, self.repo_root, COMPILER_VERSION)
            self._cache[node_root] = compiled
            return compiled
        finally:
            self._active.pop()

    def _local_source_package(
        self,
        node_root: Path,
        child_id: str,
        source: SourceRef,
        live: CompiledNode,
    ) -> tuple[CompiledPackage, dict[str, bytes]]:
        """Resolve an unpinned local import without losing its last accepted Parent.

        Local Source metadata has a version but no digest pin. The last published
        Child package *does* retain the full binding, and the central immutable
        store has the exact Parent bytes. If the live Parent has advanced, keep
        compiling the Child against that accepted package until a reviewed
        propagation explicitly replaces the binding. This is not an external
        Source fallback and never substitutes arbitrary same-version bytes.
        """
        candidate = compiled_package(live)
        if self._node_authorities is not None:
            # The converted consumer owns the accepted binding, not its old
            # generated manifest or the provider's newest available revision.
            accepted = next(b for b in self._node_authorities[node_root].accepted_local
                            if b.id == source.id)
            if (candidate.metadata.version, candidate.normalized_digest,
                    candidate.package_digest) != (accepted.version,
                    accepted.normalized_digest, accepted.package_digest):
                return self._load_pinned_dependency(node_root, accepted,
                                                    relation="accepted typed local import")
            exported = {file.path for file in exported_resource_files(candidate)}
            return candidate, {path: content for path, content in live.resources.items()
                               if path in exported}
        if source.relationship == "parent":
            manifest = node_root / ".context" / "package.json"
            if manifest.is_file():
                try:
                    recorded = json.loads(manifest.read_text(encoding="utf-8"))
                except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                    raise ContextCanonError(
                        f"{node_root}: invalid published Child package manifest: {exc}"
                    ) from exc
                if not isinstance(recorded, dict) or not isinstance(recorded.get("node"), dict):
                    raise ContextCanonError(f"{node_root}: invalid published Child package identity")
                if recorded["node"].get("id") != child_id:
                    raise ContextCanonError(f"{node_root}: published Child package Node ID changed")
                entries = recorded.get("sources")
                if not isinstance(entries, list):
                    raise ContextCanonError(f"{node_root}: invalid published Child Source bindings")
                matches = [entry for entry in entries
                           if isinstance(entry, dict) and entry.get("id") == source.id]
                if len(matches) > 1:
                    raise ContextCanonError(
                        f"{node_root}: duplicate published Source binding for {source.id}"
                    )
                if matches and matches[0].get("version") == source.version:
                    previous = matches[0]
                    if (
                        candidate.metadata.version != source.version
                        or candidate.normalized_digest != previous.get("normalized_digest")
                        or candidate.package_digest != previous.get("package_digest")
                    ):
                        # The quick manifest comparison is only a detection hint.
                        # Verify all published Child bytes and the historical
                        # Source's complete ID/version/digest before composing.
                        published = load_package(node_root)
                        dependencies = [
                            dependency for dependency in published.sources
                            if dependency.id == source.id
                        ]
                        if len(dependencies) != 1 or dependencies[0].version != source.version:
                            raise ContextCanonError(
                                f"{node_root}: accepted local Parent {source.name} "
                                "binding is inconsistent with its published Child package"
                            )
                        return self._load_pinned_dependency(
                            node_root, dependencies[0], relation="accepted local Parent"
                        )
        if live.metadata.version != source.version:
            raise ContextCanonError(
                f"{node_root}: Source {source.name} expects version {source.version}, "
                f"got {live.metadata.version}; no matching published accepted local "
                "Parent binding is available. Restore the exact historical package "
                "before reviewing propagation; do not edit generated manifests."
            )
        exported = {file.path for file in exported_resource_files(candidate)}
        resources = {path: content for path, content in live.resources.items() if path in exported}
        return candidate, resources

    def _load_pinned_dependency(
        self,
        node_root: Path,
        dependency: SourceRef | ParentRef | PackageDependency,
        *,
        relation: str,
    ) -> tuple[CompiledPackage, dict[str, bytes]]:
        if dependency.normalized_digest is None or dependency.package_digest is None:
            raise ContextCanonError(
                f"{node_root}: internal error: pinned {relation} {dependency.name} has incomplete digests"
            )

        override = self._package_overrides.get((node_root.resolve(), package_key(dependency)))
        if self._package_resolver is not None:
            package, files = self._package_resolver(node_root, dependency)
            exported_paths = {file.path for file in exported_resource_files(package)}
            resources = {path: content for path, content in files.items() if path in exported_paths}
        elif override is not None:
            package, supplied_resources = override
            exported_paths = {file.path for file in exported_resource_files(package)}
            resources = {path: content for path, content in supplied_resources.items() if path in exported_paths}
        else:
            package_root = accepted_package_path(node_root, dependency)
            if not package_root.is_dir():
                raise ContextCanonError(
                    f"{node_root}: accepted {relation} package {dependency.name} is not available locally at "
                    f"{package_root}; build does not fetch {relation} packages"
                )
            package = load_package(package_root)
            exported_paths = {file.path for file in exported_resource_files(package)}
            resources = {
                file.path: (package_root / file.path).read_bytes()
                for file in package.files
                if file.path in exported_paths
            }
        if package.metadata.id != dependency.id:
            raise ContextCanonError(
                f"{node_root}: {relation} {dependency.name} expects Node ID {dependency.id}, got {package.metadata.id}"
            )
        if package.metadata.version != dependency.version:
            raise ContextCanonError(
                f"{node_root}: {relation} {dependency.name} expects version {dependency.version}, got {package.metadata.version}"
            )
        if package.normalized_digest != dependency.normalized_digest:
            raise ContextCanonError(
                f"{node_root}: {relation} {dependency.name} normalized digest mismatch: "
                f"expected {dependency.normalized_digest}, got {package.normalized_digest}"
            )
        if package.package_digest != dependency.package_digest:
            raise ContextCanonError(
                f"{node_root}: {relation} {dependency.name} package digest mismatch: "
                f"expected {dependency.package_digest}, got {package.package_digest}"
            )
        return package, resources

    def _resolve_source_root(self, node_root: Path, locator: str) -> Path:
        path = (node_root / locator).resolve()
        if path.name == "CONTEXT.md":
            path = path.parent
        if not self._is_within_repo(path):
            raise ContextCanonError(f"Source locator escapes repository: {locator}")
        if not self._has_node(path):
            raise ContextCanonError(f"Source locator is not a Context Node root: {locator}")
        return path

    def _compose_imported_contexts(
        self,
        packages: list[CompiledPackage],
        node_id: str,
        node_name: str,
    ) -> list[PackageDependency]:
        """Flatten exact effective Context origins in deterministic composition order.

        A direct Parent/Source package already authenticates its own transitive
        imports. Carrying those identities forward lets a deep leaf explain its
        complete effective composition without dereferencing any live ancestor.
        """
        result: list[PackageDependency] = []
        seen: dict[str, PackageDependency] = {}
        for package in packages:
            dependency = PackageDependency(
                package.metadata.id,
                package.metadata.name,
                package.metadata.version,
                package.normalized_digest,
                package.package_digest,
            )
            for candidate in (*package.imports, dependency):
                if candidate.id == node_id:
                    raise ContextCanonError(
                        f"{node_name}: imported Context chain loops back to the consuming Node {node_id}"
                    )
                previous = seen.get(candidate.id)
                if previous is not None:
                    if previous != candidate:
                        raise ContextCanonError(
                            f"{node_name}: imported Context {candidate.name} ({candidate.id}) arrives through "
                            "multiple composition paths with different accepted package identity"
                        )
                    continue
                seen[candidate.id] = candidate
                result.append(candidate)
        return result

    def _compose_inherited_rule_state(
        self,
        source_packages: list[CompiledPackage],
        node_name: str,
    ) -> tuple[list[Rule], list[RuleRemoval]]:
        rules: list[Rule] = []
        removals: list[RuleRemoval] = []
        rules_by_identity: dict[tuple[str, str], Rule] = {}
        removals_by_identity: dict[tuple[str, str], list[RuleRemoval]] = {}

        for source in source_packages:
            for rule in source.rules:
                identity = (rule.origin_node_id, rule.id)
                if identity in removals_by_identity:
                    raise ContextCanonError(
                        f"{node_name}: conflicting inherited Rule {rule.origin_node_name} / {rule.id} "
                        f"({rule.origin_node_id}#{rule.id}) is present through one Source and removed through another"
                    )
                previous = rules_by_identity.get(identity)
                if previous is not None:
                    if previous != rule:
                        raise ContextCanonError(
                            f"{node_name}: conflicting inherited Rule {rule.origin_node_name} / {rule.id} "
                            f"({rule.origin_node_id}#{rule.id}) arrives through multiple Sources with "
                            "different effective definitions or provenance"
                        )
                    continue
                rules_by_identity[identity] = rule
                rules.append(rule)

            for removal in source.removed_rules:
                identity = (removal.origin_node_id, removal.rule_id)
                if identity in rules_by_identity:
                    raise ContextCanonError(
                        f"{node_name}: conflicting inherited Rule {removal.origin_node_name} / {removal.rule_id} "
                        f"({removal.origin_node_id}#{removal.rule_id}) is present through one Source and removed through another"
                    )
                bucket = removals_by_identity.setdefault(identity, [])
                if removal not in bucket:
                    bucket.append(removal)
                    removals.append(removal)

        removals.sort(
            key=lambda removal: (
                removal.origin_node_id,
                removal.rule_id,
                removal.removed_by_node_id,
                removal.removed_by_node_name,
                removal.why,
            )
        )
        return rules, removals

    def _apply_rule_changes(
        self,
        inherited_rules: list[Rule],
        inherited_removals: list[RuleRemoval],
        changes: list[RuleChange],
        node_id: str,
        node_name: str,
    ) -> tuple[list[Rule], list[RuleRemoval]]:
        rules = list(inherited_rules)
        removals = list(inherited_removals)
        for change in changes:
            identity = (change.target_node_id, change.target_rule_id)
            index = next(
                (
                    i
                    for i, rule in enumerate(rules)
                    if (rule.origin_node_id, rule.id) == identity
                ),
                None,
            )
            if index is None:
                raise ContextCanonError(
                    f"{node_name}: {change.kind.title()} targets missing inherited Rule "
                    f"{change.target_node_name} / {change.target_rule_id} "
                    f"({change.target_node_id}#{change.target_rule_id})"
                )
            target = rules[index]
            if change.kind == "remove":
                rules.pop(index)
                removals.append(
                    RuleRemoval(
                        origin_node_id=target.origin_node_id,
                        origin_node_name=target.origin_node_name,
                        rule_id=target.id,
                        removed_by_node_id=node_id,
                        removed_by_node_name=node_name,
                        why=change.why,
                    )
                )
                continue

            if change.statement is None:
                raise ContextCanonError(
                    f"{node_name}: Override for {change.target_node_name} / {change.target_rule_id} "
                    "has no replacement statement"
                )
            modification = RuleModification("override", node_id, node_name, change.why)
            rules[index] = replace(
                target,
                statement=change.statement,
                modifications=(*target.modifications, modification),
            )
        return rules, removals

    def _validate_visible_rule_ids(self, compiled: CompiledNode) -> None:
        seen: dict[str, Rule] = {}
        for rule in (*compiled.inherited_rules, *compiled.local_rules):
            if rule.id in seen and seen[rule.id].origin_node_id != rule.origin_node_id:
                raise ContextCanonError(
                    f"Visible Rule ID collision in {compiled.metadata.name}: {rule.id} comes from multiple Nodes"
                )
            seen[rule.id] = rule

    @staticmethod
    def _topic_target_key(target: TopicTarget) -> tuple[str, ...]:
        return (
            target.intent,
            target.kind,
            target.locator,
            target.target_node_id or "",
            target.target_node_name or "",
            target.resource_id or "",
            target.why or "",
        )

    def _topics_equivalent(self, left: Topic, right: Topic) -> bool:
        return (
            left.id == right.id
            and left.title == right.title
            and left.condition == right.condition
            and getattr(left, "group", None) == getattr(right, "group", None)
            and left.origin_node_id == right.origin_node_id
            and left.origin_node_name == right.origin_node_name
            and sorted(left.targets, key=self._topic_target_key)
            == sorted(right.targets, key=self._topic_target_key)
        )

    def _validate_package_topics(self, package: CompiledPackage, node_name: str) -> None:
        package_files = {file.path for file in package.files}
        for topic in package.topics:
            for target in topic.targets:
                if target.kind == "resource":
                    if not target.locator.startswith("CONTEXT/references/") or target.locator not in package_files:
                        raise ContextCanonError(
                            f"{node_name}: Source package {package.metadata.name} Topic {topic.id} uses a legacy/non-portable Resource target {target.locator!r}; republish that Source with package-safe Topic targets before inheritance"
                        )
                    continue
                if not target.target_node_id or not target.target_node_name:
                    raise ContextCanonError(
                        f"{node_name}: Source package {package.metadata.name} Topic {topic.id} lacks stable Context Node target identity; republish that Source before Topic inheritance"
                    )

    def _validate_inherited_resource_files(self, source_packages: list[CompiledPackage], node_name: str) -> None:
        seen: dict[str, tuple[str, int, str]] = {}
        for package in source_packages:
            for file in exported_resource_files(package):
                current = (file.sha256, file.size, package.metadata.name)
                previous = seen.get(file.path)
                if previous is None:
                    seen[file.path] = current
                    continue
                if previous[:2] != current[:2]:
                    raise ContextCanonError(
                        f"{node_name}: conflicting inherited Topic Resource {file.path} arrives through {previous[2]} and {package.metadata.name} with different exact bytes"
                    )

    def _compose_inherited_topics(self, source_packages: list[CompiledPackage], node_name: str) -> list[Topic]:
        self._validate_inherited_resource_files(source_packages, node_name)
        result: list[Topic] = []
        by_identity: dict[tuple[str, str], Topic] = {}
        for package in source_packages:
            self._validate_package_topics(package, node_name)
            for topic in package.topics:
                identity = (topic.origin_node_id, topic.id)
                previous = by_identity.get(identity)
                if previous is not None:
                    if not self._topics_equivalent(previous, topic):
                        raise ContextCanonError(
                            f"{node_name}: conflicting inherited Topic {topic.origin_node_name} / {topic.id} ({topic.origin_node_id}#{topic.id}) arrives through multiple Sources with different effective definitions"
                        )
                    continue
                by_identity[identity] = topic
                result.append(topic)
        return result

    def _validate_visible_topic_ids(self, inherited: list[Topic], local: list[Topic], node_name: str) -> None:
        seen: dict[str, Topic] = {}
        for topic in (*inherited, *local):
            previous = seen.get(topic.id)
            if previous is not None and previous.origin_node_id != topic.origin_node_id:
                raise ContextCanonError(
                    f"Visible Topic ID collision in {node_name}: {topic.id} comes from multiple Nodes"
                )
            seen[topic.id] = topic

    _resource_namespace = staticmethod(resource_namespace)

    def _is_generated_context_target(self, source: Path) -> bool:
        if source.name != "CONTEXT.md":
            return False
        node_root = source.parent.resolve()
        return self._has_node(node_root) or node_root in self._source_overrides

    @staticmethod
    def _context_bridge_bytes(published: str) -> bytes:
        target = posixpath.relpath("CONTEXT.md", start=posixpath.dirname(published))
        return (
            "# ContextCanon Official Context bridge\n\n"
            "> [!NOTE]\n"
            "> **GENERATED BRIDGE — DO NOT EDIT.**\n"
            "> An exact Topic Resource linked to its owning Node's generated `CONTEXT.md` before materialization.\n"
            f"> Continue at [this package's Official Context]({markdown_link_target(target)}).\n"
        ).encode("utf-8")

    def _resource_closure(
        self,
        seed: Path,
        node_name: str,
        topic_id: str,
        locator: str,
        resource_id: str | None = None,
    ) -> list[Path]:
        self._validate_resource(seed, node_name, topic_id, locator, resource_id)
        if self._is_generated_context_target(seed):
            raise ContextCanonError(
                f"{node_name} Topic {topic_id}: generated CONTEXT.md is a Context Node target, not an authored Resource: {locator}"
            )
        queue = [seed.resolve()]
        visited: set[Path] = set()
        result: list[Path] = []
        while queue:
            source = queue.pop(0).resolve()
            if source in visited:
                continue
            visited.add(source)
            result.append(source)
            if self._is_generated_context_target(source):
                # The linked generated surface is represented by a deterministic
                # package-local bridge. Never read previous generated bytes.
                continue
            content = self._resource_bytes(source)
            if source.suffix.lower() != ".md":
                continue
            text = content.decode("utf-8")
            rel = source.relative_to(self.repo_root).as_posix()
            for linked_locator in local_markdown_targets(text):
                linked = (source.parent / linked_locator).resolve()
                if linked.is_dir():
                    continue
                if self._is_generated_context_target(linked):
                    if linked not in visited:
                        queue.append(linked)
                    continue
                self._validate_resource(linked, node_name, f"closure:{rel}", linked_locator)
                if linked not in visited:
                    queue.append(linked)
        return result

    def _compile_local_topics(self, compiled: CompiledNode) -> tuple[list[Topic], dict[str, bytes]]:
        effective: list[Topic] = []
        resources: dict[str, bytes] = {}
        namespace = self._resource_namespace(compiled.metadata.id)
        closures = {}
        for topic in compiled.parsed.topics:
            for target in topic.targets:
                if target.kind == "resource":
                    seed = (compiled.parsed.root / target.locator).resolve()
                    closures[seed] = self._resource_closure(seed, compiled.metadata.name, topic.id,
                                                          target.locator, target.resource_id)
        # Keep meaningful document directories and all exact relative links.
        # Cross-Node links widen the base; no unsafe blind prefix stripping.
        paths = [compiled.parsed.root, *(path.parent for closure in closures.values() for path in closure)]
        base = Path(os.path.commonpath(paths))
        for topic in compiled.parsed.topics:
            targets: list[TopicTarget] = []
            for target in topic.targets:
                if target.kind == "resource":
                    seed = (compiled.parsed.root / target.locator).resolve()
                    closure = closures[seed]
                    for source in closure:
                        rel = source.relative_to(base).as_posix()
                        published = f"CONTEXT/references/{namespace}/{rel}"
                        content = (
                            self._context_bridge_bytes(published)
                            if self._is_generated_context_target(source)
                            else self._resource_bytes(source)
                        )
                        previous = resources.get(published)
                        if previous is not None and previous != content:
                            raise ContextCanonError(
                                f"{compiled.metadata.name}: local Topic Resource collision at {published}"
                            )
                        resources[published] = content
                        compiled.resource_origins[published] = ResourceOrigin(
                            published, compiled.metadata.id, source.relative_to(self.repo_root).as_posix())
                    seed_rel = seed.relative_to(base).as_posix()
                    targets.append(
                        TopicTarget(
                            kind="resource",
                            locator=f"CONTEXT/references/{namespace}/{seed_rel}",
                            intent=target.intent,
                            resource_id=target.resource_id,
                            why=target.why,
                        )
                    )
                    continue

                target_root = (compiled.parsed.root / target.locator).resolve()
                if target_root.name == "CONTEXT.md":
                    target_root = target_root.parent
                if not self._is_within_repo(target_root) or not self._has_node(target_root):
                    raise ContextCanonError(
                        f"{compiled.metadata.name} Topic {topic.id}: invalid Context Node target {target.locator}"
                    )
                target_node = self._parse_input(target_root, self.repo_root)
                targets.append(
                    TopicTarget(
                        kind="context-node",
                        locator=target.locator,
                        intent=target.intent,
                        target_node_id=target_node.metadata.id,
                        target_node_name=target_node.metadata.name,
                    )
                )
            effective.append(replace(topic, targets=tuple(targets)))
        return effective, resources

    def _collect_resources(
        self,
        node_name: str,
        local_resources: dict[str, bytes],
        context_resource_sets: list[dict[str, bytes]],
    ) -> dict[str, bytes]:
        resources = dict(local_resources)
        for inherited in context_resource_sets:
            for path, content in inherited.items():
                previous = resources.get(path)
                if previous is not None and previous != content:
                    raise ContextCanonError(
                        f"{node_name}: conflicting inherited Topic Resource bytes at {path}"
                    )
                resources[path] = content
        if resources:
            resources["CONTEXT/README.md"] = CONTEXT_FOLDER_README.encode("utf-8")
        return dict(sorted(resources.items()))

    def _resource_bytes(self, source: Path) -> bytes:
        # Avoid eager filesystem reads of a virtual prospective Resource.
        if source in self._file_overrides:
            content = self._file_overrides[source]
            if content is None:
                raise ContextCanonError(f"Resource absent in prospective file view: {source}")
            return content
        return source.read_bytes()

    def _resource_file_exists(self, source: Path) -> bool:
        if source in self._file_overrides:
            return self._file_overrides[source] is not None
        return source.is_file()

    def _validate_resource(
        self,
        source: Path,
        node_name: str,
        topic_id: str,
        locator: str,
        resource_id: str | None = None,
    ) -> None:
        if not self._is_within_repo(source):
            raise ContextCanonError(
                f"{node_name} Topic {topic_id}: resource escapes repository: {locator}"
            )
        if not self._resource_file_exists(source):
            if resource_id is not None:
                raise ContextCanonError(
                    f"{node_name} Topic {topic_id}: registered Resource {resource_id} is missing at {locator!r}; "
                    "run 'contextcanon resource status' and reconcile the move explicitly"
                )
            raise ContextCanonError(
                f"{node_name} Topic {topic_id}: missing resource: {locator}"
            )

    def _is_within_repo(self, path: Path) -> bool:
        try:
            path.resolve().relative_to(self.repo_root)
            return True
        except ValueError:
            return False


_SEMANTIC_HANDOFF_CONTROL_DIR = ".contextcanon-handoff"


def _inside_semantic_handoff(path: Path, repo_root: Path) -> bool:
    """Return True when path belongs to an isolated Semantic Handoff project.

    Handoff workspaces deliberately contain frozen copies of project files at
    their original relative paths, including CONTEXT.src.md. Those copies are
    reasoning input, never live repository Context Nodes.
    """

    current = path.resolve()
    while current != repo_root:
        if current.name == _SEMANTIC_HANDOFF_CONTROL_DIR:
            return True
        if (current / _SEMANTIC_HANDOFF_CONTROL_DIR).is_dir():
            return True
        parent = current.parent
        if parent == current:
            break
        current = parent
    return False


def discover_nodes(repo_root: Path) -> list[Path]:
    repo_root = repo_root.resolve()
    result: list[Path] = []
    for source in repo_root.rglob("CONTEXT.src.md"):
        relative = source.relative_to(repo_root)
        if any(part in {".git", ".context", "CONTEXT", _SEMANTIC_HANDOFF_CONTROL_DIR} for part in relative.parts):
            continue
        if _inside_semantic_handoff(source.parent, repo_root):
            continue
        result.append(source.parent)
    return sorted(result, key=lambda path: path.relative_to(repo_root).as_posix())
