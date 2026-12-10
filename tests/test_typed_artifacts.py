"""Independent endpoint baselines, explicit evidence and durable recovery."""
from pathlib import Path
import tempfile
import unittest

from contextcanon import artifact_tracker as t
from contextcanon.compiler import Compiler
from contextcanon.durable_workspace import checkpoint, restore_checkpoint
from contextcanon.outputs import write_outputs
from contextcanon.snapshot_engine import LocalObjectStore,ObjectRef
from contextcanon.typed_nodes import TypedNodeError
from contextcanon.typed_workspace import TypedWorkspace, LEGACY
from tests.test_typed_workspace import source


class ArtifactTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="cc-art-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        repo,ctl,store = (self.root / name for name in ("r","c","s"))
        for p in (repo,ctl,store):
            p.mkdir()
        (repo / ".git").mkdir()
        (repo / LEGACY).write_bytes(source("p","Project","P"))
        (repo / "spec.md").write_bytes(b"spec one")
        (repo / "code.py").write_bytes(b"code one")
        (repo / "evidence.md").write_bytes(b"explicit review evidence")
        write_outputs(Compiler(repo).compile(repo))
        self.w = TypedWorkspace(repo,ctl,LocalObjectStore(store),node_paths=(".",))
        self.w.prepare()
        self.w.activate()
        self.spec = {"id":"A-1","owner":".","source":{"kind":"file","path":"spec.md"},
                     "dependent":"code.py","relation":"implements","title":"Implementation"}
        self.evidence = ObjectRef.of((repo/"evidence.md").read_bytes())

    def rev(self,result):
        return ObjectRef(**result["ledger_revision"]) if result["ledger_revision"] else None

    def register(self):
        return t.register(self.w,self.spec,expected=None)

    def review(self,result,disposition="compliant"):
        return t.assess(self.w,"A-1",expected=self.rev(result),finding=result["tracks"][0]["finding"],
                        disposition=disposition,actor="fixture",rationale="Explicit fixture assessment",
                        evidence_path="evidence.md",evidence_revision=self.evidence)

    def test_independent_revisions_no_duplicates_and_no_inferred_compliance(self):
        self.assertIsNone(t.observe(self.w)["ledger_revision"])
        initial = self.register()
        self.assertEqual("not-assessed",initial["tracks"][0]["status"])
        refreshed = t.refresh(self.w,expected=self.rev(initial))
        self.assertEqual(refreshed,t.refresh(self.w,expected=self.rev(refreshed)))
        confirmed = self.review(refreshed)
        self.assertEqual("compliant",confirmed["tracks"][0]["status"])
        self.assertEqual(confirmed,self.review(confirmed))
        (self.w.repo/"spec.md").write_bytes(b"spec two")
        change = t.observe(self.w)
        row = change["tracks"][0]
        self.assertEqual("review-required",row["status"])
        self.assertTrue(row["source_changed"])
        self.assertFalse(row["dependent_changed"])
        with self.assertRaisesRegex(TypedNodeError,"Stale artifact finding"):
            self.review(confirmed)
        needs = self.review(change,"needs-change")
        self.assertEqual("needs-change",needs["tracks"][0]["status"])
        self.assertEqual(confirmed["tracks"][0]["confirmed"],needs["tracks"][0]["confirmed"])
        (self.w.repo/"code.py").write_bytes(b"code two")
        both = t.observe(self.w)
        self.assertTrue(both["tracks"][0]["dependent_changed"])
        self.assertEqual("review-required",both["tracks"][0]["status"])
        done = self.review(both)
        self.assertFalse(done["tracks"][0]["source_changed"])
        self.assertFalse(done["tracks"][0]["dependent_changed"])
        self.assertEqual(3,done["tracks"][0]["review_count"])
        self.assertIn(done["revision"],t.render(done))
        (self.w.repo/"spec.md").unlink()
        absent=t.observe(self.w)
        self.assertEqual("endpoint-absent",absent["tracks"][0]["status"])
        with self.assertRaises(TypedNodeError):
            self.review(absent)

    def test_scope_stale_evidence_and_restore(self):
        current = self.register()
        with self.assertRaises(TypedNodeError):
            self.register()
        with self.assertRaises(TypedNodeError):
            t.register(self.w,{**self.spec,"id":"outside","owner":"not-authorized"},expected=self.rev(current))
        with self.assertRaises(TypedNodeError):
            t.register(self.w,{**self.spec,"id":"escape","dependent":"../secret"},expected=self.rev(current))
        (self.w.repo/"evidence.md").write_bytes(b"changed evidence")
        with self.assertRaisesRegex(TypedNodeError,"Stale or absent"):
            self.review(current)
        (self.w.repo/"evidence.md").write_bytes(b"explicit review evidence")
        approved=self.review(current,"inapplicable")
        self.assertEqual("inapplicable",approved["tracks"][0]["status"])
        checkpoint(self.w)
        # Exact operational state and sealed material must be reconstructed too.
        self.w.control.rename(self.root/"old-control")
        self.w.store.root.rename(self.root/"old-store")
        result=restore_checkpoint(self.w.repo,self.root/"restored")
        w=TypedWorkspace(self.w.repo,Path(result["control"]),LocalObjectStore(Path(result["store"])),
                         node_paths=result["node_paths"])
        self.assertEqual(approved,t.observe(w))
        self.assertEqual(b"explicit review evidence",w.store.read(self.evidence))
        self.assertEqual(b"spec one",w.store.read(ObjectRef(**approved["tracks"][0]["current"]["source"]["revision"])))
