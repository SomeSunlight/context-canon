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

    def test_explicit_multi_owner_config_and_retry(self):
        import contextlib
        import io
        import json
        from contextcanon.cli import main
        from contextcanon.graph_cli import MANIFEST_SCHEMA
        from contextcanon.processing_config import SCHEMA, processing_paths
        from contextcanon.durable_workspace import checkpoint
        from contextcanon.reconciliation import MonitorRoute
        from contextcanon.dependency_core import GraphError
        from dataclasses import asdict
        workspaces = {"first": self.w, "second": self.other}
        self.change(self.other, statement="Explicit candidate branch.")
        route = MonitorRoute("first", "reader", "p", "second", "parent")
        routes = self.root / "routes.json"
        routes.write_text(json.dumps([asdict(route)]), encoding="utf-8")
        manifest = self.root / "processing.json"
        manifest.write_text(json.dumps({"schema": MANIFEST_SCHEMA,
            "workspaces": [{"scope": name, "repo": str(w.repo), "control": str(w.control),
                            "store": str(w.store.root), "node_paths": list(w.paths)}
                           for name, w in workspaces.items()], "unavailable": []}), encoding="utf-8")
        config = self.root / "config.json"
        config.write_text(json.dumps({"schema": SCHEMA, "manifest": manifest.name,
                                      "routes": routes.name}), encoding="utf-8")
        self.assertEqual((manifest, routes), processing_paths(config=config))
        with self.assertRaises(GraphError):
            processing_paths(config=config, routes=routes)
        for w in workspaces.values():
            checkpoint(w)
        def call(*args):
            stdout, stderr = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                code = main(["reconcile", "--processing-config", str(config), "--format", "json", *args])
            return code, json.loads(stdout.getvalue()) if stdout.getvalue() else None, stderr.getvalue()
        code, _, err = call("--cycle-owner", "first")
        self.assertEqual(2, code, err)
        self.assertIn("authorization", err)
        for args in (("--check-all", "--project-owned"), ("--cycle-owner", "unknown", "--project-owned"),
                     ("--cycle-owner", "first", "--cycle-owner", "first", "--project-owned")):
            self.assertEqual(2, call(*args)[0])
        code, check, err = call("--check-all")
        self.assertEqual(1, code, err)
        self.assertFalse(check["ok"])
        code, result, err = call("--cycle-owner", "first", "--project-owned", "--write-through")
        self.assertEqual(0, code, err)
        self.assertEqual(["first"], list(result["owners"]))
        self.assertFalse((self.other.control / import_findings.FILE).exists())
        self.assertFalse((self.other.control / artifact_tracker.FILE).exists())
        self.assertEqual(1, len(result["owners"]["first"]["imports"]["findings"]))
        # Processing labels belong to the live report, never the native ledger.
        from contextcanon.reconciliation import reconcile
        live = next(r for r in reconcile(workspaces, routes=[route])["imports"]
                    if r["consumer"]["scope"] == "first" and r["consumer"]["path"] == "reader")
        self.assertEqual("second", live["candidate"]["scope"])
        recorded = next(r for r in result["owners"]["first"]["imports"]["current"]
                        if r["state"] == "review-required")
        self.assertEqual({key: live["candidate"][key] for key in ("authority", "binding")},
                         recorded["candidate"])
        self.assertNotIn("scope", recorded["candidate"])
        original = work_status.record
        def fail_second(workspaces, scope, **kwargs):
            if scope == "second":
                raise OSError("injected second owner")
            return original(workspaces, scope, **kwargs)
        with patch("contextcanon.work_status.record", side_effect=fail_second):
            code, _, err = call("--cycle-owner", "second", "--cycle-owner", "first",
                                "--project-owned", "--write-through")
        self.assertEqual(2, code, err)
        self.assertIn("completed owners: first; failed owner: second", err)
        code, both, err = call("--cycle-owner", "second", "--cycle-owner", "first",
                               "--project-owned", "--write-through")
        self.assertEqual(0, code, err)
        self.assertEqual(["first", "second"], list(both["owners"]))
        before = {name: {path.name: path.read_bytes() for path in w.control.iterdir()}
                  for name, w in workspaces.items()}
        self.assertEqual(both, call("--cycle-owner", "first", "--cycle-owner", "second",
                                    "--project-owned", "--write-through")[1])
        code, check, err = call("--check-all")
        self.assertEqual(0, code, err)
        self.assertTrue(check["ok"])
        self.assertEqual(before, {name: {path.name: path.read_bytes() for path in w.control.iterdir()}
                                  for name, w in workspaces.items()})

    def test_durable_mutation_local_invalidation_without_work_write_grant(self):
        from contextcanon import local_invalidation
        from contextcanon.domain_commands import DomainCommands
        from contextcanon.durable_workspace import checkpoint, restore_checkpoint
        from contextcanon.typed_nodes import NODE_FILE
        from contextcanon.typed_workspace import TypedWorkspace
        from contextcanon.snapshot_engine import LocalObjectStore
        from pathlib import Path
        w = self.w
        workspaces = {"first": w}
        dependent = w.repo / "implementation.py"
        dependent.write_bytes(b"pass\n")
        artifact_tracker.register(w, {"id":"A-1","owner":"parent",
            "source":{"kind":"rule","origin":"p","rule":"P"},"dependent":"implementation.py",
            "relation":"implements","title":"Implementation review"}, expected=None)
        initial = work_status.observe(workspaces, "first")
        recorded = work_status.record(workspaces, "first", expected_imports=None,
                                      expected_artifacts=ObjectRef(**initial["artifacts"]["ledger_revision"]))
        base = checkpoint(w)
        self.assertFalse(base["local_invalidation"]["refresh_required"])
        self.assertEqual("not-checked", base["local_invalidation"]["route_freshness"])
        before = {name: (w.control / name).read_bytes()
                  for name in (import_findings.FILE, artifact_tracker.FILE)}
        authorities, revisions = w.read_authorities()
        parent = w.repo / "parent"
        rule = authorities[parent].rules[0]
        command = DomainCommands(w, project_owned=True)
        command.put_rule("parent", expected=revisions[parent], rule_id=rule.id,
                         title=rule.title, statement="New local requirement.", why=rule.why, group=rule.group)
        report = command.last_local_invalidation
        self.assertTrue(report["refresh_required"])
        self.assertEqual(["A-1"], report["missing_artifact_observations"])
        self.assertTrue(any(row["consumer"] == "reader"
                            and "local-candidate-differs-from-recorded" in row["reasons"] for row in report["imports"]))
        self.assertEqual(report, local_invalidation.observe(w))
        self.assertEqual(before, {name: (w.control / name).read_bytes() for name in before})
        self.assertTrue(work_status.observe(workspaces, "first")["imports"]["stale"])
        restored = restore_checkpoint(w.repo, self.root / "invalidation-restored")
        fresh = TypedWorkspace(w.repo, Path(restored["control"]), LocalObjectStore(Path(restored["store"])),
                               node_paths=restored["node_paths"])
        self.assertEqual(report, local_invalidation.observe(fresh))
        # Explicit cycle is a separate grant; it records observations but
        # neither accepts the upstream Rule nor changes implementation evidence.
        refreshed = work_status.record_many({"first": fresh}, ["first"], write_through=True)
        self.assertFalse(refreshed["owners"]["first"]["imports"]["stale"])
        self.assertEqual("review-required", next(r for r in refreshed["owners"]["first"]["imports"]["current"]
                                                if r["consumer"]["path"] == "reader")["state"])
        self.assertFalse(local_invalidation.observe(fresh)["refresh_required"])

    def test_read_only_check_invalidates_after_mutation_and_optional_output(self):
        w=self.w
        workspaces={"first":w}
        (w.repo/"implementation.py").write_bytes(b"pass\n")
        artifact_tracker.register(w,{"id":"A-1","owner":"reader",
            "source":{"kind":"rule","origin":"p","rule":"P"},"dependent":"implementation.py",
            "relation":"implements","title":"Implementation review"},expected=None)
        initial=work_status.observe(workspaces,"first")
        check=work_status.check(w,initial)
        self.assertFalse(check["ok"])
        self.assertEqual(["A-1"],check["missing_artifact_observations"])
        recorded=work_status.record(workspaces,"first",expected_imports=None,
            expected_artifacts=ObjectRef(**initial["artifacts"]["ledger_revision"]))
        check=work_status.check(w,recorded)
        self.assertTrue(check["ok"])
        self.assertEqual("absent",check["optional_output"])
        published=work_status.materialize(w,recorded,expected=None)
        path=w.repo/published["path"]
        content=path.read_bytes()
        self.assertEqual("current",work_status.check(w,recorded)["optional_output"])
        before_import=(w.control/import_findings.FILE).read_bytes()
        before_artifact=(w.control/artifact_tracker.FILE).read_bytes()
        self.change(w,statement="Changed requirement.")
        changed=work_status.observe(workspaces,"first")
        gate=work_status.check(w,changed)
        self.assertFalse(gate["ok"])
        self.assertTrue(gate["imports_stale"])
        self.assertEqual("stale",gate["optional_output"])
        (w.repo/"implementation.py").write_bytes(b"print(1)\n")
        changed=work_status.observe(workspaces,"first")
        self.assertEqual(["A-1"],work_status.check(w,changed)["missing_artifact_observations"])
        self.assertEqual(content,path.read_bytes())
        self.assertEqual(before_import,(w.control/import_findings.FILE).read_bytes())
        self.assertEqual(before_artifact,(w.control/artifact_tracker.FILE).read_bytes())
        path.write_bytes(b"manual\n")
        self.assertEqual("unmanaged",work_status.check(w,changed)["optional_output"])
