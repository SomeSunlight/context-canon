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
    def setUp(self, *, reader_adapters=()):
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
            "ref": source("r", "Reference", "R", topic=(
                '\n## Local Topics\n\n### Reference background\n\nWhen useful:\n\n'
                'Required:\n- Resource: \x60reference.md\x60\n'
                '<!-- ctx:topic id="RT" -->\n')),
            "reader": source("b", "Reader", "B",
                             edge("Parent", "../parent", "p") + "\n\n"
                             + edge("Reference", "../ref", "r", "reference"),
                             topic=topic, adapters=reader_adapters),
        }
        for rel, content in inputs.items():
            root = self.repo / rel
            root.mkdir()
            (root / LEGACY).write_bytes(content)
        (self.repo / "reader/guide.md").write_bytes(b"# Registered guide\n")
        (self.repo / "ref/reference.md").write_bytes(b"# Informational reference\n")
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

    def test_headless_effective_context_is_resolved_without_generated_entry_files(self):
        from contextcanon.cli import main
        from unittest.mock import patch
        current = self.app.current_context(self.reader.address)
        expected = self.app.effective_context(current,self.reader.address)
        self.assertEqual({"P","B"}, {r["detail"]["id"] for r in expected["effective"]["rules"]})
        self.assertEqual(["T"], [t["detail"]["id"] for t in expected["effective"]["topics"]])
        self.assertEqual(["RT"], [t["detail"]["id"] for r in expected["effective"]["references"]
                                  for t in r["topics"]])
        self.assertEqual({"parent","reference"}, {i["edge"]["kind"] for i in expected["effective"]["imports"]})
        topic = self.app.effective_topic(current,self.reader.address,"Reader#T")
        self.assertEqual("effective", topic["applicability"])
        self.assertEqual(["resource","context-node"],[t["declaration"]["kind"] for t in topic["topic"]["targets"]])
        self.assertEqual("informational-reference",self.app.effective_topic(current,self.reader.address,"RT")["applicability"])
        with self.assertRaises(GraphError):
            self.app.effective_topic(current,self.reader.address,"not-found")
        imported = expected["effective"]["imports"][0]["target"]["address"]
        with self.assertRaises(GraphError):
            self.app.effective_context(current,imported)
        official = self.app.document_bytes(current,self.reader.address)
        # Remove the current generated entry and compatibility source, not
        # immutable history. Typed authority and its sealed accepted packages
        # must suffice, with no generation, even for byte-exact legacy output.
        for name in self.paths:
            for file in (LEGACY,"CONTEXT.md"):
                (self.repo/name/file).unlink()
        manifest = self.base/"loaded.json"
        manifest.write_text(json.dumps({"schema":MANIFEST_SCHEMA,"workspaces":[
            {"scope":"project","repo":"r","control":"c","store":"s","node_paths":list(self.paths)}],
            "unavailable":[]}),encoding="utf-8")
        prefix = ["context","--manifest",str(manifest)]
        child = self.repo/"reader"/"nested"
        child.mkdir()
        def call(args, *, binary=False):
            errors = io.StringIO()
            raw = io.BytesIO()
            out = io.TextIOWrapper(raw,encoding="utf-8") if binary else io.StringIO()
            with contextlib.chdir(child), patch("sys.stdout",out), contextlib.redirect_stderr(errors):
                code=main(prefix+args)
            out.flush()
            return code, raw.getvalue() if binary else out.getvalue(), errors.getvalue()
        code, result, err=call(["--format","json"])
        self.assertEqual(0,code,err)
        self.assertEqual(expected,json.loads(result))
        code, brief, err=call([])
        self.assertEqual(0,code,err)
        self.assertIn("Apply P.",brief)
        self.assertIn("Apply B.",brief)
        self.assertNotIn("Apply R.",brief)
        self.assertIn("Reader#T",brief)
        self.assertIn("Reference#RT",brief)
        self.assertNotIn("# Registered guide",brief)
        code, details, err=call(["--topic","T","--format","json","--expect-revision",self.reader.revision])
        self.assertEqual(0,code,err)
        self.assertEqual(topic,json.loads(details))
        target=topic["topic"]["targets"][0]["target"]["address"]
        self.assertEqual((0,b"# Registered guide\n"),call(["--read",target],binary=True)[:2])
        self.assertEqual((0,official),call(["--format","official"],binary=True)[:2])
        self.assertEqual(2,call(["--expect-revision","0"*64])[0])
        self.assertEqual(2,call(["--scope","foreign"])[0])
        self.assertEqual(2,call(["--node","../outside"])[0])
        self.assertEqual(2,call(["--read","/etc/passwd"],binary=True)[0])
        for name in self.paths:
            self.assertFalse((self.repo/name/"CONTEXT.md").exists())
            self.assertFalse((self.repo/name/LEGACY).exists())

    def test_static_export_exact_preview_packages_and_navigation(self):
        from contextcanon.static_export import export_files, publish_export, MANIFEST
        from contextcanon.cli import main
        from urllib.parse import unquote
        from unittest.mock import patch
        import re
        files, report = export_files(self.app, self.reader.address)
        selected = self.app.current_context(self.reader.address)
        self.assertEqual(self.app.context_preview_bytes(selected, self.reader.address),
                         files["effective-context.md"])
        self.assertEqual("exported", report["status"])
        self.assertEqual(2, len(report["contexts"]))
        self.assertNotIn("Apply R.", files["effective-context.md"].decode())
        self.assertIn("Informational Reference", files["README.md"].decode())
        self.assertIn("Required:", files["README.md"].decode())
        self.assertEqual((files, report), export_files(self.app, self.reader.address))
        expected = self.app.document_bytes(selected, self.reader.address)
        self.assertIn(expected, files.values())
        self.assertIn(b"# Registered guide\n", files.values())
        self.assertIn(b"# Informational reference\n", files.values())
        for name, raw in files.items():
            if name.endswith("README.md"):
                for link in re.findall(r"\]\(([^)]+)\)", raw.decode()):
                    import posixpath
                    resolved = posixpath.normpath(posixpath.join(posixpath.dirname(name), unquote(link)))
                    self.assertIn(resolved, files)
        out = self.base / "portable"
        publish_export(self.workspace, out, files)
        self.assertEqual(files, {p.relative_to(out).as_posix(): p.read_bytes()
                                 for p in out.rglob("*") if p.is_file()})
        self.assertEqual(report, json.loads((out / MANIFEST).read_bytes()))
        with self.assertRaises(FileExistsError):
            publish_export(self.workspace, out, files)
        internal = self.repo / "portable"
        with self.assertRaisesRegex(GraphError, "requires --in-project-export"):
            publish_export(self.workspace, internal, files)
        self.assertFalse(internal.exists())
        publish_export(self.workspace, internal, files, in_project=True)
        self.assertEqual(files["effective-context.md"], (internal / "effective-context.md").read_bytes())
        with self.assertRaisesRegex(GraphError, "private runtime"):
            publish_export(self.workspace, self.control / "export", files)
        with self.assertRaisesRegex(GraphError, "control or generated"):
            publish_export(self.workspace, self.repo / ".git" / "export", files, in_project=True)
        # CLI uses the same shared projection after removal of generated entries.
        from contextcanon.durable_workspace import checkpoint
        for name in self.paths:
            (self.repo / name / "CONTEXT.md").unlink()
            (self.repo / name / LEGACY).unlink()
        checkpoint(self.workspace)
        offline = self.base / "offline-export"
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.chdir(self.repo / "reader"), patch("sys.stdout", stdout), contextlib.redirect_stderr(stderr):
            code = main(["context", "--repo", str(self.repo), "--export", str(offline)])
        self.assertEqual(0, code, stderr.getvalue())
        self.assertEqual(report, json.loads(stdout.getvalue()))
        self.assertEqual(files, {p.relative_to(offline).as_posix(): p.read_bytes()
                                 for p in offline.rglob("*") if p.is_file()})

    def test_static_export_interruption_and_explicit_unknown_targets(self):
        from contextcanon.static_export import export_files, publish_export, MANIFEST, PENDING
        from contextcanon import static_export
        from unittest.mock import patch
        # An inherited Topic with a Context navigation target has no sealed
        # historical target revision; never substitute a current Node.
        parent = self.repo / "parent"
        original = (parent / NODE_FILE).read_bytes()
        node = NodeAuthority.decode(original)
        reader = NodeAuthority.decode((self.repo / "reader" / NODE_FILE).read_bytes())
        # Exercise an explicit historical unknown using the graph observation
        # already represented by the API, not by manufacturing a fake file.
        from contextcanon.domain_commands import DomainCommands
        local_topic = reader.topics[0]
        unknown_target = replace(local_topic.targets[1], locator="../ref/",
                                 target_node_id=None, target_node_name=None)
        # Add a Parent Topic targeting a different declared current Node.
        inherited = replace(local_topic, id="PT", origin_node_id=node.metadata.id,
                            origin_node_name=node.metadata.name, targets=(unknown_target,))
        changed = replace(node, metadata=replace(node.metadata, version="2"), topics=(inherited,))
        self.workspace.edit("parent", expected=ObjectRef.of(original), content=changed.encode())
        commands = DomainCommands(self.workspace)
        review = commands.review("reader", "parent",
                                 expected=ObjectRef.of((self.repo / "reader" / NODE_FILE).read_bytes()),
                                 consumer_version="2")
        commands.accept(ObjectRef(**review["review"]), actor="fixture", rationale="Explicit test adoption")
        # The consumer keeps its accepted v2 Topic. The current provider no
        # longer has that navigation; exporting the current parent must not
        # silently resolve the inherited historical target against latest.
        latest = replace(changed, metadata=replace(changed.metadata, version="3"), topics=())
        self.workspace.edit("parent", expected=ObjectRef.of(changed.encode()), content=latest.encode())
        app = ApplicationObservation.load({"project": self.workspace})
        current = next(n for n in app.contexts(app.all_loaded())["nodes"] if n["locator"] == "reader")
        files, report = export_files(app, current["address"])
        self.assertEqual("exported-incomplete", report["status"])
        self.assertTrue(any(u["intent"] == "required" for u in report["unavailable"]))
        self.assertIn("exact target unavailable", files["README.md"].decode())
        # The Reference current Context is not implicitly visited.
        self.assertEqual(2, len(report["contexts"]))
        out = self.base / "partial-export"
        original_write = static_export._write
        def interrupt(path, expected, raw):
            if path.name == MANIFEST:
                raise OSError("injected before completion")
            return original_write(path, expected, raw)
        with patch("contextcanon.static_export._write", side_effect=interrupt):
            with self.assertRaisesRegex(OSError, "injected"):
                publish_export(self.workspace, out, files)
        self.assertTrue((out / PENDING).is_file())
        self.assertFalse((out / MANIFEST).exists())
        with self.assertRaises(FileExistsError):
            publish_export(self.workspace, out, files)

    def test_bootstrap_ownership_and_legacy_adapter_guard(self):
        from contextcanon.cli import main
        from contextcanon.adapter_ownership import legacy_adapter_text
        from contextcanon.durable_workspace import checkpoint
        from contextcanon.outputs import check_outputs
        from contextcanon.parser import ContextCanonError
        from unittest.mock import patch
        reader = self.repo / "reader"
        raw = (reader / NODE_FILE).read_bytes()
        node = NodeAuthority.decode(raw)
        changed = replace(node, metadata=replace(node.metadata, adapters=("agents", "goose")))
        self.workspace.edit("reader", expected=ObjectRef.of(raw), content=changed.encode())
        checkpoint(self.workspace)
        def call(*args):
            stdout, stderr = io.StringIO(), io.StringIO()
            with contextlib.chdir(reader), patch("sys.stdout", stdout), contextlib.redirect_stderr(stderr):
                code = main(["context", "--repo", str(self.repo), *args])
            return code, stdout.getvalue(), stderr.getvalue()
        for adapter, filename in (("agents", "AGENTS.md"), ("goose", ".goosehints")):
            path = reader / filename
            self.assertEqual(2, call("--check-bootstrap", adapter)[0])
            self.assertFalse(path.exists())
            foreign = b"# User maintained instructions\n"
            path.write_bytes(foreign)
            for operation in ("--install-bootstrap", "--check-bootstrap"):
                code, _, err = call(operation, adapter)
                self.assertEqual(2, code)
                self.assertIn("unmanaged", err)
                self.assertEqual(foreign, path.read_bytes())
            path.write_bytes(legacy_adapter_text(adapter, False).encode())
            self.assertEqual(2, call("--check-bootstrap", adapter)[0])
            code, _, err = call("--install-bootstrap", adapter)
            self.assertEqual(0, code, err)
            installed = path.read_bytes()
            self.assertIn(b"contextcanon context --repo ROOT --node NODE", installed)
            self.assertNotIn(str(self.repo).encode(), installed)
            self.assertNotIn(b"Apply B.", installed)
            self.assertEqual(0, call("--check-bootstrap", adapter)[0])
            self.assertEqual(0, call("--install-bootstrap", adapter)[0])
            self.assertEqual(installed, path.read_bytes())
            path.unlink()
        # Exercise legacy publication in a separate unconverted repository;
        # the typed authority must never be disabled to run a legacy test.
        legacy_repo = self.base / "legacy-adapters"
        legacy_repo.mkdir()
        (legacy_repo / ".git").mkdir()
        reader = legacy_repo
        (reader / LEGACY).write_bytes(source("legacy", "Legacy", "L").replace(
            b'version="1" -->', b'version="1" adapters="agents,goose" -->', 1))
        compiled = Compiler(legacy_repo).compile(reader)
        write_outputs(compiled)
        for filename in ("AGENTS.md", ".goosehints"):
            (reader / filename).unlink()
        for filename in ("AGENTS.md", ".goosehints"):
            path = reader / filename
            path.write_bytes(b"Foreign adapter\n")
            official_before = (reader / "CONTEXT.md").read_bytes()
            for operation in (write_outputs, check_outputs):
                with self.assertRaisesRegex(ContextCanonError, "unmanaged harness adapter"):
                    operation(compiled)
            self.assertEqual(b"Foreign adapter\n", path.read_bytes())
            self.assertEqual(official_before, (reader / "CONTEXT.md").read_bytes())
            path.unlink()
        write_outputs(compiled)
        self.assertEqual([], check_outputs(compiled))
        (reader / "STATE.md").write_text("State matters.\n", encoding="utf-8")
        updated = Compiler(legacy_repo).compile(reader)
        self.assertIn("changed AGENTS.md", check_outputs(updated))
        write_outputs(updated)
        self.assertEqual([], check_outputs(updated))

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
        all_required = [e for e in all_edges if e["kind"] == "requires"]
        self.assertEqual(3, len(all_required))
        local_topic = app.lookup(current, "T")["nodes"][0]["address"]
        nav = [e for e in all_required if e["source"] == local_topic]
        self.assertEqual(2, len(nav))
        ref_topic = app.lookup(current, "RT")["nodes"][0]
        self.assertEqual("accepted-reference", ref_topic["role"])
        self.assertEqual(1, sum(e["source"] == ref_topic["address"] for e in all_required))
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
