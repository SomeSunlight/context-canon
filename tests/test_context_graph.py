"""Real typed workspace adapter, shared API and CLI contract."""
import contextlib
from dataclasses import replace
import io
import json
from pathlib import Path
import tempfile
import unittest

from contextcanon.application_api import ApplicationObservation
from contextcanon.context_graph import context_id, observe_workspace
from contextcanon.dependency_core import (
    Availability, Coverage, Direction, GraphError, ObjectId, OccurrenceId,
)
from contextcanon.graph_cli import MANIFEST_SCHEMA
from contextcanon.snapshot_engine import LocalObjectStore, ObjectRef
from contextcanon.typed_nodes import NODE_FILE, NodeAuthority
from contextcanon.typed_workspace import LEGACY, TypedWorkspace
from contextcanon.compiler import Compiler
from contextcanon.outputs import write_outputs

from tests.test_typed_workspace import source, edge


class ContextGraphTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="ccg-")
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve()
        self.repo = self.base / "r"
        self.control = self.base / "c"
        self.store = self.base / "s"
        for root in (self.repo, self.control, self.store):
            root.mkdir()
        (self.repo / ".git").mkdir()
        self.paths = ("parent", "ref", "reader")
        topic = ('\n## Local Topics\n\n### Read background\n\nWhen useful:\n\n'
                 'Required:\n- Resource: \x60guide.md\x60\n'
                 '  <!-- ctx:resource id="GUIDE" -->\n'
                 '- Context Node: \x60../parent/\x60\n'
                 '<!-- ctx:topic id="T" -->\n')
        inputs = {
            "parent": source("p", "Parent", "P"),
            "ref": source("r", "Reference", "R"),
            "reader": source("b", "Reader", "B",
                             edge("Parent", "../parent", "p") + "\n\n"
                             + edge("Reference", "../ref", "r", "reference"),
                             topic=topic),
        }
        for rel, content in inputs.items():
            root = self.repo / rel
            root.mkdir()
            (root / LEGACY).write_bytes(content)
        (self.repo / "reader/guide.md").write_bytes(b"# Registered guide\n")
        compiler = Compiler(self.repo)
        for rel in self.paths:
            write_outputs(compiler.compile(self.repo / rel))
        self.workspace = TypedWorkspace(self.repo, self.control, LocalObjectStore(self.store),
                                        node_paths=self.paths)
        self.workspace.prepare()
        self.workspace.activate()
        self.first = observe_workspace("project", self.workspace)
        self.app = ApplicationObservation((self.first,))
        self.all = self.app.all_loaded()
        self.reader = next(c for c in self.first.current if c.object == context_id("b"))

    def test_scope_roles_distinguish_normative_and_reference(self):
        app = self.app
        current = app.current_context(self.reader.address)
        rows = app.nodes(current, kinds=frozenset(("rule",)))["nodes"]
        roles = {(ObjectId.parse(r["object"]).local_id, r["role"]) for r in rows}
        self.assertEqual({("B", "local"), ("P", "inherited"),
                          ("P", "accepted-parent"), ("R", "accepted-reference")}, roles)
        self.assertTrue(all(r["owner_occurrence"] == self.reader.address for r in rows))
        self.assertEqual(["Reader"], [r["label"] for r in app.contexts(current)["nodes"]])
        self.assertEqual(3, len(app.contexts(self.all)["nodes"]))
        parent = app.consumers(self.all, context_id("p").address)["edges"]
        self.assertEqual(1, len(parent))
        self.assertEqual("parent", parent[0]["kind"])
        self.assertIsNone(parent[0]["binding"]["source_revision"])
        self.assertEqual(OccurrenceId.parse(parent[0]["target"]).revision,
                         parent[0]["binding"]["target_revision"])
        self.assertEqual("reference", app.consumers(self.all, context_id("r").address)["edges"][0]["kind"])
        self.assertEqual("ambiguous", app.lookup(self.all, context_id("p").address)["status"])
        self.assertEqual("unknown", app.lookup(self.all, "unobserved-ID")["status"])

    def test_resources_and_navigation_separate_from_parent_edges(self):
        app = self.app
        current = app.current_context(self.reader.address)
        resource = app.lookup(current, "GUIDE")["nodes"]
        self.assertEqual(1, len(resource))
        self.assertEqual("resource", resource[0]["kind"])
        self.assertEqual("reader/guide.md", resource[0]["locator"])
        detail = app.detail(current, resource[0]["address"])["detail"]
        self.assertTrue(detail["registered"])
        self.assertEqual(ObjectRef.of(b"# Registered guide\n").sha256,
                         resource[0]["revision"])
        all_edges = app.edges(current, incident=True)["edges"]
        nav = [e for e in all_edges if e["kind"] == "requires"]
        self.assertEqual(2, len(nav))
        self.assertTrue(any(OccurrenceId.parse(e["target"]).object == context_id("p")
                            and OccurrenceId.parse(e["target"]).slot == "current" for e in nav))
        parent_current = next(c for c in self.first.current if c.object == context_id("p"))
        with self.assertRaises(GraphError):
            app.detail(current, parent_current.address)
        result = app.navigate(current, self.reader.address, direction=Direction.OUTGOING,
                              kinds=frozenset(("contains", "requires")))
        self.assertFalse(result["complete"])
        self.assertTrue(any(b["reason"] == "outside-selection" for b in result["boundaries"]))

    def test_provider_edit_retains_accepted_revision_and_stale_current_scope(self):
        path = self.repo / "parent" / NODE_FILE
        original = path.read_bytes()
        node = NodeAuthority.decode(original)
        changed = replace(node, rules=(replace(node.rules[0], statement="New current wording."),))
        self.workspace.edit("parent", expected=ObjectRef.of(original), content=changed.encode())
        projection = observe_workspace("project", self.workspace)
        fresh = ApplicationObservation((projection,))
        all_loaded = fresh.all_loaded()
        old_edge = self.app.consumers(self.all, context_id("p").address)["edges"][0]
        new_edge = fresh.consumers(all_loaded, context_id("p").address)["edges"][0]
        self.assertEqual(old_edge, new_edge)
        current_parent = next(c for c in projection.current if c.object == context_id("p"))
        old_parent = next(c for c in self.first.current if c.object == context_id("p"))
        self.assertNotEqual(old_parent, current_parent)
        with self.assertRaises(GraphError):
            fresh.current_context(old_parent.address)
        self.assertEqual(1, len(fresh.search(all_loaded, "New current wording")["nodes"]))
        self.assertEqual([], self.app.search(self.all, "New current wording")["nodes"])

    def test_cross_scope_ambiguity_and_unknown_coverage(self):
        other = observe_workspace("another-observation", self.workspace)
        app = ApplicationObservation((self.first, other), unavailable=(
            Coverage("offline", Availability.UNAVAILABLE, reason="not accessible"),))
        scope = app.all_loaded()
        matches = app.lookup(scope, context_id("b").address)
        self.assertEqual("ambiguous", matches["status"])
        self.assertEqual(2, len(matches["nodes"]))
        self.assertEqual({"project", "another-observation"},
                         {m["scope"] for m in matches["nodes"]})
        self.assertEqual("unavailable", next(c for c in matches["coverage"]
                                             if c["scope"] == "offline")["availability"])
        current = app.current_context(self.reader.address)
        self.assertEqual(1, len(app.lookup(current, context_id("b").address)["nodes"]))
        self.assertEqual(6, len(app.contexts(scope)["nodes"]))
        self.assertEqual(self.first.coverage, observe_workspace("project", self.workspace).coverage)

    def test_explicit_aliases_keep_ambiguity_and_unknown_targets(self):
        parent_rule = ObjectId("rule", "p", "P")
        app = ApplicationObservation((self.first,), unavailable=(
            Coverage("offline", Availability.UNKNOWN, reason="not loaded"),),
            aliases=(("project", "DW#17", parent_rule),
                     ("offline", "DW#17", ObjectId("rule", "unobserved", "P")),
                     ("offline", "MISSING#1", ObjectId("rule", "unobserved", "Q"))))
        result = app.lookup(app.all_loaded(), "DW#17")
        self.assertEqual("ambiguous", result["status"])
        self.assertEqual(3, len(result["nodes"]))
        self.assertEqual({"project", "offline"},
                         {t["scope"] for t in result["declared_alias_targets"]})
        unknown = app.lookup(app.all_loaded(), "MISSING#1")
        self.assertEqual("unknown", unknown["status"])
        self.assertFalse(unknown["declared_alias_targets"][0]["observed"])
        current = app.current_context(self.reader.address)
        self.assertEqual(2, len(app.lookup(current, "DW#17")["nodes"]))
        self.assertEqual([], app.lookup(current, "MISSING#1")["declared_alias_targets"])
        with self.assertRaises(GraphError):
            ApplicationObservation((self.first,), aliases=(("project", parent_rule.address,
                                                           ObjectId("rule", "b", "B")),))

    def test_topic_edge_addresses_survive_reorder_and_registered_resource_move(self):
        current = self.app.current_context(self.reader.address)
        def addresses(app, scope):
            return {e["address"] for e in app.edges(scope, incident=True,
                          kinds=frozenset(("requires",)))["edges"]}
        original = addresses(self.app, current)
        path = self.repo / "reader" / NODE_FILE
        raw = path.read_bytes()
        node = NodeAuthority.decode(raw)
        topic = node.topics[0]
        changed = replace(node, topics=(replace(topic, targets=tuple(reversed(topic.targets))),))
        self.workspace.edit("reader", expected=ObjectRef.of(raw), content=changed.encode())
        projection = observe_workspace("project", self.workspace)
        app = ApplicationObservation((projection,))
        current = next(c for c in projection.current if c.object == context_id("b"))
        self.assertEqual(original, addresses(app, app.current_context(current.address)))
        # External resource rename plus explicit typed locator edit; ID and
        # content remain unchanged. This is not yet the resource move command.
        (self.repo / "reader/guide.md").rename(self.repo / "reader/renamed.md")
        relocated = replace(changed, topics=(replace(changed.topics[0], targets=tuple(
            replace(t, locator="renamed.md") if t.resource_id == "GUIDE" else t
            for t in changed.topics[0].targets)),))
        self.workspace.edit("reader", expected=ObjectRef.of(path.read_bytes()),
                            content=relocated.encode())
        projection = observe_workspace("project", self.workspace)
        app = ApplicationObservation((projection,))
        current = next(c for c in projection.current if c.object == context_id("b"))
        scope = app.current_context(current.address)
        self.assertEqual(original, addresses(app, scope))
        self.assertEqual("reader/renamed.md", app.lookup(scope, "GUIDE")["nodes"][0]["locator"])

    def test_real_cli_json_matches_shared_api_and_rejects_invalid_manifest(self):
        from contextcanon.cli import main
        manifest = self.base / "loaded.json"
        manifest.write_text(json.dumps({
            "schema": MANIFEST_SCHEMA,
            "workspaces": [{"scope": "project", "repo": "r", "control": "c",
                            "store": "s", "node_paths": list(self.paths)}],
            "unavailable": [],
        }), encoding="utf-8")
        args = ["graph", "--manifest", str(manifest), "--json", "--current",
                self.reader.address, "search", "Apply P.", "--kind", "rule"]
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            self.assertEqual(0, main(args))
        self.assertIn("Loading explicitly authorized", stderr.getvalue())
        expected = self.app.search(self.app.current_context(self.reader.address),
                                   "Apply P.", kinds=frozenset(("rule",)))
        self.assertEqual(expected, json.loads(stdout.getvalue()))
        manifest.write_text('{"schema":"invalid","schema":"duplicate"}', encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(2, main(args))


if __name__ == "__main__":
    unittest.main()
