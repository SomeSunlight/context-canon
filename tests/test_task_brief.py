"""Portable current task/continuation projection with no hidden mutation."""
from pathlib import Path
import unittest

from contextcanon import task_brief, work_records, import_findings
from contextcanon.snapshot_engine import ObjectRef
from contextcanon.typed_nodes import TypedNodeError
from tests import test_typed_reconciliation as fixture


class TaskBriefTests(unittest.TestCase):
    setUp=fixture.ReconciliationTests.setUp
    make=fixture.ReconciliationTests.make
    change=fixture.ReconciliationTests.change

    def apply(self,command):
        view=work_records.observe(self.w)
        rev=view["ledger_revision"]
        return work_records.apply(self.w,command,expected=ObjectRef(**rev) if rev else None,
                                  actor="fixture",rationale="Explicit")

    def test_fresh_exact_brief_and_blocked_continuation(self):
        w=self.w
        inputs=["reader/task.md","reader/new.md"]
        (w.repo/inputs[0]).write_bytes(b"Original task input\n")
        self.apply({"op":"create","spec":{"id":"T","owner":"reader","title":"Implement requirement",
            "goal":"Make exact change","criteria":["Test it"],"priority":10,"paths":["reader"],
            "prerequisites":[],"links":[]}})
        before=(w.control/work_records.FILE).read_bytes()
        workspaces={"first":w,"second":self.other}
        initial=task_brief.brief(workspaces,"first","T",inputs=inputs)
        self.assertTrue(initial["ready_for_preparation"])
        self.assertEqual(initial,task_brief.brief(workspaces,"first","T",inputs=inputs))
        self.assertEqual(ObjectRef.of(b"Original task input\n"),ObjectRef(**initial["inputs"][0]["revision"]))
        self.assertEqual("absent",initial["inputs"][1]["state"])
        self.assertEqual(ObjectRef.of(initial["context"]["markdown"].encode()),ObjectRef(**initial["context"]["preview_revision"]))
        self.assertIn(initial["revision"],task_brief.render(initial))
        self.assertEqual(before,(w.control/work_records.FILE).read_bytes())
        self.assertFalse((w.control/import_findings.FILE).exists())
        with self.assertRaises(TypedNodeError):
            task_brief.brief(workspaces,"first","T",inputs=["parent/CONTEXT.src.md"])
        self.change(w,statement="New upstream requirement")
        changed=task_brief.brief(workspaces,"first","T",inputs=inputs)
        self.assertNotEqual(initial["revision"],changed["revision"])
        self.assertEqual(initial["context"],changed["context"])
        self.assertTrue(changed["import_observation_stale"])
        self.assertTrue(any(r["state"]=="review-required" for r in changed["current_imports"]))
        self.apply({"op":"ask","id":"D","owner":"reader","question":"Proceed?","options":["Yes","No"],
                    "issues":["T"],"blocking":True})
        blocked=task_brief.brief(workspaces,"first","T",inputs=inputs)
        self.assertFalse(blocked["ready_for_preparation"])
        self.assertEqual("pending",blocked["decisions"][0]["state"])
        self.assertEqual("blocked",blocked["issue"]["readiness"]["state"])
        (w.repo/inputs[0]).write_bytes(b"Changed input")
        self.assertNotEqual(blocked["revision"],task_brief.brief(workspaces,"first","T",inputs=inputs)["revision"])

    def test_potential_overlap_explicit_not_a_blocker(self):
        spec={"id":"A","owner":"reader","title":"A","goal":"Inspect","criteria":["Review"],
              "priority":10,"paths":["reader"],"prerequisites":[],"links":[]}
        self.apply({"op":"create","spec":spec})
        self.apply({"op":"create","spec":{**spec,"id":"B","title":"B","paths":["reader/sub"]}})
        view=task_brief.brief({"first":self.w},"first","A")
        self.assertTrue(view["ready_for_preparation"])
        self.assertEqual([{"issue":"B","paths":[{"task":"reader","other":"reader/sub"}],"status":"potential-scope-overlap"}],
                         view["potential_overlaps"])
        self.assertIn("not proven conflicts",task_brief.render(view))
