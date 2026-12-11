"""Exact historical UTF-8 selectors, interpretations and reviewed promotion."""
from dataclasses import asdict
from pathlib import Path
import unittest
from unittest.mock import patch

from contextcanon import knowledge_records as k
from contextcanon.durable_workspace import checkpoint, restore_checkpoint
from contextcanon.snapshot_engine import ObjectRef, LocalObjectStore
from contextcanon.typed_nodes import NODE_FILE, NodeAuthority, TypedNodeError
from contextcanon.typed_workspace import TypedWorkspace
from tests import test_typed_reconciliation as fixture


class KnowledgeTests(unittest.TestCase):
    setUp=fixture.ReconciliationTests.setUp
    make=fixture.ReconciliationTests.make
    change=fixture.ReconciliationTests.change

    def rev(self,view):
        return ObjectRef(**view["ledger_revision"]) if view["ledger_revision"] else None

    def apply(self,command):
        return k.apply(self.w,command,expected=self.rev(k.observe(self.w)),actor="fixture",rationale="Explicit")

    def test_historical_selector_and_promotion_recovery(self):
        self._exercise_promotion_recovery(write_through=False)

    def test_durable_promotion_interrupted_outcome_and_retry(self):
        self._exercise_promotion_recovery(write_through=True)

    def _exercise_promotion_recovery(self, *, write_through):
        w=self.w
        path="reader/source.txt"
        raw="Grüezi – source evidence".encode("utf-8")
        (w.repo/path).write_bytes(raw)
        ref=asdict(ObjectRef.of(raw))
        spec={"op":"source-create","id":"S","owner":"reader","title":"Original","path":path,
              "original":ref,"representation":ref}
        view=self.apply(spec)
        revision=view["sources"][0]["current"]["revision"]
        quote="Grüezi".encode("utf-8")
        excerpt={"op":"excerpt-create","id":"E","owner":"reader","source":"S","source_revision":revision,
                 "start":0,"end":len(quote),"quote":asdict(ObjectRef.of(quote))}
        bad={**excerpt,"end":3,"quote":asdict(ObjectRef.of(raw[:3]))}
        with self.assertRaisesRegex(TypedNodeError,"UTF-8"):
            self.apply(bad)
        view=self.apply(excerpt)
        self.assertEqual("Grüezi",view["excerpts"][0]["text"])
        newer=b"Different source revision"
        (w.repo/path).write_bytes(newer)
        newref=asdict(ObjectRef.of(newer))
        view=self.apply({**spec,"op":"source-revise","original":newref,"representation":newref})
        self.assertEqual(2,len(view["sources"][0]["revisions"]))
        self.assertEqual(revision,view["excerpts"][0]["source_revision"])
        self.assertEqual("Grüezi",view["excerpts"][0]["text"])
        interpretation={"op":"interpretation-create","id":"I","owner":"reader","title":"Meaning",
                        "text":"First interpretation","excerpts":["E"]}
        first=self.apply(interpretation)
        version=first["interpretations"][0]["current"]["revision"]
        self.apply({**interpretation,"op":"interpretation-revise","text":"A revised reading"})
        self.apply({**interpretation,"id":"I2","text":"An independent contrary interpretation"})
        node_path=w.repo/"reader"/NODE_FILE
        before=node_path.read_bytes()
        consumer_before=w.build()[w.repo/"grandchild"]
        lesson={"op":"lesson-create","id":"L","owner":"reader","title":"Lesson","lesson":"Explain the lesson",
                "basis":[{"kind":"interpretation","id":"I","revision":version}],
                "proposed_rule":{"title":"Rule from lesson","statement":"Use explicit evidence.","why":"Traceable.","group":"Learning"}}
        proposal=self.apply(lesson)
        self.assertEqual(before,node_path.read_bytes())
        options={"actor":"fixture","rationale":"Explicit promotion"}
        prepared=k.prepare_promotion(w,"L",expected=self.rev(proposal),authority=ObjectRef.of(before),rule_id="RULE-LEARN",**options)
        self.assertEqual(before,node_path.read_bytes())
        if write_through:
            checkpoint(w)
            with patch("contextcanon.knowledge_records._append",side_effect=OSError("injected outcome interruption")):
                with self.assertRaisesRegex(OSError,"outcome interruption"):
                    k.apply_promotion(w,"L",expected=self.rev(prepared),write_through=True,**options)
            partial=restore_checkpoint(w.repo,self.root/"partial-promotion")
            reopened=TypedWorkspace(w.repo,Path(partial["control"]),LocalObjectStore(Path(partial["store"])),node_paths=w.paths)
            self.assertEqual("prepared",k.observe(reopened)["lessons"][0]["promotion"]["state"])
            self.assertNotEqual(before,node_path.read_bytes())
            # Resume from a reconstructed runtime, not from the original cache.
            w=reopened
        else:
            # Simulate interruption after domain write but before recording outcome.
            from contextcanon.domain_commands import DomainCommands
            DomainCommands(w).put_rule("reader",expected=ObjectRef.of(before),rule_id="RULE-LEARN",
                                       create=True,**lesson["proposed_rule"])
        applied=k.apply_promotion(w,"L",expected=self.rev(prepared),write_through=write_through,**options)
        self.assertEqual("applied",applied["lessons"][0]["promotion"]["state"])
        self.assertEqual(1,sum(r.id=="RULE-LEARN" for r in NodeAuthority.decode(node_path.read_bytes()).rules))
        self.assertEqual(applied,k.apply_promotion(w,"L",expected=self.rev(applied),**options))
        from contextcanon.package import artifact_files
        self.assertEqual(artifact_files(consumer_before),artifact_files(w.build()[w.repo/"grandchild"]))
        if not write_through:
            checkpoint(w)
        restored=restore_checkpoint(w.repo,self.root/"restored-knowledge")
        fresh=TypedWorkspace(w.repo,Path(restored["control"]),LocalObjectStore(Path(restored["store"])),node_paths=restored["node_paths"])
        self.assertEqual(applied,k.observe(fresh))
        self.assertEqual(raw,fresh.store.read(ObjectRef(**ref)))

    def test_promotion_refuses_stale_or_forged_material(self):
        w=self.w
        path="reader/source.txt"
        (w.repo/path).write_bytes(b"evidence")
        ref=asdict(ObjectRef.of(b"evidence"))
        view=self.apply({"op":"source-create","id":"S","owner":"reader","title":"Source","path":path,
                         "original":ref,"representation":ref})
        with self.assertRaises(TypedNodeError):
            self.apply({"op":"lesson-create","id":"L","owner":"reader","title":"Lesson","lesson":"No evidence",
                        "basis":[{"kind":"task-review","id":"missing","revision":"0"*64}],"proposed_rule":None})
        self.assertEqual(view,k.observe(w))
        with self.assertRaises(TypedNodeError):
            k.apply(w,{"op":"source-create","id":"S2","owner":"reader","title":"Bad","path":path,
                       "original":asdict(ObjectRef.of(b"wrong")),"representation":ref},
                    expected=self.rev(view),actor="fixture",rationale="Forged")
