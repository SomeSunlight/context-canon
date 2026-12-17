"""Review and recover actual typed Resource moves with shared semantic owners."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from contextcanon.compiler import Compiler
from contextcanon.domain_commands import DomainCommands
from contextcanon.outputs import write_outputs
from contextcanon.package import artifact_files
from contextcanon.snapshot_engine import LocalObjectStore, ObjectRef
from contextcanon.typed_nodes import NODE_FILE, NodeAuthority, TypedNodeError
from contextcanon.typed_workspace import LEGACY, RESOURCE_PENDING, TypedWorkspace
from contextcanon import typed_resources

from tests.test_typed_workspace import source, edge


def topic(locator, identity):
    return ('\n## Local Topics\n\n### Guidance\n\nWhen useful:\n\n'
            f'Required:\n- Resource: \x60{locator}\x60\n'
            f'  <!-- ctx:resource id="{identity}" -->\n'
            '<!-- ctx:topic id="T" -->\n')


class TypedResourceMoveTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="ccm-")
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.repo, self.control, self.store = (self.base / p for p in ("r", "c", "s"))
        for p in (self.repo, self.control, self.store):
            p.mkdir()
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        self.paths = (".", "reader", "consumer")
        for rel in ("reader", "consumer", "docs", "docs/sub"):
            (self.repo / rel).mkdir()
        self.old = self.repo / "docs/guide.md"
        self.new = self.repo / "docs/renamed.md"
        self.content = b"# Guide\n[Details](details.md)\n"
        self.old.write_bytes(self.content)
        (self.repo / "docs/details.md").write_bytes(b"# Details\n")
        (self.repo / "README.md").write_bytes(b"[Guide](docs/guide.md)\n")
        inputs = {
            ".": source("root", "Root", "A", topic=topic("docs/guide.md", "GUIDE-A")),
            "reader": source("reader", "Reader", "B", topic=topic("../docs/guide.md", "GUIDE-B")),
            "consumer": source("consumer", "Consumer", "C", edge("Reader", "../reader", "reader")),
        }
        for rel, raw in inputs.items():
            (self.repo / rel / LEGACY).write_bytes(raw)
        compiler = Compiler(self.repo)
        for rel in self.paths:
            write_outputs(compiler.compile(self.repo / rel))
        self.open().prepare()
        self.open().activate()
        self.api = DomainCommands(self.open())
        self.baseline = self.open().build()
        self.raw = {p: (self.repo / p / NODE_FILE).read_bytes() for p in self.paths}

    def open(self):
        return TypedWorkspace(self.repo, self.control, LocalObjectStore(self.store), node_paths=self.paths)

    def review(self, new="docs/renamed.md"):
        return self.api.review_resource_move("docs/guide.md", new, expected=ObjectRef.of(self.content))

    def apply(self, reviewed, *, reconcile=False):
        return self.api.apply_resource_move(ObjectRef(**reviewed["review"]), reconcile=reconcile)

    def assert_moved(self):
        self.assertFalse(self.old.exists())
        self.assertEqual(self.content, self.new.read_bytes())
        for rel, locator, identity in ((".", "docs/renamed.md", "GUIDE-A"),
                                       ("reader", "../docs/renamed.md", "GUIDE-B")):
            node = NodeAuthority.decode((self.repo / rel / NODE_FILE).read_bytes())
            target = node.topics[0].targets[0]
            self.assertEqual((locator, identity), (target.locator, target.resource_id))
        built = self.open().build()
        self.assertEqual(artifact_files(self.baseline[self.repo / "consumer"]),
                         artifact_files(built[self.repo / "consumer"]))
        self.assertFalse((self.control / RESOURCE_PENDING).exists())
        self.assertEqual(b"[Guide](docs/guide.md)\n", (self.repo / "README.md").read_bytes())

    def test_review_and_move_preserves_ids_and_all_owners(self):
        reviewed = self.review()
        self.assertEqual(reviewed, self.review())
        self.assertEqual("reviewed-not-moved", reviewed["status"])
        self.assertEqual({".", "reader"}, set(reviewed["changes"]))
        self.assertIn("README.md -> docs/guide.md", reviewed["inbound_markdown_links"])
        self.assertEqual(self.content, self.old.read_bytes())
        self.assertFalse(self.new.exists())
        self.assertEqual(self.raw, {p: (self.repo / p / NODE_FILE).read_bytes() for p in self.paths})
        self.assertEqual("moved", self.apply(reviewed)["status"])
        self.assert_moved()

    def test_reconcile_reviewed_external_rename(self):
        reviewed = self.review()
        self.old.rename(self.new)
        with self.assertRaisesRegex(TypedNodeError, "select explicit"):
            self.apply(reviewed)
        self.assertEqual("moved", self.apply(reviewed, reconcile=True)["status"])
        self.assert_moved()

    def test_historical_discovery_without_pre_rename_review(self):
        import shutil
        # Remove the legacy generated package carriers of the semantic owners.
        # History must come from the sealed observation, not today's output.
        for root in (self.repo, self.repo / "reader"):
            for rel in ("CONTEXT", ".context"):
                path = root / rel
                if path.exists():
                    shutil.rmtree(path)
        self.old.rename(self.new)
        rows = self.api.resource_status()["resources"]
        row = next(r for r in rows if r["path"] == "docs/guide.md")
        self.assertEqual("move-candidate", row["state"])
        self.assertEqual(["docs/renamed.md"], row["candidates"])
        self.assertEqual(2, len(row["owners"]))
        reviewed = self.api.review_resource_move("docs/guide.md", "docs/renamed.md",
                                                 expected=ObjectRef.of(self.content), historical=True)
        self.assertEqual(row["baseline"]["record"], reviewed["historical_baseline"])
        with self.assertRaisesRegex(TypedNodeError, "explicit reconciliation"):
            self.apply(reviewed)
        self.assertEqual("moved", self.apply(reviewed, reconcile=True)["status"])
        self.assert_moved()

    def test_historical_ambiguity_changed_bytes_and_closure(self):
        self.old.rename(self.new)
        copy = self.repo / "docs/copy.md"
        copy.write_bytes(self.content)
        row = self.api.resource_status()["resources"][0]
        self.assertEqual("ambiguous", row["state"])
        self.assertEqual(["docs/copy.md", "docs/renamed.md"], row["candidates"])
        # Ambiguity is explicit; a human selects the exact candidate.
        self.new.write_bytes(b"Changed content.")
        with self.assertRaisesRegex(TypedNodeError, "exact prior bytes"):
            self.api.review_resource_move("docs/guide.md", "docs/renamed.md",
                                          expected=ObjectRef.of(self.content), historical=True)
        copy.unlink()
        self.new.unlink()
        moved = self.repo / "docs/sub/renamed.md"
        moved.write_bytes(self.content)
        (moved.parent / "details.md").write_bytes(b"# Different closure\n")
        self.assertEqual("missing", self.api.resource_status()["resources"][0]["state"])
        with self.assertRaisesRegex(TypedNodeError, "prior Markdown closure"):
            self.api.review_resource_move("docs/guide.md", "docs/sub/renamed.md",
                                          expected=ObjectRef.of(self.content), historical=True)

    def test_explicit_checkpoint_refreshes_history_without_publication(self):
        initial = self.api.resource_status()["resources"][0]["baseline"]
        changed = b"# Revised guide\n[Details](details.md)\n"
        self.old.write_bytes(changed)
        self.assertEqual("changed", self.api.resource_status()["resources"][0]["state"])
        current = self.api.checkpoint_resources()
        self.assertNotEqual(initial["record"], current["baseline"])
        self.assertEqual("unchanged", self.api.resource_status()["resources"][0]["state"])
        self.old.rename(self.new)
        reviewed = self.api.review_resource_move("docs/guide.md", "docs/renamed.md",
                                                 expected=ObjectRef.of(changed), historical=True)
        self.assertEqual(current["baseline"], reviewed["historical_baseline"])
        self.apply(reviewed, reconcile=True)
        self.assertEqual(changed, self.new.read_bytes())
        self.assertEqual(artifact_files(self.baseline[self.repo])["CONTEXT.md"],
                         (self.repo / "CONTEXT.md").read_bytes())

    def test_closure_collision_and_stale_resource_rejected(self):
        with self.assertRaises(Exception):
            self.review("docs/sub/renamed.md")
        self.new.write_bytes(self.content)
        with self.assertRaisesRegex(TypedNodeError, "precondition"):
            self.review()
        self.new.unlink()
        reviewed = self.review()
        self.old.write_bytes(b"Changed bytes.")
        with self.assertRaisesRegex(TypedNodeError, "unknown or missing"):
            self.apply(reviewed)
        self.assertFalse((self.control / RESOURCE_PENDING).exists())
        self.assertFalse(self.new.exists())

    def test_incomplete_scope_rejected(self):
        (self.repo / "unloaded").mkdir()
        (self.repo / "unloaded" / LEGACY).write_bytes(source("u", "Unloaded", "U"))
        with self.assertRaisesRegex(TypedNodeError, "complete explicit"):
            self.review()

    def test_interrupted_multi_owner_write_cancel_and_resume(self):
        reviewed = self.review()
        real_write = typed_resources._write

        def fail_second(path, expected, content):
            if path == self.repo / "reader" / NODE_FILE:
                raise OSError("simulated second authority interruption")
            return real_write(path, expected, content)

        with patch("contextcanon.typed_resources._write", side_effect=fail_second):
            with self.assertRaises(OSError):
                self.apply(reviewed)
        self.assertTrue(self.old.exists())
        self.assertTrue(self.new.exists())
        with self.assertRaisesRegex(TypedNodeError, "Resource move pending"):
            self.open().build()
        with self.assertRaisesRegex(TypedNodeError, "Resource move pending"):
            self.open().rollback_activation()
        self.assertEqual("cancelled", DomainCommands(self.open()).recover_resource_move(cancel=True)["status"])
        self.assertFalse(self.new.exists())
        self.assertEqual(self.raw, {p: (self.repo / p / NODE_FILE).read_bytes() for p in self.paths})
        self.open().build()
        with patch("contextcanon.typed_resources._write", side_effect=fail_second):
            with self.assertRaises(OSError):
                self.apply(reviewed)
        self.assertEqual("moved", DomainCommands(self.open()).recover_resource_move()["status"])
        self.assert_moved()

    def test_unknown_pending_bytes_are_not_overwritten(self):
        reviewed = self.review()
        real_write = typed_resources._write
        def fail(path, expected, content):
            if path.name == NODE_FILE:
                raise OSError("simulated interruption")
            return real_write(path, expected, content)
        with patch("contextcanon.typed_resources._write", side_effect=fail):
            with self.assertRaises(OSError):
                self.apply(reviewed)
        (self.repo / "reader" / NODE_FILE).write_bytes(b"unknown edit")
        for cancel in (False, True):
            with self.assertRaisesRegex(TypedNodeError, "unknown consumer"):
                DomainCommands(self.open()).recover_resource_move(cancel=cancel)
        self.assertEqual(b"unknown edit", (self.repo / "reader" / NODE_FILE).read_bytes())


    def test_retained_move_review_can_be_applied_after_restore(self):
        from contextcanon.durable_workspace import checkpoint, restore_checkpoint, _load_checkpoint
        w = self.open()
        checkpoint(w)
        scratch = ObjectRef(**self.review("docs/other.md")["review"])
        api = DomainCommands(w, project_owned=True)
        reviewed = api.review_resource_move("docs/guide.md", "docs/renamed.md",
                                            expected=ObjectRef.of(self.content))
        ref = ObjectRef(**reviewed["review"])
        self.assertEqual("reviewed-not-moved", reviewed["status"])
        self.assertTrue(self.old.exists())
        self.assertFalse(self.new.exists())
        self.assertNotIn(scratch, _load_checkpoint(self.repo)[3])
        fresh = restore_checkpoint(self.repo, self.base / "retained-move")
        restored = TypedWorkspace(self.repo, Path(fresh["control"]), LocalObjectStore(Path(fresh["store"])),
                                  node_paths=self.paths)
        self.assertEqual(w.store.read(ref), restored.store.read(ref))
        self.assertEqual("moved", DomainCommands(restored, project_owned=True).apply_resource_move(ref)["status"])
        self.assert_moved()

    def test_durable_external_rename_recovery_and_cancel(self):
        from contextcanon.durable_workspace import checkpoint, restore_checkpoint, DIRECTORY, INDEX
        from contextcanon.durable_transaction import recover_write
        w = self.open()
        checkpoint(w)
        index = self.repo / DIRECTORY / INDEX
        before = index.read_bytes()
        self.old.rename(self.new)
        reviewed = self.api.review_resource_move("docs/guide.md", "docs/renamed.md",
                                                 expected=ObjectRef.of(self.content), historical=True)
        ref = ObjectRef(**reviewed["review"])
        api = DomainCommands(w, project_owned=True)
        real_write = typed_resources._write

        def fail_second(path, expected, content):
            if path == self.repo / "reader" / NODE_FILE:
                raise OSError("injected external reconciliation interruption")
            return real_write(path, expected, content)

        # An unrelated valid Resource edit cannot be smuggled into the checkpoint.
        details = self.repo / "docs/details.md"
        raw = details.read_bytes()
        details.write_bytes(b"# Changed unrelated closure\n")
        with self.assertRaises(TypedNodeError):
            api.apply_resource_move(ref, reconcile=True)
        self.assertEqual(before, index.read_bytes())
        self.assertFalse((self.control / RESOURCE_PENDING).exists())
        details.write_bytes(raw)
        with patch("contextcanon.typed_resources._write", side_effect=fail_second):
            with self.assertRaisesRegex(TypedNodeError, "Project write interrupted"):
                api.apply_resource_move(ref, reconcile=True)
        changed = self.repo / NODE_FILE
        postimage = changed.read_bytes()
        changed.write_bytes(b"unknown edit")
        for cancel in (True, False):
            with self.assertRaisesRegex(TypedNodeError, "unknown consumer"):
                recover_write(w, cancel=cancel)
        self.assertEqual(b"unknown edit", changed.read_bytes())
        changed.write_bytes(postimage)
        result = recover_write(w, cancel=True)
        self.assertEqual("cancelled-awaiting-resolution", result["status"])
        self.assertFalse(result["checkpoint_published"])
        self.assertEqual(before, index.read_bytes())
        self.assertFalse(self.old.exists())
        self.assertEqual(self.content, self.new.read_bytes())
        self.assertEqual(self.raw, {p: (self.repo / p / NODE_FILE).read_bytes() for p in self.paths})
        with self.assertRaisesRegex(TypedNodeError, "pending"):
            restore_checkpoint(self.repo, self.base / "blocked-external")
        self.assertEqual("cancelled-awaiting-resolution", recover_write(w, cancel=True)["status"])
        # Resume the exact review without requiring an unsolicited reverse rename.
        self.assertEqual("recovered", recover_write(w)["status"])
        self.assert_moved()
        fresh = restore_checkpoint(self.repo, self.base / "external-restored")
        restored = TypedWorkspace(self.repo, Path(fresh["control"]), LocalObjectStore(Path(fresh["store"])),
                                  node_paths=self.paths)
        self.assertEqual({p: artifact_files(c) for p, c in w.build().items()},
                         {p: artifact_files(c) for p, c in restored.build().items()})

    def test_durable_external_cancel_then_restore_original_locator(self):
        from contextcanon.durable_workspace import checkpoint, restore_checkpoint
        from contextcanon.durable_transaction import recover_write
        w = self.open()
        checkpoint(w)
        ref = ObjectRef(**self.review()["review"])
        self.old.rename(self.new)
        api = DomainCommands(w, project_owned=True)
        real_write = typed_resources._write

        def fail_second(path, expected, content):
            if path == self.repo / "reader" / NODE_FILE:
                raise OSError("injected external reconciliation interruption")
            return real_write(path, expected, content)

        with patch("contextcanon.typed_resources._write", side_effect=fail_second):
            with self.assertRaisesRegex(TypedNodeError, "Project write interrupted"):
                api.apply_resource_move(ref, reconcile=True)
        self.assertEqual("cancelled-awaiting-resolution", recover_write(w, cancel=True)["status"])
        self.new.rename(self.old)
        self.assertEqual("recovered", recover_write(w)["status"])
        fresh = restore_checkpoint(self.repo, self.base / "external-cancel-restored")
        restored = TypedWorkspace(self.repo, Path(fresh["control"]), LocalObjectStore(Path(fresh["store"])),
                                  node_paths=self.paths)
        self.assertEqual({p: artifact_files(c) for p, c in self.baseline.items()},
                         {p: artifact_files(c) for p, c in restored.build().items()})

    def test_durable_multi_owner_move_resume_and_cancel(self):
        from contextcanon.durable_workspace import checkpoint, restore_checkpoint
        from contextcanon.durable_transaction import recover_write
        w=self.open()
        checkpoint(w)
        reviewed=self.review()
        ref=ObjectRef(**reviewed["review"])
        api=DomainCommands(w,project_owned=True)
        real_write=typed_resources._write
        def fail_second(path, expected, content):
            if path==self.repo/"reader"/NODE_FILE:
                raise OSError("injected second owner failure")
            return real_write(path,expected,content)
        for cancel in (True,False):
            with patch("contextcanon.typed_resources._write",side_effect=fail_second):
                with self.assertRaisesRegex(TypedNodeError,"Project write interrupted"):
                    api.apply_resource_move(ref)
            self.assertTrue(self.old.exists())
            self.assertTrue(self.new.exists())
            with self.assertRaisesRegex(TypedNodeError,"pending"):
                restore_checkpoint(self.repo,self.base/"blocked")
            result=recover_write(w,cancel=cancel)
            self.assertEqual("cancelled" if cancel else "moved",result["transition"]["status"])
            if cancel:
                self.assertFalse(self.new.exists())
                self.assertEqual(self.raw,{p:(self.repo/p/NODE_FILE).read_bytes() for p in self.paths})
        self.assert_moved()
        fresh=restore_checkpoint(self.repo,self.base/"durable-moved")
        restored=TypedWorkspace(self.repo,Path(fresh["control"]),LocalObjectStore(Path(fresh["store"])),node_paths=self.paths)
        self.assertEqual({p:artifact_files(c) for p,c in w.build().items()},
                         {p:artifact_files(c) for p,c in restored.build().items()})


if __name__ == "__main__":
    unittest.main()
