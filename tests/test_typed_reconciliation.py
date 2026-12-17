"""Explicit processing scope, relevant export comparison and independent pins."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from contextcanon.compiler import Compiler
from contextcanon.dependency_core import Availability, Coverage, GraphError
from contextcanon.domain_commands import DomainCommands
from contextcanon.outputs import write_outputs
from contextcanon.package import artifact_files
from contextcanon.reconciliation import MonitorRoute, reconcile, render_reconciliation
from contextcanon.snapshot_engine import LocalObjectStore, ObjectRef
from contextcanon.typed_nodes import NODE_FILE
from contextcanon.typed_workspace import TypedWorkspace, LEGACY
from tests.test_typed_workspace import source, edge


class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="ccrec-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.w = self.make("first", True)
        self.other = self.make("second", False)

    def make(self, name, consumers):
        base = self.root / name
        base.mkdir()
        repo, ctl, store = (base / p for p in ("r", "c", "s"))
        for p in (repo,ctl,store):
            p.mkdir()
        (repo / ".git").mkdir()
        specs = {"parent": source("p","Parent","P")}
        if consumers:
            specs.update(reader=source("r","Reader","R",edge("Parent","../parent","p")),
                         reference=source("i","Info","I",edge("Parent","../parent","p","reference")),
                         grandchild=source("g","Grandchild","G",edge("Reader","../reader","r")))
        for rel,content in specs.items():
            (repo / rel).mkdir()
            (repo / rel / LEGACY).write_bytes(content)
        for rel in specs:
            write_outputs(Compiler(repo).compile(repo / rel))
        w = TypedWorkspace(repo,ctl,LocalObjectStore(store),node_paths=specs)
        w.prepare()
        w.activate()
        return w

    def change(self, w, *, statement=None, version="2"):
        nodes,revs=w.read_authorities()
        p=w.repo/"parent"
        n=nodes[p]
        rules=n.rules if statement is None else (replace(n.rules[0],statement=statement),)
        updated=replace(n,rules=rules,metadata=replace(n.metadata,version=version))
        w.edit("parent",expected=revs[p],content=updated.encode())

    def by_path(self, report,path):
        return next(r for r in report["imports"] if r["consumer"]["scope"]=="first" and r["consumer"]["path"]==path)

    def test_direct_relevant_change_no_cascade_no_inferred_compliance(self):
        self.change(self.w,statement="New parent requirement.")
        before={p:artifact_files(n) for p,n in self.w.build().items()}
        one=reconcile({"first":self.w,"second":self.other})
        self.assertEqual(one,reconcile({"second":self.other,"first":self.w}))
        reader=self.by_path(one,"reader")
        self.assertEqual("review-required",reader["state"])
        self.assertEqual("not-assessed",reader["implementation"])
        self.assertEqual("P",reader["changes"][0]["id"])
        self.assertEqual("unchanged-relevant-projection",self.by_path(one,"reference")["state"])
        self.assertEqual("exact",self.by_path(one,"grandchild")["state"])
        self.assertEqual(before,{p:artifact_files(n) for p,n in self.w.build().items()})
        review=DomainCommands(self.w).review("reader","parent",
            expected=ObjectRef.of((self.w.repo/"reader"/NODE_FILE).read_bytes()),consumer_version="2")
        DomainCommands(self.w).accept(ObjectRef(**review["review"]),actor="fixture",rationale="explicit")
        after=reconcile({"first":self.w})
        self.assertEqual("exact",self.by_path(after,"reader")["state"])
        self.assertEqual("review-required",self.by_path(after,"grandchild")["state"])
        self.assertEqual("not-assessed",self.by_path(after,"grandchild")["implementation"])
        self.assertIn(after["revision"],render_reconciliation(after))

    def test_explicit_routes_and_unknown_never_choose_by_shared_id(self):
        self.change(self.other,statement="Competing branch.",version="2")
        plain=reconcile({"first":self.w,"second":self.other})
        self.assertEqual("exact",self.by_path(plain,"reader")["state"])
        route=MonitorRoute("first","reader","p","second","parent")
        explicit=reconcile({"first":self.w,"second":self.other},routes=[route])
        self.assertEqual("review-required",self.by_path(explicit,"reader")["state"])
        self.assertEqual("second",self.by_path(explicit,"reader")["candidate"]["scope"])
        absent=reconcile({"first":self.w},unavailable=[Coverage("second",Availability.UNAVAILABLE,reason="Offline fixture")],routes=[route])
        self.assertEqual("unknown",self.by_path(absent,"reader")["state"])
        self.assertFalse(absent["complete_within_declared_scope"])
        with self.assertRaises(GraphError):
            reconcile({"first":self.w},routes=[route])
        with self.assertRaises(GraphError):
            reconcile({"first":self.w,"second":self.other},routes=[route,route])
        with self.assertRaises(GraphError):
            reconcile({"first":self.w,"second":self.other},routes=[replace(route,provider_id="non-import")])

    def test_version_only_and_version_conflict(self):
        self.change(self.w)
        report=reconcile({"first":self.w})
        self.assertEqual("unchanged-relevant-projection",self.by_path(report,"reader")["state"])
        self.assertIsNone(self.by_path(report,"reader")["finding_id"])
        self.change(self.w,statement="Changed without version bump.",version="1")
        conflict=self.by_path(reconcile({"first":self.w}),"reader")
        self.assertTrue(conflict["version_conflict"])
        self.assertEqual("review-required",conflict["state"])
