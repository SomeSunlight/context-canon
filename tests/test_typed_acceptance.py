"""Real typed domain mutations and explicit acceptance recovery, no publication."""
from dataclasses import replace
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

from contextcanon.compiler import Compiler
from contextcanon.domain_commands import DomainCommands
from contextcanon.outputs import write_outputs
from contextcanon.package import artifact_files
from contextcanon.snapshot_engine import LocalObjectStore, ObjectRef
from contextcanon.typed_acceptance import STATE
from contextcanon.typed_nodes import NODE_FILE, NodeAuthority, TypedNodeError
from contextcanon.typed_workspace import LEGACY, TypedWorkspace
from contextcanon.model import TopicTarget
from contextcanon import typed_acceptance

from tests.test_typed_workspace import source, edge


class TypedAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="cca-")
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve()
        self.repo, self.control, self.store = (self.base / p for p in ("r", "c", "s"))
        for root in (self.repo, self.control, self.store):
            root.mkdir()
        (self.repo / ".git").mkdir()
        self.paths = ("parent", "ref", "reader", "other", "diamond")
        inputs = {
            "parent": source("p", "Parent", "P"),
            "ref": source("r", "Reference", "R"),
            "reader": source("b", "Reader", "B",
                             edge("Parent", "../parent", "p") + "\n\n"
                             + edge("Reference", "../ref", "r", "reference")),
            "other": source("o", "Other", "O", edge("Parent", "../parent", "p")),
            "diamond": source("d", "Diamond", "D", edge("Reader", "../reader", "b") + "\n\n"
                              + edge("Other", "../other", "o")),
        }
        for rel, content in inputs.items():
            root = self.repo / rel
            root.mkdir()
            (root / LEGACY).write_bytes(content)
        compiler = Compiler(self.repo)
        for rel in self.paths:
            write_outputs(compiler.compile(self.repo / rel))
        self.workspace = self.open()
        self.workspace.prepare()
        self.workspace.activate()
        self.api = DomainCommands(self.workspace)
        self.before = self.workspace.build()

    def open(self):
        return TypedWorkspace(self.repo, self.control, LocalObjectStore(self.store),
                              node_paths=self.paths)

    def raw(self, path):
        return (self.repo / path / NODE_FILE).read_bytes()

    def rev(self, path):
        return ObjectRef.of(self.raw(path))

    def change_provider(self, path="parent", version="2", statement="Changed provider wording."):
        node = NodeAuthority.decode(self.raw(path))
        changed = replace(node, metadata=replace(node.metadata, version=version),
                          rules=(replace(node.rules[0], statement=statement),))
        self.workspace.edit(path, expected=self.rev(path), content=changed.encode())

    def review(self, provider="parent", version="2"):
        return self.api.review("reader", provider, expected=self.rev("reader"),
                               consumer_version=version)

    def accept(self, review):
        return self.api.accept(ObjectRef(**review["review"]), actor="fixture owner",
                               rationale="Review the exact candidate")

    def test_review_accept_reopen_and_independent_consumers(self):
        self.change_provider()
        before = self.raw("reader")
        old_other = artifact_files(self.before[self.repo / "other"])
        old_generated = (self.repo / "reader" / "CONTEXT.md").read_bytes()
        reviewed = self.review()
        self.assertEqual("reviewed-not-accepted", reviewed["status"])
        self.assertEqual(before, self.raw("reader"))
        self.assertFalse((self.control / STATE).exists())
        self.assertTrue(any(e["category"] == "rule" for e in reviewed["effect"]["entries"]))
        self.assertEqual(reviewed, self.review())  # deterministic sealed review
        result = self.accept(reviewed)
        self.assertEqual("accepted", result["status"])
        built = self.open().build()
        self.assertEqual("Changed provider wording.", built[self.repo / "reader"].inherited_rules[0].statement)
        self.assertEqual(old_other, artifact_files(built[self.repo / "other"]))
        self.assertEqual(old_generated, (self.repo / "reader" / "CONTEXT.md").read_bytes())
        # No silent revert to an earlier authorized vector.
        after = self.raw("reader")
        (self.repo / "reader" / NODE_FILE).write_bytes(before)
        with self.assertRaisesRegex(TypedNodeError, "separate reviewed"):
            self.open().build()
        (self.repo / "reader" / NODE_FILE).write_bytes(after)
        with self.assertRaisesRegex(TypedNodeError, "Stale or foreign review"):
            self.accept(reviewed)
        with self.assertRaisesRegex(TypedNodeError, "history exists"):
            self.open().rollback_activation()
        # A second independent decision extends the chain.
        self.change_provider("ref", "2", "Reference-only wording.")
        ref_review = self.review("ref", "3")
        self.accept(ref_review)
        rebuilt = self.open().build()[self.repo / "reader"]
        self.assertEqual("3", rebuilt.metadata.version)
        self.assertEqual(["P"], [r.id for r in rebuilt.inherited_rules])
        self.assertEqual("Reference-only wording.", rebuilt.source_packages[1].rules[0].statement)
        # Ordinary authoring still works after acceptance.
        result = DomainCommands(self.open()).put_rule(
            "reader", expected=self.rev("reader"), rule_id="B", title="B",
            statement="Edited local rule.", why="Reason.", group="General")
        self.assertEqual(self.rev("reader"), ObjectRef(**result["replacement"]))
        self.assertEqual("Edited local rule.", self.open().build()[self.repo / "reader"].local_rules[0].statement)

    def test_diamond_conflict_rejects_partial_acceptance_without_pin_changes(self):
        from contextcanon.parser import ContextCanonError
        self.change_provider()
        old_diamond = self.raw("diamond")
        old_compiled = artifact_files(self.before[self.repo / "diamond"])
        reviewed = self.review()
        self.accept(reviewed)
        state_before = (self.control / STATE).read_bytes()
        with self.assertRaisesRegex(ContextCanonError, "multiple composition paths|conflicting inherited Rule"):
            self.api.review("diamond", "reader", expected=self.rev("diamond"),
                            consumer_version="2")
        self.assertEqual(state_before, (self.control / STATE).read_bytes())
        self.assertEqual(old_diamond, self.raw("diamond"))
        self.assertEqual(old_compiled, artifact_files(self.open().build()[self.repo / "diamond"]))
        # The same shared normative origin is deduplicated, never chosen by order.
        self.assertEqual(1, sum(r.id == "P" for r in self.open().build()[self.repo / "diamond"].inherited_rules))

    def prepare_compatible_diamond(self):
        self.change_provider()
        self.accept(self.review())
        self.accept(self.api.review("other", "parent", expected=self.rev("other"),
                                    consumer_version="2"))

    def test_coordinated_diamond_review_recovery_and_history(self):
        from contextcanon.parser import ContextCanonError
        self.prepare_compatible_diamond()
        old = self.raw("diamond")
        old_artifacts = {p: artifact_files(c) for p, c in self.open().build().items()}
        state = (self.control / STATE).read_bytes()
        for provider in ("reader", "other"):
            with self.assertRaisesRegex(ContextCanonError, "multiple composition paths|conflicting inherited Rule"):
                self.api.review("diamond", provider, expected=self.rev("diamond"), consumer_version="2")
        with self.assertRaisesRegex(TypedNodeError, "Duplicate coordinated"):
            self.api.review_group("diamond", ("reader", "reader"),
                                  expected=self.rev("diamond"), consumer_version="2")
        def review(providers):
            return self.api.review_group("diamond", providers,
                                         expected=self.rev("diamond"), consumer_version="2")
        reviewed = review(("reader", "other"))
        self.assertEqual(reviewed, review(("other", "reader")))
        self.assertEqual(2, len(reviewed["candidates"]))
        self.assertEqual(old, self.raw("diamond"))
        self.assertEqual(state, (self.control / STATE).read_bytes())
        # Same durable pending protocol as a single-pin review.
        real_write = typed_acceptance._write
        def fail_commit(path, expected, content):
            if path.name == NODE_FILE:
                raise OSError("interruption before authority commit")
            return real_write(path, expected, content)
        with patch("contextcanon.typed_acceptance._write", side_effect=fail_commit):
            with self.assertRaises(OSError):
                self.accept(reviewed)
        self.assertEqual(old, self.raw("diamond"))
        with self.assertRaisesRegex(TypedNodeError, "pending"):
            self.open().build()
        self.assertEqual("cancelled", DomainCommands(self.open()).cancel()["status"])
        self.assertEqual(state, (self.control / STATE).read_bytes())
        with patch("contextcanon.typed_acceptance._write", side_effect=fail_commit):
            with self.assertRaises(OSError):
                self.accept(reviewed)
        result = DomainCommands(self.open()).recover()
        self.assertEqual(2, len(result["bindings"]))
        current = self.open().build()
        rules = [r for r in current[self.repo / "diamond"].inherited_rules if r.id == "P"]
        self.assertEqual(1, len(rules))
        self.assertEqual("Changed provider wording.", rules[0].statement)
        for p in current:
            if p != self.repo / "diamond":
                self.assertEqual(old_artifacts[p], artifact_files(current[p]))
        self.assertEqual("2", current[self.repo / "diamond"].metadata.version)
        # Group history and later singleton decisions replay together.
        self.change_provider("ref", "2", "Reference change.")
        self.accept(self.review("ref", "3"))
        self.assertEqual("2", self.open().build()[self.repo / "diamond"].metadata.version)

    def test_group_review_cli_and_stale_vector(self):
        import contextlib
        import io
        import json
        from contextcanon.cli import main
        self.prepare_compatible_diamond()
        expected = self.rev("diamond")
        manifest = self.base / "loaded.json"
        manifest.write_text(json.dumps({"schema": "contextcanon/loaded-workspaces/v1",
            "workspaces": [{"scope": "fixture", "repo": "r", "control": "c",
                            "store": "s", "node_paths": list(self.paths)}],
            "unavailable": []}), encoding="utf-8")
        args = ["typed", "--manifest", str(manifest), "--scope", "fixture", "review-group",
                "diamond", "--provider", "reader", "--provider", "other",
                "--expected-sha256", expected.sha256, "--expected-size", str(expected.size),
                "--consumer-version", "2"]
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            result = main(args)
        self.assertEqual(0, result, stderr.getvalue())
        reviewed = json.loads(stdout.getvalue())
        expected_review = self.api.review_group("diamond", ("other", "reader"),
                                                 expected=expected, consumer_version="2")
        self.assertEqual(json.loads(json.dumps(expected_review)), reviewed)
        self.change_provider("reader", "3", "Changed local consumer wording.")
        with self.assertRaisesRegex(TypedNodeError, "Stale review"):
            self.accept(reviewed)
        self.assertEqual(expected, self.rev("diamond"))

    def test_stale_review_and_version_reuse_refused(self):
        self.change_provider(version="1")
        with self.assertRaisesRegex(TypedNodeError, "reused"):
            self.review()
        self.change_provider(version="2")
        review = self.review()
        self.api.put_rule("other", expected=self.rev("other"), rule_id="O", title="O",
                          statement="Changed unrelated authority.", why="Reason.", group="General")
        with self.assertRaisesRegex(TypedNodeError, "Stale review"):
            self.accept(review)
        self.assertFalse((self.control / STATE).exists())
        self.assertEqual("1", NodeAuthority.decode(self.raw("reader")).metadata.version)

    def test_interrupted_acceptance_resume_and_cancel(self):
        self.change_provider()
        before = self.raw("reader")
        review = self.review()
        real_write = typed_acceptance._write

        def fail_final(path, expected, content):
            if path.name == STATE and expected is not None:
                raise OSError("simulated final marker interruption")
            return real_write(path, expected, content)

        with patch("contextcanon.typed_acceptance._write", side_effect=fail_final):
            with self.assertRaisesRegex(OSError, "interruption"):
                self.accept(review)
        self.assertNotEqual(before, self.raw("reader"))
        with self.assertRaisesRegex(TypedNodeError, "pending"):
            self.open().build()
        self.assertEqual("cancelled", DomainCommands(self.open()).cancel()["status"])
        self.assertEqual(before, self.raw("reader"))
        self.open().build()
        # Interrupt again at the same boundary and finish explicitly.
        def fail_commit(path, expected, content):
            if path.name == NODE_FILE:
                raise OSError("simulated authority interruption")
            return real_write(path, expected, content)
        with patch("contextcanon.typed_acceptance._write", side_effect=fail_commit):
            with self.assertRaisesRegex(OSError, "interruption"):
                self.accept(review)
        self.assertEqual(before, self.raw("reader"))
        self.assertEqual("accepted", DomainCommands(self.open()).recover()["status"])
        self.assertEqual("2", self.open().build()[self.repo / "reader"].metadata.version)

    def test_unknown_pending_bytes_never_overwritten(self):
        self.change_provider()
        review = self.review()
        real_write = typed_acceptance._write
        def fail(path, expected, content):
            if path.name == NODE_FILE:
                raise OSError("interruption")
            return real_write(path, expected, content)
        with patch("contextcanon.typed_acceptance._write", side_effect=fail):
            with self.assertRaises(OSError):
                self.accept(review)
        target = self.repo / "reader" / NODE_FILE
        target.write_bytes(b"unrecognized outside edit")
        for operation in (DomainCommands(self.open()).recover, DomainCommands(self.open()).cancel):
            with self.assertRaisesRegex(TypedNodeError, "unknown consumer bytes"):
                operation()
        self.assertEqual(b"unrecognized outside edit", target.read_bytes())

    def test_cli_review_and_accept_share_domain_commands(self):
        import contextlib
        import io
        import json
        from contextcanon.cli import main
        manifest = self.base / "loaded.json"
        manifest.write_text(json.dumps({"schema": "contextcanon/loaded-workspaces/v1",
            "workspaces": [{"scope": "fixture", "repo": "r", "control": "c",
                            "store": "s", "node_paths": list(self.paths)}],
            "unavailable": []}), encoding="utf-8")
        prefix = ["typed", "--manifest", str(manifest), "--scope", "fixture"]
        self.change_provider()
        expected = self.rev("reader")
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            self.assertEqual(0, main(prefix + ["review", "reader", "parent",
                "--expected-sha256", expected.sha256, "--expected-size", str(expected.size),
                "--consumer-version", "2"]))
        reviewed = json.loads(stdout.getvalue())
        self.assertEqual(json.loads(json.dumps(self.review())), reviewed)
        ref = reviewed["review"]
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(0, main(prefix + ["accept", "--review-sha256", ref["sha256"],
                "--review-size", str(ref["size"]), "--actor", "fixture owner",
                "--rationale", "Explicit CLI decision"]))
        self.assertEqual("accepted", json.loads(stdout.getvalue())["status"])
        self.assertEqual("2", self.open().build()[self.repo / "reader"].metadata.version)

    def test_register_resources_preserves_existing_ids_and_shared_locator(self):
        root = self.repo / "reader"
        (root / "guide.md").write_bytes(b"# Guide\n")
        (root / "other.md").write_bytes(b"# Other\n")
        for tid, targets in (
            ("T1", (TopicTarget("resource", "guide.md", "required", resource_id="GUIDE"),
                    TopicTarget("resource", "other.md", "optional"))),
            ("T2", (TopicTarget("resource", "guide.md", "optional"),
                    TopicTarget("resource", "other.md", "required"))),
        ):
            self.api.put_topic("reader", expected=self.rev("reader"), topic_id=tid,
                               title=tid, condition="When useful", targets=targets, create=True)
        revision = self.rev("reader")
        registered = self.api.register_resources("reader", expected=revision)
        self.assertEqual("registered", registered["status"])
        self.assertEqual(1, len(registered["added"]))
        node = NodeAuthority.decode(self.raw("reader"))
        ids = {t.locator: {target.resource_id for topic in node.topics
                            for target in topic.targets if target.locator == t.locator}
               for topic in node.topics for t in topic.targets}
        self.assertEqual({"guide.md": {"GUIDE"}, "other.md": set(registered["added"])}, ids)
        self.assertEqual("unchanged", self.api.register_resources(
            "reader", expected=self.rev("reader"))["status"])
        with self.assertRaisesRegex(TypedNodeError, "Stale"):
            self.api.register_resources("reader", expected=revision)

    def test_domain_authoring_and_normative_exceptions(self):
        self.api.put_rule("reader", expected=self.rev("reader"), rule_id="NEW", title="New",
                          statement="Do this.", why="Reason.", group="General", create=True)
        with self.assertRaisesRegex(TypedNodeError, "unused ID"):
            self.api.put_rule("reader", expected=self.rev("reader"), rule_id="NEW", title="New",
                              statement="Do this.", why="Reason.", group="General", create=True)
        (self.repo / "reader" / "guide.md").write_bytes(b"# Guide\n")
        self.api.put_topic("reader", expected=self.rev("reader"), topic_id="T", title="Read",
                           condition="When useful", targets=(TopicTarget("resource", "guide.md", "required",
                                                                         resource_id="GUIDE"),), create=True)
        with self.assertRaisesRegex(TypedNodeError, "normative"):
            self.api.set_exception("reader", expected=self.rev("reader"), target_node_id="r",
                                   target_rule_id="R", kind="remove", why="Not normative.")
        self.api.set_exception("reader", expected=self.rev("reader"), target_node_id="p",
                               target_rule_id="P", kind="override", statement="Local exception.",
                               why="Local reason.")
        compiled = self.open().build()[self.repo / "reader"]
        self.assertEqual("Local exception.", compiled.inherited_rules[0].statement)
        self.api.set_exception("reader", expected=self.rev("reader"), target_node_id="p",
                               target_rule_id="P", kind="remove", why="Local reason.")
        self.assertEqual([], self.open().build()[self.repo / "reader"].inherited_rules)
        self.api.clear_exception("reader", expected=self.rev("reader"), target_node_id="p", target_rule_id="P")
        self.assertEqual(["P"], [r.id for r in self.open().build()[self.repo / "reader"].inherited_rules])
        self.assertEqual(1, len(self.open().build()[self.repo / "reader"].local_topics))


    def test_explicit_unaccepted_review_survives_restore(self):
        from contextcanon.durable_workspace import checkpoint, restore_checkpoint, _load_checkpoint
        self.change_provider()
        w = self.workspace
        checkpoint(w)
        old = self.raw("reader")
        scratch = ObjectRef(**self.api.review("reader", "parent", expected=self.rev("reader"),
                                              consumer_version="3")["review"])
        api = DomainCommands(w, project_owned=True)
        reviewed = api.review("reader", "parent", expected=self.rev("reader"), consumer_version="2")
        ref = ObjectRef(**reviewed["review"])
        self.assertEqual("reviewed-not-accepted", reviewed["status"])
        self.assertEqual(old, self.raw("reader"))
        self.assertEqual(reviewed, api.review("reader", "parent", expected=self.rev("reader"), consumer_version="2"))
        self.assertNotIn(scratch, _load_checkpoint(self.repo)[3])
        fresh = restore_checkpoint(self.repo, self.base / "retained-review")
        restored = TypedWorkspace(self.repo, Path(fresh["control"]), LocalObjectStore(Path(fresh["store"])),
                                  node_paths=self.paths)
        self.assertEqual(w.store.read(ref), restored.store.read(ref))
        self.assertEqual(old, self.raw("reader"))
        self.assertEqual("accepted", DomainCommands(restored, project_owned=True).accept(
            ref, actor="fixture", rationale="Explicit separate acceptance")["status"])
        self.assertEqual("2", restored.build()[self.repo / "reader"].metadata.version)

    def test_durable_reviewed_acceptance_resume_and_cancel(self):
        from contextcanon.durable_workspace import checkpoint, restore_checkpoint, DIRECTORY, INDEX
        from contextcanon.durable_transaction import recover_write
        self.change_provider()
        w=self.workspace
        first=checkpoint(w)
        review=self.review()
        ref=ObjectRef(**review["review"])
        api=DomainCommands(w,project_owned=True)
        old=self.raw("reader")
        actual_write=typed_acceptance._write
        def fail(path, expected, content):
            # An existing state file after cancellation does not mean this
            # write is the final commit. Fail only the pending-to-committed
            # transition, after the consumer postimage has been written.
            if (path.name == STATE and expected is not None
                    and json.loads(expected)["pending"] is not None
                    and json.loads(content)["pending"] is None
                    and json.loads(content)["head"] == json.loads(expected)["pending"]):
                raise OSError("injected final acceptance failure")
            return actual_write(path,expected,content)
        for cancel in (True,False):
            with patch("contextcanon.typed_acceptance._write",side_effect=fail):
                with self.assertRaisesRegex(TypedNodeError,"Project write interrupted"):
                    api.accept(ref,actor="fixture",rationale="Reviewed")
            self.assertNotEqual(old,self.raw("reader"))
            with self.assertRaisesRegex(TypedNodeError,"pending"):
                self.open().build()
            with self.assertRaisesRegex(TypedNodeError,"pending"):
                DomainCommands(w).recover()
            # Unknown current bytes must remain untouched by both recovery modes.
            target=self.repo/"reader"/NODE_FILE
            postimage=target.read_bytes()
            target.write_bytes(b"unrecognized external edit")
            with self.assertRaisesRegex(TypedNodeError,"unknown consumer bytes"):
                recover_write(w,cancel=cancel)
            self.assertEqual(b"unrecognized external edit",target.read_bytes())
            target.write_bytes(postimage)
            result=recover_write(w,cancel=cancel)
            self.assertEqual("cancelled" if cancel else "accepted",result["transition"]["status"])
            if cancel:
                self.assertEqual(old,self.raw("reader"))
        fresh=restore_checkpoint(self.repo,self.base/"durable-accepted")
        restored=TypedWorkspace(self.repo,Path(fresh["control"]),LocalObjectStore(Path(fresh["store"])),node_paths=self.paths)
        self.assertEqual("2",restored.build()[self.repo/"reader"].metadata.version)
        self.assertEqual({p:artifact_files(c) for p,c in w.build().items()},
                         {p:artifact_files(c) for p,c in restored.build().items()})
        self.assertNotEqual(first["revision"]["sha256"],ObjectRef.of((self.repo/DIRECTORY/INDEX).read_bytes()).sha256)


if __name__ == "__main__":
    unittest.main()
