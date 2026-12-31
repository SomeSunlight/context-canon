"""Durable consumer-scoped findings, dispositions and independent acceptance."""
from contextcanon import import_findings as f
from contextcanon.dependency_core import Availability,Coverage
from contextcanon.domain_commands import DomainCommands
from contextcanon.reconciliation import reconcile,MonitorRoute
from contextcanon.snapshot_engine import ObjectRef
from contextcanon.typed_nodes import NODE_FILE,TypedNodeError
from tests import test_typed_reconciliation as fixture
import unittest


class ImportFindingTests(unittest.TestCase):
    # Reuse actual typed fixture setup without inheriting its test methods.
    setUp=fixture.ReconciliationTests.setUp
    make=fixture.ReconciliationTests.make
    change=fixture.ReconciliationTests.change

    def rev(self,view):
        return ObjectRef(**view["ledger_revision"]) if view["ledger_revision"] else None

    def test_history_decision_group_and_acceptance_independent(self):
        workspaces={"first":self.w,"second":self.other}
        self.change(self.w,statement="New requirement")
        view=f.refresh(workspaces,"first",expected=None)
        self.assertFalse((self.other.control/f.FILE).exists())
        self.assertEqual(view,f.refresh(workspaces,"first",expected=self.rev(view)))
        self.assertEqual(1,len(view["findings"]))
        item=view["findings"][0]
        row=next(r for r in view["current"] if r["finding_id"]==item["id"])
        planned=f.decide(workspaces,"first",item["id"],expected=self.rev(view),observation=row["observation"],
                         disposition="plan-review",actor="fixture",rationale="Inspect effects",group="ISSUE-42")
        self.assertEqual("plan-review",planned["findings"][0]["disposition"])
        self.assertEqual("pending",planned["findings"][0]["state"])
        self.assertEqual("ISSUE-42",planned["findings"][0]["group"])
        self.assertEqual("not-assessed",planned["findings"][0]["implementation"])
        self.assertEqual(planned,f.decide(workspaces,"first",item["id"],expected=self.rev(planned),
                    observation=row["observation"],disposition="plan-review",actor="fixture",rationale="Inspect effects",group="ISSUE-42"))
        self.assertEqual("1",self.w.build()[self.w.repo/"reader"].metadata.version)
        review=DomainCommands(self.w).review("reader","parent",expected=ObjectRef.of((self.w.repo/"reader"/NODE_FILE).read_bytes()),consumer_version="2")
        DomainCommands(self.w).accept(ObjectRef(**review["review"]),actor="fixture",rationale="Explicit acceptance")
        current=f.status(self.w,reconcile(workspaces),"first")
        self.assertTrue(current["stale"])
        self.assertEqual("accepted-exact",current["findings"][0]["state"])
        self.assertEqual("not-assessed",current["findings"][0]["implementation"])
        after=f.refresh(workspaces,"first",expected=self.rev(planned))
        self.assertFalse(after["stale"])
        self.assertEqual(2,len(after["findings"])) # new downstream review, no duplicate original
        self.assertIn(after["revision"],f.render(after))
        with self.assertRaises(TypedNodeError):
            f.decide(workspaces,"first",item["id"],expected=self.rev(after),observation=row["observation"],
                     disposition="dismiss",actor="fixture",rationale="Stale decision")

    def test_unknown_route_retains_history_and_prevents_stale_decision(self):
        self.change(self.other,statement="External candidate")
        workspaces={"first":self.w,"other-private-label":self.other}
        route=MonitorRoute("first","reader","p","other-private-label","parent")
        view=f.refresh(workspaces,"first",expected=None,routes=[route])
        self.assertNotIn(b"other-private-label",(self.w.control/f.FILE).read_bytes())
        item=view["findings"][0]
        row=next(r for r in view["current"] if r["finding_id"]==item["id"])
        unavailable=[Coverage("other-private-label",Availability.UNAVAILABLE,reason="private path")]
        missing=f.refresh({"first":self.w},"first",expected=self.rev(view),routes=[route],unavailable=unavailable)
        self.assertEqual("unknown",missing["findings"][0]["state"])
        self.assertFalse(missing["complete"])
        self.assertNotIn(b"private path",(self.w.control/f.FILE).read_bytes())
        with self.assertRaises(TypedNodeError):
            f.decide({"first":self.w},"first",item["id"],expected=self.rev(missing),observation=row["observation"],
                     disposition="defer",actor="fixture",rationale="Unavailable",routes=[route],unavailable=unavailable)
        restored=f.refresh(workspaces,"first",expected=self.rev(missing),routes=[route])
        self.assertEqual(1,len(restored["findings"]))
        self.assertEqual("pending",restored["findings"][0]["state"])
