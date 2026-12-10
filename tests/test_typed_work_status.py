"""Same work projection, explicit two-ledger cycle and optional materialization."""
from unittest.mock import patch
import unittest

from contextcanon import artifact_tracker, import_findings, work_status
from contextcanon.snapshot_engine import ObjectRef
from contextcanon.typed_nodes import TypedNodeError
from tests import test_typed_reconciliation as fixture


class WorkStatusTests(unittest.TestCase):
    setUp=fixture.ReconciliationTests.setUp
    make=fixture.ReconciliationTests.make
    change=fixture.ReconciliationTests.change

    def test_cycle_projection_idempotence_and_guarded_publication(self):
        w=self.w
        self.change(w,statement="New requirement.")
        (w.repo/"implementation.py").write_bytes(b"pass\n")
        artifact_tracker.register(w,{"id":"A-1","owner":"reader",
            "source":{"kind":"rule","origin":"p","rule":"P"},"dependent":"implementation.py",
            "relation":"implements","title":"Implementation review"},expected=None)
        workspaces={"first":w,"second":self.other}
        initial=work_status.observe(workspaces,"first")
        art=ObjectRef(**initial["artifacts"]["ledger_revision"])
        with self.assertRaisesRegex(TypedNodeError,"Stale artifacts"):
            work_status.record(workspaces,"first",expected_imports=None,expected_artifacts=None)
        self.assertFalse((w.control/import_findings.FILE).exists())
        recorded=work_status.record(workspaces,"first",expected_imports=None,expected_artifacts=art)
        self.assertEqual(recorded,work_status.observe(workspaces,"first"))
        self.assertFalse(recorded["imports"]["stale"])
        self.assertTrue(recorded["artifacts"]["tracks"][0]["persisted"])
        expected_import=ObjectRef(**recorded["imports"]["ledger_revision"])
        expected_art=ObjectRef(**recorded["artifacts"]["ledger_revision"])
        self.assertEqual(recorded,work_status.record(workspaces,"first",expected_imports=expected_import,
                                                     expected_artifacts=expected_art))
        self.assertFalse((self.other.control/import_findings.FILE).exists())
        self.assertFalse((self.other.control/artifact_tracker.FILE).exists())
        published=work_status.materialize(w,recorded,expected=None)
        path=w.repo/published["path"]
        content=path.read_bytes()
        self.assertEqual(work_status.MARKER+work_status.render(recorded).encode(),content)
        self.assertIn(recorded["revision"].encode(),content)
        with self.assertRaisesRegex(TypedNodeError,"Stale generated"):
            work_status.materialize(w,recorded,expected=None)
        path.write_bytes(b"manual document")
        with self.assertRaisesRegex(TypedNodeError,"unmanaged"):
            work_status.materialize(w,recorded,expected=ObjectRef.of(b"manual document"))
        self.assertEqual(b"manual document",path.read_bytes())

    def test_interrupted_second_step_requires_explicit_retry(self):
        w=self.w
        self.change(w,statement="New requirement.")
        with patch("contextcanon.work_status.artifact_tracker.refresh",side_effect=OSError("fixture interruption")):
            with self.assertRaisesRegex(TypedNodeError,"Incomplete reconciliation cycle"):
                work_status.record({"first":w},"first",expected_imports=None,expected_artifacts=None)
        now=work_status.observe({"first":w},"first")
        self.assertEqual(1,len(now["imports"]["findings"]))
        self.assertIsNone(now["artifacts"]["ledger_revision"])
        retried=work_status.record({"first":w},"first",expected_imports=ObjectRef(**now["imports"]["ledger_revision"]),
                                   expected_artifacts=None)
        self.assertEqual(now,retried)
