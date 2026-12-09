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
