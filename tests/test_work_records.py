"""Owner-local work authority, external boundary, exact replay and recovery."""
from dataclasses import asdict
from pathlib import Path
import unittest

from contextcanon import work_records as work, import_findings
from contextcanon.durable_workspace import checkpoint, restore_checkpoint
from contextcanon.snapshot_engine import ObjectRef, LocalObjectStore
from contextcanon.typed_workspace import TypedWorkspace
from contextcanon.typed_nodes import TypedNodeError
from tests import test_typed_reconciliation as fixture


class WorkRecordTests(unittest.TestCase):
    setUp = fixture.ReconciliationTests.setUp
    make = fixture.ReconciliationTests.make
    change = fixture.ReconciliationTests.change

    def spec(self, key, deps=(), **fields):
        return {"id":key,"owner":"reader","title":key,"goal":"Review exact change",
                "criteria":["Evidence reviewed"],"priority":10,"paths":["reader"],
                "prerequisites":list(deps),"links":[],**fields}

    def apply(self, command, view=None, **kwargs):
        current = work.observe(self.w) if view is None else view
        r = current["ledger_revision"]
        return work.apply(self.w,command,expected=ObjectRef(**r) if r else None,
                          actor="fixture",rationale="Explicit work event",**kwargs)

    def row(self, view, key):
        return next(i for i in view["issues"] if i["spec"]["id"]==key)

    def test_native_decisions_dependencies_and_stale(self):
        before = work.observe(self.w)
        one = self.apply({"op":"create","spec":self.spec("A")},before)
        self.assertEqual(one,self.apply({"op":"create","spec":self.spec("A")},one))
        with self.assertRaisesRegex(TypedNodeError,"Stale"):
            self.apply({"op":"create","spec":self.spec("B")},before)
        two = self.apply({"op":"create","spec":self.spec("B",["A"])})
        self.assertEqual("blocked",self.row(two,"B")["readiness"]["state"])
        with self.assertRaisesRegex(TypedNodeError,"cycle"):
            self.apply({"op":"revise","spec":self.spec("A",["B"])})
        with self.assertRaises(TypedNodeError):
            self.apply({"op":"create","spec":self.spec("X",owner="outside")})
        ask = self.apply({"op":"ask","id":"D","owner":"reader","question":"Choose approach",
                         "options":["One","Two"],"issues":["A"],"blocking":True})
        self.assertEqual("blocked",self.row(ask,"A")["readiness"]["state"])
        ans = self.apply({"op":"answer","id":"D","answer":"One"})
        self.assertEqual("answered",ans["decisions"][0]["state"])
        self.assertEqual("blocked",self.row(ans,"A")["readiness"]["state"])
        with self.assertRaises(TypedNodeError):
            self.apply({"op":"transition","id":"A","status":"closed"})
        applied=self.apply({"op":"apply-decision","id":"D"})
        self.assertEqual("ready",self.row(applied,"A")["readiness"]["state"])
        closed=self.apply({"op":"transition","id":"A","status":"closed"})
        self.assertEqual("ready",self.row(closed,"B")["readiness"]["state"])
        archived=self.apply({"op":"transition","id":"A","status":"archived"})
        self.assertEqual("archived",self.row(archived,"A")["status"])
        self.assertNotIn("- A ·",work.render(archived,"plan"))
        reopened=self.apply({"op":"transition","id":"A","status":"open"})
        self.assertEqual("blocked",self.row(reopened,"B")["readiness"]["state"])
        self.assertEqual(reopened,work.observe(self.w))
        self.assertFalse((self.other.control/work.FILE).exists())

    def test_external_authority_group_and_checkpoint(self):
        self.change(self.w,statement="New requirement")
        ledger=import_findings.refresh({"first":self.w},"first",expected=None)
        finding=ledger["findings"][0]["id"]
        authority={"kind":"github","host":"github.com","repository":"SomeSunlight/context-canon","number":157}
        linked=self.apply({"op":"link-external","spec":self.spec("GH157",links=[{"kind":"import","id":finding}]),
                           "provider":authority})
        with self.assertRaisesRegex(TypedNodeError,"provider-owned"):
            self.apply({"op":"transition","id":"GH157","status":"closed"})
        with self.assertRaises(TypedNodeError):
            self.apply({"op":"link-external","spec":self.spec("duplicate"),"provider":authority})
        self.apply({"op":"create","spec":self.spec("Review",["GH157"])})
        proof=b'{"number":157,"state":"closed","title":"Historical observed issue","updated_at":"2026-12-10T12:00:00Z","html_url":"https://github.com/SomeSunlight/context-canon/issues/157"}'
        observation={"provider":authority,"title":"Historical observed issue","state":"closed",
                     "updated_at":"2026-12-10T12:00:00Z","evidence":asdict(ObjectRef.of(proof))}
        command={"op":"observe-external","id":"GH157","observation":observation}
        with self.assertRaises(TypedNodeError):
            self.apply(command,evidence=b"wrong")
        observed=self.apply(command,evidence=proof)
        self.assertIsNone(self.row(observed,"GH157")["status"])
        self.assertEqual("unknown",self.row(observed,"GH157")["provider_freshness"])
        self.assertEqual("unknown",self.row(observed,"Review")["readiness"]["state"])
        checkpoint(self.w)
        destination=self.w.control.parent/"restored-work"
        restored=restore_checkpoint(self.w.repo,destination)
        other=TypedWorkspace(self.w.repo,Path(restored["control"]),LocalObjectStore(Path(restored["store"])),
                             node_paths=restored["node_paths"])
        self.assertEqual(observed,work.observe(other))
        self.assertEqual(proof,other.store.read(ObjectRef.of(proof)))

    def test_cli_and_external_provider_adapter(self):
        import contextlib
        import io
        import json
        from unittest.mock import patch
        from types import SimpleNamespace
        from contextcanon.cli import main
        from contextcanon.issue_provider import fetch, normalize
        manifest=self.root/"manifest.json"
        manifest.write_text(json.dumps({"schema":"contextcanon/loaded-workspaces/v1",
            "workspaces":[{"scope":"first","repo":"first/r","control":"first/c","store":"first/s",
                           "node_paths":list(self.w.paths)}],"unavailable":[]}),encoding="utf-8")
        base=["work","--manifest",str(manifest),"--scope","first"]
        command=self.root/"command.json"
        authority={"kind":"github-local","host":"github.local","repository":"team/project","number":156}
        command.write_text(json.dumps({"op":"link-external","spec":self.spec("Local156"),"provider":authority}),encoding="utf-8")
        out=io.StringIO()
        checkpoint(self.w)
        errors=io.StringIO()
        with contextlib.redirect_stdout(out),contextlib.redirect_stderr(errors):
            code=main(base+["apply","--project-owned","--write-through","--command",str(command),"--actor","fixture","--rationale","Link"])
        self.assertEqual(0,code,errors.getvalue())
        current=json.loads(out.getvalue())
        proof=b'{"number":156,"state":"open","title":"Actual provider response shape","updated_at":"2026-12-10T12:00:00Z","html_url":"http://github.local/team/project/issues/156"}'
        response=self.root/"issue.json"
        response.write_bytes(proof)
        with patch("contextcanon.issue_provider.subprocess.run",return_value=SimpleNamespace(returncode=0,stdout=proof)) as gh:
            obs,data=fetch(authority)
            self.assertEqual(proof,data)
            self.assertEqual("open",obs["state"])
            self.assertEqual(["gh","api","--hostname","github.local","--method","GET","repos/team/project/issues/156"],gh.call_args.args[0])
        with self.assertRaises(TypedNodeError):
            normalize(authority,proof.replace(b"team/project",b"other/project"))
        with self.assertRaises(TypedNodeError):
            normalize(authority,proof.replace(b'"number":156',b'"number":156,"pull_request":{}'))
        out=io.StringIO()
        with contextlib.redirect_stdout(out),contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(0,main(base+["external-read","Local156","--response",str(response)]))
        self.assertEqual("imported-response-freshness-unknown",json.loads(out.getvalue())["freshness"])
        self.assertEqual(current,work.observe(self.w))
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(2,main(base+["external-read","Local156","--response",str(response),"--write-through"]))
        self.assertEqual(current,work.observe(self.w))
        rev=current["ledger_revision"]
        with self.assertRaisesRegex(TypedNodeError, "Exact external observation evidence"):
            self.apply({"op":"observe-external","id":"Local156","observation":obs},
                       evidence=b"wrong",write_through=True)
        self.assertEqual(current,work.observe(self.w))
        errors=io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(errors):
            code=main(base+["external-read","Local156","--response",str(response),"--record",
                "--project-owned","--write-through","--actor","fixture","--rationale","Observed response",
                "--expected-sha256",rev["sha256"],"--expected-size",str(rev["size"])])
        self.assertEqual(0,code,errors.getvalue())
        self.assertEqual(obs,work.observe(self.w)["issues"][0]["observation"])
        fresh=restore_checkpoint(self.w.repo,self.root/"retained-provider")
        restored=TypedWorkspace(self.w.repo,Path(fresh["control"]),LocalObjectStore(Path(fresh["store"])),
                                node_paths=fresh["node_paths"])
        self.assertEqual(work.observe(self.w),work.observe(restored))
        self.assertEqual(proof,restored.store.read(ObjectRef.of(proof)))
        self.assertEqual("unknown",self.row(work.observe(restored),"Local156")["provider_freshness"])

    def test_actual_issue156_public_projection(self):
        from contextcanon.issue_provider import normalize
        raw=(Path(__file__).parent/"fixtures/issue156-observation.json").read_bytes()
        authority={"kind":"github","host":"github.com","repository":"SomeSunlight/context-canon","number":156}
        observed=normalize(authority,raw)
        self.assertEqual("closed",observed["state"])
        self.assertIn("Self-host ContextCanon",observed["title"])
        self.apply({"op":"link-external","spec":self.spec("GH156"),"provider":authority})
        view=self.apply({"op":"observe-external","id":"GH156","observation":observed},evidence=raw)
        self.assertEqual("unknown",self.row(view,"GH156")["provider_freshness"])
        self.assertIsNone(self.row(view,"GH156")["status"])
