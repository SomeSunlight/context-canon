"""Shared descriptive catalog and actual object-specific blockers."""
import unittest
from contextcanon import process_guidance as g, work_records as work
from contextcanon.snapshot_engine import ObjectRef
from contextcanon.dependency_core import GraphError
from tests import test_typed_reconciliation as fixture


class ProcessGuidanceTests(unittest.TestCase):
    setUp=fixture.ReconciliationTests.setUp
    make=fixture.ReconciliationTests.make
    change=fixture.ReconciliationTests.change

    def test_actual_blocker_and_answer_application(self):
        w=self.w
        spec={"id":"T","owner":"reader","title":"Task","goal":"Review","criteria":["Verify"],"priority":1,
              "paths":["reader"],"prerequisites":[],"links":[]}
        view=work.apply(w,{"op":"create","spec":spec},expected=None,actor="fixture",rationale="Explicit")
        view=work.apply(w,{"op":"ask","id":"D","owner":"reader","question":"Choose","options":[],
                          "issues":["T"],"blocking":True},expected=ObjectRef(**view["ledger_revision"]),
                          actor="fixture",rationale="Explicit")
        ready=g.for_object({"first":w},"first","readiness","T")
        self.assertEqual("blocked",ready["selected"])
        self.assertEqual(["D"],ready["object"]["facts"]["readiness"]["blockers"])
        self.assertEqual(g.describe("readiness","blocked")["current"],ready["current"])
        view=work.apply(w,{"op":"answer","id":"D","answer":"Yes"},expected=ObjectRef(**view["ledger_revision"]),
                        actor="fixture",rationale="Explicit")
        decision=g.for_object({"first":w},"first","decision","D")
        self.assertEqual("answered",decision["selected"])
        self.assertEqual("blocked",g.for_object({"first":w},"first","readiness","T")["selected"])
        self.assertIn("Descriptive only",g.render(decision))
        self.assertEqual(view,work.observe(w))
        for process,state in (("task","accepted"),("lesson","prepared"),("import","unknown"),("artifact","needs-change")):
            self.assertTrue(g.describe(process,state)["descriptive_only"])
        with self.assertRaises(GraphError):
            g.describe("task","executing")
