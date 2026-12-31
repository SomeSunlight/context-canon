"""Shared revision-bound domain command facade for the active typed workspace.

No GUI state or implicit scope. Ordinary authoring cannot change import pins.
A reviewed acceptance is a different operation with explicit decision evidence.
"""
from __future__ import annotations

from dataclasses import asdict, replace

from .model import Rule, RuleChange, Topic, GroupedTopic
from .typed_nodes import TypedNodeError, RuleExplanation, rule_revision
from .typed_acceptance import (review_local, review_external, review_discovered, review_group, accept_review, recover_acceptance,
                               cancel_pending_acceptance)


class DomainCommands:
    def __init__(self, workspace, *, project_owned=False):
        self.workspace = workspace
        self.project_owned = project_owned

    @property
    def last_local_invalidation(self):
        """Last successful durable local observation; no processing write grant."""
        return self.workspace.last_local_invalidation

    def _node(self, path, expected):
        root = self.workspace._node(path)
        authorities, revisions = self.workspace.read_authorities()
        if revisions[root] != expected:
            raise TypedNodeError("Stale typed authority revision")
        return authorities[root]

    def _write(self, path, expected, node):
        return asdict(self.workspace.edit(path, expected=expected, content=node.encode(), project_owned=self.project_owned))

    def import_discovery(self, path, *, expected, revision=None):
        from .typed_candidates import import_locations
        from .snapshot_engine import ObjectRef
        node = self._node(path, expected)
        if node.discovery is not None:
            return {"status": "already-authored", "discovery": [asdict(row) for row in node.discovery]}
        rows = import_locations(self.workspace.repo, node)
        replacement = replace(node, discovery=rows)
        digest = ObjectRef.of(replacement.encode()).sha256
        if revision is None:
            return {"status": "preview", "discovery": [asdict(row) for row in rows], "revision": digest}
        if revision != digest:
            raise TypedNodeError("Legacy discovery changed since preview")
        return self._write(path, expected, replacement)

    def move_rule(self, path, *, expected, rule_id, direction, anchor=None):
        """Move within one authored list with a single revision-checked write."""
        node = self._node(path, expected)
        rules = list(node.rules)
        index = next((i for i, row in enumerate(rules) if row.id == rule_id), None)
        if index is None:
            raise TypedNodeError("Choose an authored local Rule")
        moved = rules.pop(index)
        if direction in ("up", "down") and anchor is None:
            target = index + (-1 if direction == "up" else 1)
            if not 0 <= target <= len(rules):
                raise TypedNodeError("The Rule is already at that end of the list")
        elif direction in ("before", "after") and anchor:
            target = next((i for i, row in enumerate(rules) if row.id == anchor), None)
            if target is None:
                raise TypedNodeError("Choose a different Rule in the same Node")
            target += int(direction == "after")
        else:
            raise TypedNodeError("Invalid Rule position")
        if target == index:
            return None
        rules.insert(target, moved)
        return self._write(path, expected, replace(node, rules=tuple(rules)))

    def paste_rules(self, path, *, expected, rules, before=None, cut=False):
        """One validated authority replacement. A cut never changes origin."""
        from .authoring import _fresh_id
        node = self._node(path, expected)
        if not rules or len({(r.origin_node_id, r.id) for r in rules}) != len(rules):
            raise TypedNodeError("Select distinct Rules")
        if not cut:
            node = node.numbered()
        remaining = list(node.rules)
        inserted = []
        used = {r.id for r in node.rules} | {row.id for row in node.short_ids}
        for rule in rules:
            if cut:
                if rule not in remaining:
                    raise TypedNodeError("Cut requires unchanged local Rules in the same Context")
                remaining.remove(rule)
                inserted.append(rule)
            else:
                identity = _fresh_id("RULE", used)
                used.add(identity)
                inserted.append(Rule(identity, rule.title, rule.statement, rule.why, rule.group,
                                     node.metadata.id, node.metadata.name))
        index = len(remaining)
        if before is not None:
            index = next((i for i, rule in enumerate(remaining) if rule.id == before), None)
            if index is None:
                raise TypedNodeError("Choose a destination outside the cut selection")
        remaining[index:index] = inserted
        updated = replace(node, rules=tuple(remaining))
        return self._write(path, expected, updated if cut else updated.numbered())

    def put_rule(self, path, *, expected, rule_id, title, statement, why, group,
                 create=False):
        node = self._node(path, expected)
        if create and any(row.kind == "rule" and row.id == rule_id for row in node.short_ids):
            raise TypedNodeError("This rule identity already has a reserved short ID")
        matches = [r for r in node.rules if r.id == rule_id]
        if (create and matches) or (not create and len(matches) != 1):
            raise TypedNodeError("Rule creation requires unused ID; edit requires exact existing local Rule ID")
        rule = Rule(rule_id, title, statement, why, group, node.metadata.id, node.metadata.name)
        rules = (*node.rules, rule) if create else tuple(rule if r.id == rule_id else r for r in node.rules)
        updated = replace(node.numbered() if create else node, rules=rules)
        return self._write(path, expected, updated.numbered() if create else updated)

    def put_explanation(self, path, *, expected, rule_id, text):
        """Separate local non-normative annotation, explicitly bound to a Rule revision."""
        node = self._node(path, expected)
        matches = [r for r in node.rules if r.id == rule_id]
        if len(matches) != 1:
            raise TypedNodeError("Explanation requires an exact existing local Rule")
        if text is not None and (not isinstance(text, str) or not text.strip()):
            raise TypedNodeError("Explanation must be nonempty or explicitly removed")
        items = tuple(e for e in node.explanations if e.rule_id != rule_id)
        if text is not None:
            items = (*items, RuleExplanation(rule_id, rule_revision(matches[0]), text))
        return self._write(path, expected, replace(node, explanations=items))

    def create_rule(self, path, *, expected, title, statement, why, group):
        """Allocate a stable local identity once, independent of wording."""
        from .authoring import _fresh_id
        node = self._node(path, expected)
        identity = _fresh_id("RULE", {r.id for r in node.rules} | {row.id for row in node.short_ids})
        receipt = self.put_rule(path, expected=expected, rule_id=identity,
                                title=title, statement=statement, why=why,
                                group=group, create=True)
        return identity, receipt

    def put_topic(self, path, *, expected, topic_id, title, condition, targets, create=False, group=None):
        node = self._node(path, expected)
        if create and any(row.kind == "topic" and row.id == topic_id for row in node.short_ids):
            raise TypedNodeError("This topic identity already has a reserved short ID")
        matches = [t for t in node.topics if t.id == topic_id]
        if (create and matches) or (not create and len(matches) != 1):
            raise TypedNodeError("Topic creation requires unused ID; edit requires exact existing local Topic ID")
        if group is None and matches:
            group = getattr(matches[0], "group", None)
        values = (topic_id, title, condition, tuple(targets), node.metadata.id, node.metadata.name)
        topic = GroupedTopic(*values, group.strip()) if group and group.strip() else Topic(*values)
        topics = (*node.topics, topic) if create else tuple(topic if t.id == topic_id else t for t in node.topics)
        updated = replace(node.numbered() if create else node, topics=topics)
        return self._write(path, expected, updated.numbered() if create else updated)

    def local_topic(self, path, *, expected, topic_id):
        """Read exact authored targets, not compiler-rewritten package locators."""
        node = self._node(path, expected)
        matches = [t for t in node.topics if t.id == topic_id]
        if len(matches) != 1:
            raise TypedNodeError("Expected one authored local Topic")
        return matches[0]

    def author_topic(self, path, *, expected, topic_id, title, condition, targets, group=None):
        """Create/edit a local Topic using authored relative locators.

        Retain registrations for unchanged/reused locators. A changed locator
        is a different target, never an implicit registered Resource move.
        """
        from pathlib import PurePosixPath, PureWindowsPath
        from .authoring import _fresh_id
        from .resources import _new_resource_id
        node = self._node(path, expected)
        create = topic_id is None
        if create:
            topic_id = _fresh_id("TOPIC", {t.id for t in node.topics} | {row.id for row in node.short_ids})
        ids = {}
        for topic in node.topics:
            for target in topic.targets:
                if target.kind == "resource":
                    if target.resource_id is not None or target.locator not in ids:
                        ids[target.locator] = target.resource_id
        used = {v for v in ids.values() if v is not None}
        authored = []
        for target in targets:
            locator = target.locator
            if (not locator.strip() or "\\" in locator or PurePosixPath(locator).is_absolute()
                    or PureWindowsPath(locator).drive or any(ord(ch) < 32 for ch in locator)):
                raise TypedNodeError("Topic targets require portable Node-relative locators")
            if target.resource_id is not None or target.target_node_id is not None or target.target_node_name is not None:
                raise TypedNodeError("Authoring may not supply resolved or registered identities")
            if target.kind == "resource":
                if locator not in ids:
                    ids[locator] = _new_resource_id(used)
                    used.add(ids[locator])
                target = replace(target, resource_id=ids[locator])
            authored.append(target)
        receipt = self.put_topic(path, expected=expected, topic_id=topic_id,
                                 title=title, condition=condition, targets=authored, create=create, group=group)
        return topic_id, receipt

    def register_resources(self, path, *, expected):
        """Register missing local Resource identities using the existing allocator.

        All occurrences of one authored locator share its already registered
        ID or one new ID. Never replace an existing identity or publish.
        """
        from .resources import _new_resource_id
        node = self._node(path, expected)
        ids = {t.locator: t.resource_id for topic in node.topics for t in topic.targets
               if t.kind == "resource" and t.resource_id is not None}
        used = set(ids.values())
        added = []
        topics = []
        for topic in node.topics:
            targets = []
            for t in topic.targets:
                if t.kind == "resource" and t.resource_id is None:
                    identity = ids.get(t.locator)
                    if identity is None:
                        identity = _new_resource_id(used)
                        used.add(identity)
                        ids[t.locator] = identity
                        added.append(identity)
                    t = replace(t, resource_id=identity)
                targets.append(t)
            topics.append(replace(topic, targets=tuple(targets)))
        updated = replace(node, topics=tuple(topics))
        if updated == node:
            return {"status": "unchanged", "revision": asdict(expected), "added": []}
        return {"status": "registered", "added": added,
                "edit": self._write(path, expected, updated)}

    def checkpoint_resources(self):
        from .typed_resource_history import checkpoint
        return checkpoint(self.workspace, write_through=self.project_owned)

    def resource_status(self):
        from .typed_resource_history import status
        return status(self.workspace)

    def review_resource_move(self, old, new, *, expected, historical=False):
        from .typed_resources import review_move
        return review_move(self.workspace, old, new, expected=expected, historical=historical, write_through=self.project_owned)

    def apply_resource_move(self, review, *, reconcile=False):
        from .typed_resources import apply_move
        return apply_move(self.workspace, review, reconcile=reconcile, write_through=self.project_owned)

    def recover_resource_move(self, *, cancel=False):
        from .typed_resources import recover_move
        return recover_move(self.workspace, cancel=cancel)

    def set_version(self, path, *, expected, version):
        node = self._node(path, expected)
        if not isinstance(version, str) or not version.strip() or version == node.metadata.version:
            raise TypedNodeError("Specify a distinct nonempty Node version")
        return self._write(path, expected, replace(node, metadata=replace(node.metadata, version=version)))

    def set_exception(self, path, *, expected, target_node_id, target_rule_id,
                      kind, why, statement=None):
        """Explicit scoped Rule override/remove, not acceptance or compliance."""
        node = self._node(path, expected)
        compiled, revisions = self.workspace.observe()
        root = self.workspace._node(path)
        if revisions[root] != expected:
            raise TypedNodeError("Stale typed authority revision")
        # Only a real normative imported Rule can be the target; never a
        # Reference or an unrelated currently loaded Rule.
        targets = [r for p in compiled[root].semantic_parent_packages for r in p.rules
                   if (r.origin_node_id, r.id) == (target_node_id, target_rule_id)]
        if not targets or len({r.origin_node_name for r in targets}) != 1:
            raise TypedNodeError("Exception requires a known unambiguous normative Rule identity")
        if kind not in ("override", "remove"):
            raise TypedNodeError("Unknown exception kind")
        change = RuleChange(kind, target_node_id, targets[0].origin_node_name,
                            target_rule_id, statement, why)
        changes = tuple(c for c in node.changes
                        if (c.target_node_id, c.target_rule_id) != (target_node_id, target_rule_id))
        return self._write(path, expected, replace(node, changes=(*changes, change)))

    def clear_exception(self, path, *, expected, target_node_id, target_rule_id):
        node = self._node(path, expected)
        changes = tuple(c for c in node.changes
                        if (c.target_node_id, c.target_rule_id) != (target_node_id, target_rule_id))
        if len(changes) == len(node.changes):
            raise TypedNodeError("No such local exception")
        return self._write(path, expected, replace(node, changes=changes))

    def review(self, consumer, provider, *, expected, consumer_version=None):
        return review_local(self.workspace, consumer, provider, expected=expected,
                            consumer_version=consumer_version, write_through=self.project_owned)

    def review_external(self, consumer, source_id, candidate, *, expected, consumer_version=None):
        return review_external(self.workspace, consumer, source_id, candidate,
                               expected=expected, consumer_version=consumer_version, write_through=self.project_owned)

    def review_discovered(self, consumer, source_id, *, expected, discovery_ref=None, consumer_version=None):
        return review_discovered(self.workspace, consumer, source_id, expected=expected,
                                 discovery_ref=discovery_ref, consumer_version=consumer_version, write_through=self.project_owned)

    def review_group(self, consumer, providers, *, expected, consumer_version=None, external=()):
        return review_group(self.workspace, consumer, providers, expected=expected,
                            consumer_version=consumer_version, external=external, write_through=self.project_owned)

    def accept(self, review, *, actor, rationale):
        return accept_review(self.workspace, review, actor=actor, rationale=rationale, write_through=self.project_owned)

    def recover(self):
        return recover_acceptance(self.workspace)

    def cancel(self):
        return cancel_pending_acceptance(self.workspace)
