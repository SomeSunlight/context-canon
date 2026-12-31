"""I1 durable workspace receipt, recovery, scope and Reference regressions."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from contextcanon.compiler import Compiler
from contextcanon.outputs import write_outputs
from contextcanon.package import artifact_files
from contextcanon.snapshot_engine import LocalObjectStore, ObjectRef
from contextcanon.typed_nodes import NODE_FILE, NodeAuthority, TypedNodeError
from contextcanon.typed_workspace import (
    ACTIVE, LEGACY, LOCK, RECEIPT, TypedWorkspace,
)
from contextcanon import typed_workspace


def source(identity, name, rule, imports="", topic="", *, adapters=()):
    configured = ' adapters="' + ",".join(adapters) + '"' if adapters else ""
    return (f'# {name}\n<!-- ctx:node id="{identity}" name="{name}" version="1"{configured} -->\n\n'
            + ("## Context Imports\n\n" + imports + "\n\n" if imports else "")
            + f'## Local Rules\n\n- **{rule}:** Apply {rule}.\n'
              f'  Why: Regression fixture.\n  <!-- ctx:rule id="{rule}" -->\n'
            + topic).encode()


def edge(name, path, identity, relationship="parent"):
    return (f'- [{name}]({path}/) — \x601\x60 — \x60relationship={relationship}\x60\n'
            f'  <!-- ctx:source id="{identity}" version="1" -->')


class TypedWorkspaceTests(unittest.TestCase):
    def test_short_ids_survive_removal_and_refuse_collisions(self):
        from contextcanon.domain_commands import DomainCommands
        from contextcanon.typed_nodes import ShortId
        from contextcanon.application_api import ApplicationObservation
        w = self.activate()
        path = self.repo / "parent"
        def read():
            nodes, revisions = w.read_authorities()
            return nodes[path], revisions[path]

        node, rev = read()
        self.assertNotIn(b"short_ids:", node.encode())
        initial = replace(node.rules[0], id="ONB-0F2AC9BA30B8")
        w.edit("parent", expected=rev, content=replace(node, rules=(initial,)).encode())
        cmd = DomainCommands(w)
        fields = dict(title="Test", statement="Do this", why="Try it", group="Test")
        first, _ = cmd.create_rule("parent", expected=read()[1], **fields)
        node, rev = read()
        self.assertEqual((ShortId(1, "rule", initial.id), ShortId(2, "rule", first)), node.short_ids)
        conflicting = replace(node, short_ids=(*node.short_ids, ShortId(2, "topic", "other")))
        with self.assertRaisesRegex(TypedNodeError, "Conflicting short ID #2"):
            conflicting.encode()
        with self.assertRaisesRegex(TypedNodeError, "reserved"):
            w.edit("parent", expected=rev, content=replace(node, short_ids=()).encode())
        w.edit("parent", expected=rev, content=replace(node, rules=(initial,)).encode())
        with self.assertRaisesRegex(TypedNodeError, "reserved"):
            cmd.put_rule("parent", expected=read()[1], rule_id=first, create=True, **fields)
        second, _ = cmd.create_rule("parent", expected=read()[1], **fields)
        cmd.put_rule("parent", expected=read()[1], rule_id=second, **{**fields, "title":"Renamed"})
        node, rev = read()
        self.assertEqual(ShortId(3, "rule", second), node.short_ids[-1])
        app = ApplicationObservation.load({"demo": self.open()})
        self.assertEqual("unknown", app.lookup(app.all_loaded(), "#2")["status"])
        hit = app.lookup(app.all_loaded(), "#3")
        self.assertEqual("unique", hit["status"])
        self.assertEqual("Renamed", hit["nodes"][0]["label"])
        self.assertEqual(hit["nodes"], app.lookup(app.all_loaded(), "p#3")["nodes"])

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="ccw-")
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve()
        self.repo = self.base / "r"
        self.control = self.base / "c"
        self.objects = self.base / "s"
        for p in (self.repo, self.control, self.objects):
            p.mkdir()
        (self.repo / ".git").mkdir()
        self.paths = ("parent", "ref", "reader", "descendant")
        self.originals = {
            "parent": source("p", "Parent", "P"),
            "ref": source("r", "Reference", "R", topic=(
                '\n## Local Topics\n\n### Background\n\nWhen useful:\n\n'
                'Required:\n- Resource: \x60guide.md\x60\n- Resource: \x60alpha.md\x60\n'
                '<!-- ctx:topic id="RT" -->\n')),
            "reader": source("b", "Reader", "B",
                             edge("Parent", "../parent", "p") + "\n\n"
                             + edge("Reference", "../ref", "r", "reference")),
            "descendant": source("d", "Descendant", "D", edge("Reader", "../reader", "b")),
        }
        for path, content in self.originals.items():
            root = self.repo / path
            root.mkdir()
            (root / LEGACY).write_bytes(content)
        (self.repo / "ref/guide.md").write_bytes(b"# Informational guide\n")
        (self.repo / "ref/alpha.md").write_bytes(b"# Additional guide\n")
        compiler = Compiler(self.repo)
        self.expected = {p: compiler.compile(self.repo / p) for p in self.paths}
        for c in self.expected.values():
            write_outputs(c)

    def open(self, paths=None):
        return TypedWorkspace(self.repo, self.control, LocalObjectStore(self.objects),
                              node_paths=self.paths if paths is None else paths)

    def activate(self):
        w = self.open()
        w.prepare()
        w.activate()
        return self.open()  # restart from disk, no in-memory conversion state

    def test_explicit_cli_lifecycle_guards_legacy_onboarding_and_build(self):
        import contextlib
        import io
        import json
        from contextcanon.cli import main
        from contextcanon.parser import parse_node, ContextCanonError
        manifest = self.base / "loaded.json"
        manifest.write_text(json.dumps({"schema": "contextcanon/loaded-workspaces/v1",
            "workspaces": [{"scope": "fixture", "repo": self.repo.name, "control": self.control.name,
                            "store": self.objects.name, "node_paths": list(self.paths)}],
            "unavailable": []}), encoding="utf-8")
        prefix = ["typed", "--manifest", str(manifest), "--scope", "fixture"]

        def run(args):
            stdout, stderr = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                code = main(args)
            return code, stdout.getvalue(), stderr.getvalue()

        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                main(prefix + ["prepare"])
        code, output, error = run(prefix + ["prepare", "--disposable"])
        self.assertEqual(0, code, error)
        self.assertEqual("prepared", json.loads(output)["status"])
        for rel, original in self.originals.items():
            self.assertEqual(original, (self.repo / rel / LEGACY).read_bytes())
            self.assertFalse((self.repo / rel / NODE_FILE).exists())
        self.assertEqual(0, run(prefix + ["activate", "--disposable"])[0])
        exact = {rel: (self.repo / rel / NODE_FILE).read_bytes() for rel in self.paths}
        for args in (["build", str(self.repo), "--all"],
                     ["onboard", "init", str(self.repo)],
                     ["resource", "register", str(self.repo)]):
            code, output, error = run(args)
            self.assertNotEqual(0, code)
            self.assertIn("legacy authoring/build is disabled", output + error)
        with self.assertRaisesRegex(ContextCanonError, "legacy authoring/build is disabled"):
            parse_node(self.repo / "reader", self.repo)
        self.assertEqual(exact, {rel: (self.repo / rel / NODE_FILE).read_bytes() for rel in self.paths})
        self.assertEqual(0, run(prefix + ["rollback-activation", "--disposable"])[0])
        for rel, original in self.originals.items():
            self.assertEqual(original, (self.repo / rel / LEGACY).read_bytes())
            self.assertFalse((self.repo / rel / NODE_FILE).exists())
            self.assertEqual(artifact_files(self.expected[rel]),
                             artifact_files(Compiler(self.repo).compile(self.repo / rel)))

    def test_reopen_exact_reference_semantics_and_offline_binding(self):
        w = self.activate()
        for p, c in w.build().items():
            self.assertEqual(artifact_files(self.expected[p.name]), artifact_files(c))
        reader = w.build()[self.repo / "reader"]
        descendant = w.build()[self.repo / "descendant"]
        self.assertEqual({"P"}, {r.id for r in reader.inherited_rules})
        self.assertEqual({"B", "P"}, {r.id for r in descendant.inherited_rules})
        self.assertIn("Informational Topics", reader.official_markdown)
        self.assertNotIn("Informational Topics", descendant.official_markdown)
        self.assertTrue(any(path.endswith("guide.md") for path in reader.resources))
        self.assertFalse(any(path.endswith("guide.md") for path in descendant.resources))
        authorities, revisions = w.read_authorities()
        ref = self.repo / "ref"
        current = authorities[ref]
        changed = replace(current, rules=(replace(current.rules[0], statement="Changed reference."),))
        w.edit("ref", expected=revisions[ref], content=changed.encode())
        self.assertEqual(artifact_files(reader), artifact_files(w.build()[self.repo / "reader"]))
        # Lower-level compilation of the reader alone needs no live provider.
        receipt = w._receipt()
        with patch("contextcanon.compiler.parse_node", side_effect=AssertionError("legacy parser")), \
             patch("contextcanon.compiler.load_package", side_effect=AssertionError("legacy package")):
            offline = Compiler(self.repo, node_authorities={self.repo / "reader": authorities[self.repo / "reader"]},
                               package_resolver=w._resolver(receipt))
            self.assertEqual(artifact_files(reader), artifact_files(offline.compile(self.repo / "reader")))

    def test_sealed_presentation_only_permits_exact_permutations(self):
        from contextcanon.snapshot_packages import resolve_package, resolve_presentation, seal_presentation
        from contextcanon.snapshot_engine import SnapshotError
        import json
        w = self.activate()
        receipt = w._receipt()
        registration = next(p for p in receipt.packages
                            if p.consumer == "reader" and p.binding.node_id == "r")
        package, _ = resolve_package(w.store, registration.revision, registration.binding)
        presented = resolve_presentation(w.store, registration.presentation, package)
        self.assertNotEqual(package.topics[0].targets, presented.topics[0].targets)
        self.assertEqual(["guide.md", "alpha.md"],
                         [Path(t.locator).name for t in presented.topics[0].targets])
        bad_topic = replace(presented.topics[0], condition="Different meaning")
        with self.assertRaises(SnapshotError):
            seal_presentation(w.store, package, replace(presented, topics=(bad_topic,)))
        data = json.loads(w.store.read(registration.presentation))
        data["target_order"][0] = [0, 0]
        raw = (json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n").encode()
        with self.assertRaisesRegex(SnapshotError, "exact permutation"):
            resolve_presentation(w.store, w.store.put(raw), package)

    def test_atomic_edit_stale_precondition_direct_edits_and_recovery(self):
        w = self.activate()
        path = self.repo / "reader" / NODE_FILE
        original = path.read_bytes()
        before = ObjectRef.of(original)
        node = NodeAuthority.decode(original)
        edited = replace(node, rules=(replace(node.rules[0], statement="New rule."),))
        record = w.edit("reader", expected=before, content=edited.encode())
        self.assertEqual(before, record.previous)
        self.assertEqual(ObjectRef.of(path.read_bytes()), record.replacement)
        self.assertTrue((self.control / ("edit-" + record.record.sha256 + ".json")).is_file())
        with self.assertRaisesRegex(TypedNodeError, "Stale"):
            self.open().edit("reader", expected=before, content=original)
        with self.assertRaisesRegex(TypedNodeError, "Changed or unknown"):
            self.open().rollback_activation()
        with self.assertRaisesRegex(TypedNodeError, "outside authorized scope"):
            self.open().edit("../outside", expected=before, content=original)
        # Direct edits converge through the same fresh validation and compile.
        direct = replace(edited, rules=(replace(edited.rules[0], statement="Direct edit."),))
        path.write_bytes(direct.encode())
        self.assertEqual("Direct edit.", self.open().build()[path.parent].local_rules[0].statement)
        with self.assertRaisesRegex(TypedNodeError, "Stale"):
            self.open().restore_edit("reader", expected=record.replacement, revision=before)
        self.open().restore_edit("reader", expected=ObjectRef.of(direct.encode()), revision=before)
        self.assertEqual(original, path.read_bytes())
        self.open().rollback_activation()
        for p, content in self.originals.items():
            self.assertEqual(content, (self.repo / p / LEGACY).read_bytes())
            self.assertFalse((self.repo / p / NODE_FILE).exists())
        self.assertTrue((self.control / RECEIPT).is_file())
        self.assertFalse((self.control / ACTIVE).exists())
        with self.assertRaisesRegex(TypedNodeError, "not active"):
            self.open().build()

    def test_interrupted_activation_resume_and_interrupted_rollback(self):
        w = self.open()
        prepared = w.prepare()
        self.assertEqual(prepared, self.open()._receipt())
        self.assertFalse((self.control / ACTIVE).exists())
        for p in self.paths:
            self.assertFalse((self.repo / p / NODE_FILE).exists())
        original_write = typed_workspace._write

        def fail_projection(path, expected, content):
            if path.name == LEGACY:
                raise OSError("simulated interruption")
            return original_write(path, expected, content)

        with patch("contextcanon.typed_workspace._write", side_effect=fail_projection):
            with self.assertRaisesRegex(OSError, "interruption"):
                w.activate()
        self.assertFalse((self.control / ACTIVE).exists())
        with self.assertRaisesRegex(TypedNodeError, "not active"):
            self.open().build()
        self.open().activate()
        self.assertTrue((self.control / ACTIVE).is_file())
        with patch("contextcanon.typed_workspace._write", side_effect=fail_projection):
            with self.assertRaisesRegex(OSError, "interruption"):
                self.open().rollback_activation()
        self.assertFalse((self.control / ACTIVE).exists())
        self.open().rollback_activation()
        for p, content in self.originals.items():
            self.assertEqual(content, (self.repo / p / LEGACY).read_bytes())

    def test_preflight_conflict_scope_lock_and_receipt_integrity(self):
        w = self.open()
        w.prepare()
        path = self.repo / "reader" / LEGACY
        path.write_bytes(b"Unknown external edit")
        with self.assertRaisesRegex(TypedNodeError, "Changed or unknown"):
            w.activate()
        self.assertFalse((self.repo / "descendant" / NODE_FILE).exists())
        path.write_bytes(self.originals["reader"])
        w.activate()
        with self.assertRaisesRegex(TypedNodeError, "authorized Node scope"):
            self.open(("reader",)).build()
        (self.control / LOCK).mkdir()
        with self.assertRaisesRegex(TypedNodeError, "locked"):
            self.open().build()
        (self.control / LOCK).rmdir()
        authority = self.repo / "reader" / NODE_FILE
        node = NodeAuthority.decode(authority.read_bytes())
        changed = replace(node, sources=(), accepted_local=())
        authority.write_bytes(changed.encode())
        with self.assertRaisesRegex(TypedNodeError, "separate reviewed operation"):
            self.open().build()

    def test_receipt_and_marker_corruption_refuse_to_open(self):
        w = self.activate()
        marker = self.control / ACTIVE
        old = marker.read_bytes()
        marker.write_bytes(b"{}")
        with self.assertRaisesRegex(TypedNodeError, "activation receipt differs"):
            self.open().build()
        marker.write_bytes(old)
        receipt = self.control / RECEIPT
        receipt.write_bytes(b"{}")
        with self.assertRaises(ValueError):
            self.open().build()

    def test_redirected_node_path_is_rejected(self):
        outside = self.base / "outside"
        outside.mkdir()
        link = self.repo / "alias"
        try:
            link.symlink_to(outside, target_is_directory=True)
        except OSError as exc:
            self.skipTest(f"Symlink privilege unavailable: {exc}")
        with self.assertRaisesRegex(TypedNodeError, "Redirected"):
            self.open(("alias",))


if __name__ == "__main__":
    unittest.main()
