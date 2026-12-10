"""Exact optional task attempts, result evidence, review and restore."""
from dataclasses import asdict
from pathlib import Path
import unittest

from contextcanon import task_brief, task_records as tasks, work_records as work
from contextcanon.durable_workspace import checkpoint, restore_checkpoint
from contextcanon.snapshot_engine import ObjectRef, LocalObjectStore
from contextcanon.typed_nodes import TypedNodeError
from contextcanon.typed_workspace import TypedWorkspace
from tests import test_typed_reconciliation as fixture


class TaskRecordsTests(unittest.TestCase):
    setUp=fixture.ReconciliationTests.setUp
    make=fixture.ReconciliationTests.make
    change=fixture.ReconciliationTests.change

    def rev(self,view):
        r=view["ledger_revision"]
        return ObjectRef(**r) if r else None

    def test_prepare_submit_review_restore_and_stale(self):
        w=self.w
        ws={"first":w}
        spec={"id":"T","owner":"reader","title":"Task","goal":"Change file","criteria":["Inspect evidence"],
              "priority":10,"paths":["reader"],"prerequisites":[],"links":[]}
        original=work.apply(w,{"op":"create","spec":spec},expected=None,actor="fixture",rationale="Task")
        path="reader/task.md"
        target=w.repo/path
        target.write_bytes(b"before")
        before=asdict(ObjectRef.of(b"before"))
        options={"actor":"fixture","rationale":"Explicit"}
        prepared=tasks.prepare(ws,"first","attempt-1","T",inputs=[path],expected=None,**options)
        self.assertEqual(prepared,tasks.prepare(ws,"first","attempt-1","T",inputs=[path],expected=self.rev(prepared),**options))
        self.assertEqual("prepared",prepared["tasks"][0]["recorded_state"])
        self.assertEqual(b"before",w.store.read(ObjectRef(**before)))
        target.write_bytes(b"after")
        after=asdict(ObjectRef.of(b"after"))
        evidence="reader/proof.txt"
        (w.repo/evidence).write_bytes(b"test output")
        proof=asdict(ObjectRef.of(b"test output"))
        result={"schema":"contextcanon/task-result/v1","brief_revision":prepared["tasks"][0]["brief_revision"],
                "summary":"Changed input","changed_files":[{"path":path,"before":before,"after":after}],
                "evidence":[{"path":evidence,"revision":proof}],"unresolved_questions":[]}
        with self.assertRaises(TypedNodeError):
            tasks.submit(ws,"first","attempt-1",{**result,"changed_files":[]},expected=self.rev(prepared),**options)
        submitted=tasks.submit(ws,"first","attempt-1",result,expected=self.rev(prepared),**options)
        self.assertEqual("submitted",submitted["tasks"][0]["recorded_state"])
        self.assertEqual(original,work.observe(w))
        with self.assertRaises(TypedNodeError):
            tasks.review(ws,"first","attempt-1",expected=self.rev(submitted),disposition="accepted",criteria=["not-met"],**options)
        (w.repo/evidence).write_bytes(b"tampered")
        with self.assertRaises(TypedNodeError):
            tasks.review(ws,"first","attempt-1",expected=self.rev(submitted),disposition="accepted",criteria=["met"],**options)
        (w.repo/evidence).write_bytes(b"test output")
        reviewed=tasks.review(ws,"first","attempt-1",expected=self.rev(submitted),disposition="accepted",criteria=["met"],**options)
        self.assertEqual("accepted",reviewed["tasks"][0]["recorded_state"])
        self.assertEqual("open",work.observe(w)["issues"][0]["status"])
        self.assertEqual(reviewed,tasks.review(ws,"first","attempt-1",expected=self.rev(reviewed),disposition="accepted",criteria=["met"],**options))
        checkpoint(w)
        restored=restore_checkpoint(w.repo,self.root/"restored-task")
        fresh=TypedWorkspace(w.repo,Path(restored["control"]),LocalObjectStore(Path(restored["store"])),node_paths=restored["node_paths"])
        self.assertEqual(reviewed,tasks.observe(fresh))
        self.assertEqual(b"before",fresh.store.read(ObjectRef(**before)))
        self.assertEqual(b"test output",fresh.store.read(ObjectRef(**proof)))
        self.change(w,statement="New upstream")
        with self.assertRaisesRegex(TypedNodeError,"Stale prepared task"):
            tasks.review(ws,"first","attempt-1",expected=self.rev(reviewed),disposition="rejected",criteria=["not-met"],**options)

    def test_explicit_reviewed_closure_and_manual_group_gate(self):
        from contextcanon import work_closure,artifact_tracker,import_findings
        w=self.w
        ws={"first":w}
        path="reader/task.txt"
        (w.repo/path).write_bytes(b"before")
        base={"id":"T","owner":"reader","title":"Task","goal":"Review","criteria":["Verified"],
              "priority":10,"paths":["reader"],"prerequisites":[],"links":[]}
        initial=work.apply(w,{"op":"create","spec":base},expected=None,actor="fixture",rationale="Task")
        opt={"actor":"fixture","rationale":"Explicit review"}
        prepared=tasks.prepare(ws,"first","attempt","T",inputs=[path],expected=None,**opt)
        (w.repo/path).write_bytes(b"after")
        before,after=asdict(ObjectRef.of(b"before")),asdict(ObjectRef.of(b"after"))
        result={"schema":"contextcanon/task-result/v1","brief_revision":prepared["tasks"][0]["brief_revision"],
                "summary":"Changed","changed_files":[{"path":path,"before":before,"after":after}],
                "evidence":[{"path":path,"revision":after}],"unresolved_questions":[]}
        submitted=tasks.submit(ws,"first","attempt",result,expected=self.rev(prepared),**opt)
        reviewed=tasks.review(ws,"first","attempt",expected=self.rev(submitted),disposition="accepted",criteria=["met"],**opt)
        with self.assertRaisesRegex(TypedNodeError,"requires explicit evidence"):
            work.apply(w,{"op":"transition","id":"T","status":"closed"},expected=self.rev(initial),**opt)
        latest=reviewed["tasks"][0]["record"]["reviews"][-1]["id"]
        with self.assertRaises(TypedNodeError):
            work_closure.close(ws,"first","T",expected=self.rev(initial),criteria=["met"],evidence=[],
                               task={"id":"attempt","review":"0"*64},**opt)
        closed=work_closure.close(ws,"first","T",expected=self.rev(initial),criteria=["met"],evidence=[],
                                  task={"id":"attempt","review":latest},**opt)
        self.assertEqual("closed",closed["issues"][0]["status"])
        self.assertEqual("close-reviewed",closed["history"][-1]["command"]["op"])
        checkpoint(w)
        restored=restore_checkpoint(w.repo,self.root/"restored-closure")
        fresh=TypedWorkspace(w.repo,Path(restored["control"]),LocalObjectStore(Path(restored["store"])),node_paths=restored["node_paths"])
        self.assertEqual(closed,work.observe(fresh))
        # A new manual group with actual unresolved artifact is not closable.
        artifact_tracker.register(w,{"id":"A","owner":"reader","source":{"kind":"file","path":path},
             "dependent":"reader/proof.txt","relation":"implements","title":"Review"},expected=None)
        (w.repo/"reader/proof.txt").write_bytes(b"proof")
        manual=work.apply(w,{"op":"create","spec":{**base,"id":"G","links":[{"kind":"artifact","id":"A"}]}},
                          expected=self.rev(closed),**opt)
        proof=[{"path":path,"revision":after}]
        with self.assertRaisesRegex(TypedNodeError,"artifact assessment still unresolved"):
            work_closure.close(ws,"first","G",expected=self.rev(manual),criteria=["met"],evidence=proof,**opt)
        view=artifact_tracker.observe(w)
        artifact_tracker.assess(w,"A",expected=self.rev(view),finding=view["tracks"][0]["finding"],
             disposition="compliant",actor="fixture",rationale="Reviewed exact fixture",evidence_path=path,evidence_revision=ObjectRef(**after))
        done=work_closure.close(ws,"first","G",expected=self.rev(manual),criteria=["met"],evidence=proof,**opt)
        self.assertTrue(all(i["status"]=="closed" for i in done["issues"]))

    def test_unrelated_work_revision_does_not_invalidate_prepared_task(self):
        w=self.w
        ws={"first":w}
        path="reader/file.txt"
        (w.repo/path).write_bytes(b"unchanged")
        opt={"actor":"fixture","rationale":"Explicit"}
        spec={"id":"A","owner":"reader","title":"A","goal":"Inspect","criteria":["Review"],
              "priority":10,"paths":["reader"],"prerequisites":[],"links":[]}
        initial=work.apply(w,{"op":"create","spec":spec},expected=None,**opt)
        prepared=tasks.prepare(ws,"first","attempt","A",inputs=[path],expected=None,**opt)
        other=work.apply(w,{"op":"create","spec":{**spec,"id":"B","title":"B","paths":["parent"]}},
                         expected=self.rev(initial),**opt)
        result=tasks.result_draft(ws,"first","attempt",summary="Reviewed",evidence_paths=[path],unresolved_questions=[])
        submitted=tasks.submit(ws,"first","attempt",result,expected=self.rev(prepared),**opt)
        reviewed=tasks.review(ws,"first","attempt",expected=self.rev(submitted),disposition="accepted",criteria=["met"],**opt)
        self.assertEqual("accepted",reviewed["tasks"][0]["recorded_state"])
        # A change to the relevant Issue still invalidates the prepared task.
        work.apply(w,{"op":"revise","spec":{**spec,"goal":"Different goal"}},expected=self.rev(other),**opt)
        with self.assertRaisesRegex(TypedNodeError,"Stale prepared task: issue"):
            tasks.review(ws,"first","attempt",expected=self.rev(reviewed),disposition="accepted",criteria=["met"],**opt)
