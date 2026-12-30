"""Git-portable workspace transport: exact independent clones, history, fail closed."""
import contextlib
from dataclasses import replace
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from contextcanon.compiler import Compiler
from contextcanon.domain_commands import DomainCommands
from contextcanon.durable_workspace import checkpoint, restore_checkpoint, DIRECTORY, INDEX
from contextcanon.outputs import write_outputs
from contextcanon.package import artifact_files
from contextcanon.snapshot_engine import LocalObjectStore, ObjectRef
from contextcanon.typed_nodes import NODE_FILE, NodeAuthority, TypedNodeError
from contextcanon.typed_workspace import TypedWorkspace, LEGACY
from scripts.mvr_corpus import git
from tests.test_typed_workspace import source, edge


def packages(w):
    return {p.relative_to(w.repo).as_posix(): artifact_files(c)
            for p, c in w.build().items()}


class DurableTests(unittest.TestCase):
    def test_offline_clone_continues_local_numbers_and_preserves_owner_scope(self):
        from contextcanon.application_api import ApplicationObservation
        checkpoint(self.w)
        commands = DomainCommands(self.w, project_owned=True)
        fields = dict(title="Check", statement="Check output.", why="Stability.", group="Tests")
        for path in ("parent", "reader"):
            rev = self.w.read_authorities()[1][self.repo / path]
            commands.create_rule(path, expected=rev, **fields)
        self.commit("numbered local Rules")
        clone = self.base / "clone"
        git(self.base, "clone", "--no-local", "--no-hardlinks", "--no-recurse-submodules",
            str(self.repo), str(clone))
        git(clone, "remote", "remove", "origin")
        w = self.reopen(clone, self.base / "fresh")
        app = ApplicationObservation.load({"company": w})
        self.assertEqual("ambiguous", app.lookup(app.all_loaded(), "#1")["status"])
        self.assertEqual("unique", app.lookup(app.all_loaded(), "p#1")["status"])
        parent = clone / "parent"
        node = w.read_authorities()[0][parent]
        cmd = DomainCommands(w, project_owned=True)
        cmd.put_topic("parent", expected=w.read_authorities()[1][parent], create=True,
                      topic_id="TOPIC-ABCDEF123456", title="Extra", condition="If needed",
                      targets=node.topics[0].targets)
        cmd.create_rule("parent", expected=w.read_authorities()[1][parent], **fields)
        rows = w.read_authorities()[0][parent].short_ids
        self.assertEqual([(1, "rule"), (2, "topic"), (3, "rule")],
                         [(x.number, x.kind) for x in rows])
        self.assertEqual(node.short_ids[0], rows[0])

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="ccdur-")
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.repo = self.base / "r"
        self.repo.mkdir()
        git(self.repo, "init", "-q")
        # Preserve explicit exact authored bytes on a normal fresh clone with
        # autocrlf enabled; this is test-owned configuration, not a product edit.
        (self.repo / ".gitattributes").write_bytes(b"*.yaml -text\n*.md -text\n")
        for p in ("parent", "reader"):
            (self.repo / p).mkdir()
        topic = ('\n## Local Topics\n\n### Read guide\n\nWhen useful:\n\n'
                 'Required:\n- Resource: `guide.md`\n'
                 '  <!-- ctx:resource id="GUIDE" -->\n<!-- ctx:topic id="T" -->\n')
        (self.repo / "parent" / LEGACY).write_bytes(source("p", "Parent", "P", topic=topic))
        (self.repo / "parent/guide.md").write_bytes(b"# Exact guide\r\n\r\nDurable fixture.\n")
        (self.repo / "reader" / LEGACY).write_bytes(source("r", "Reader", "R", edge("Parent", "../parent", "p")))
        for p in ("parent", "reader"):
            write_outputs(Compiler(self.repo).compile(self.repo / p))
        self.control, self.store = self.base / "c", self.base / "s"
        self.control.mkdir()
        self.store.mkdir()
        self.w = TypedWorkspace(self.repo, self.control, LocalObjectStore(self.store),
                                node_paths=("parent", "reader"))
        self.w.prepare()
        self.w.activate()
        self.index = self.repo / DIRECTORY / INDEX

    def commit(self, message):
        git(self.repo, "-c", "core.autocrlf=false", "add", "-A")
        git(self.repo, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "commit", "-qm", message)
        return git(self.repo, "rev-parse", "HEAD").decode().strip()

    def reopen(self, repo, runtime):
        result = restore_checkpoint(repo, runtime)
        return TypedWorkspace(repo, Path(result["control"]), LocalObjectStore(Path(result["store"])),
                              node_paths=result["node_paths"])

    def test_normal_clone_branch_and_reviewed_acceptance_history(self):
        old = packages(self.w)
        scratch = self.w.store.put(b"Unreferenced private candidate scratch")
        first = checkpoint(self.w)
        first_index = self.index.read_bytes()
        self.assertEqual(first, checkpoint(self.w, expected=ObjectRef(**first["revision"])))
        self.assertEqual(first_index, self.index.read_bytes())
        self.assertNotIn(scratch.sha256.encode(), first_index)
        self.assertFalse((self.repo / DIRECTORY / "objects" / scratch.sha256[:2] / (scratch.sha256[2:] + ".cco")).exists())
        c1 = self.commit("first durable revision")
        authorities, revisions = self.w.read_authorities()
        root = self.repo / "parent"
        node = authorities[root]
        updated = replace(node, metadata=replace(node.metadata, version="2"),
                          rules=(replace(node.rules[0], statement="New normative fixture."),))
        self.w.edit("parent", expected=revisions[root], content=updated.encode())
        commands = DomainCommands(self.w)
        review = commands.review("reader", "parent",
                                 expected=ObjectRef.of((self.repo / "reader" / NODE_FILE).read_bytes()),
                                 consumer_version="2")
        decision = commands.accept(ObjectRef(**review["review"]), actor="Fixture",
                                   rationale="Explicit test-only adoption")
        self.assertEqual("accepted", decision["status"])
        new = packages(self.w)
        self.assertNotEqual(old, new)
        with self.assertRaisesRegex(TypedNodeError, "Stale durable checkpoint"):
            checkpoint(self.w)
        self.assertEqual(first_index, self.index.read_bytes())
        second = checkpoint(self.w, expected=ObjectRef(**first["revision"]))
        self.assertNotEqual(first["revision"], second["revision"])
        c2 = self.commit("second durable revision")
        clone = self.base / "clone"
        git(self.base, "clone", "--no-local", "--no-hardlinks", "--no-recurse-submodules",
            "-c", "core.autocrlf=true", self.repo.as_uri(), str(clone))
        git(clone, "remote", "remove", "origin")
        # Neither cache nor original repository path may be consulted.
        self.control.rename(self.base / "original-control-offline")
        self.store.rename(self.base / "original-store-offline")
        self.repo.rename(self.base / "original-repo-offline")
        self.assertEqual(c2, git(clone, "rev-parse", "HEAD").decode().strip())
        restored = self.reopen(clone, self.base / "runtime-two")
        self.assertEqual(new, packages(restored))
        self.assertEqual((self.base / "original-control-offline" / "acceptance-state.json").read_bytes(),
                         (restored.control / "acceptance-state.json").read_bytes())
        self.assertEqual(restored.store.read(ObjectRef(**decision["decision"])),
                         LocalObjectStore(self.base / "original-store-offline").read(ObjectRef(**decision["decision"])))
        git(clone, "checkout", "--detach", c1)
        original = self.reopen(clone, self.base / "runtime-one")
        self.assertEqual(old, packages(original))
        self.assertFalse((original.control / "acceptance-state.json").exists())
        self.assertEqual(b"", git(clone, "status", "--porcelain", "--untracked-files=all"))
        git(clone, "checkout", "--detach", c2)
        with self.assertRaises(TypedNodeError):
            restore_checkpoint(clone, self.base / "runtime-two")
        self.assertEqual(new, packages(self.reopen(clone, self.base / "runtime-three")))

    def test_corrupt_missing_stale_and_unknown_control_refused(self):
        first = checkpoint(self.w)
        value = json.loads(self.index.read_bytes())
        ref = ObjectRef(**value["objects"][0])
        p = self.repo / DIRECTORY / "objects" / ref.sha256[:2] / (ref.sha256[2:] + ".cco")
        exact = p.read_bytes()
        dest = self.base / "restore"
        p.write_bytes(exact + b"junk")
        with self.assertRaises(TypedNodeError):
            restore_checkpoint(self.repo, dest)
        self.assertFalse(dest.exists())
        p.unlink()
        with self.assertRaises(TypedNodeError):
            restore_checkpoint(self.repo, dest)
        self.assertFalse(dest.exists())
        p.write_bytes(exact)
        raw = (self.repo / "parent" / NODE_FILE).read_bytes()
        (self.repo / "parent" / NODE_FILE).write_bytes(raw + b"\n")
        with self.assertRaisesRegex(TypedNodeError, "Checkout authority differs"):
            restore_checkpoint(self.repo, dest)
        self.assertFalse(dest.exists())
        (self.repo / "parent" / NODE_FILE).write_bytes(raw)
        guide = self.repo / "parent/guide.md"
        original = guide.read_bytes()
        guide.write_bytes(original + b"changed")
        with self.assertRaisesRegex(TypedNodeError, "Resources or compiled result differ"):
            restore_checkpoint(self.repo, dest)
        self.assertFalse(dest.exists())
        guide.write_bytes(original)
        (self.control / "unknown.json").write_bytes(b"{}")
        with self.assertRaisesRegex(TypedNodeError, "Unknown control record"):
            checkpoint(self.w, expected=ObjectRef(**first["revision"]))
        self.assertEqual(packages(self.w), packages(self.reopen(self.repo, dest)))


    def test_explicit_checkpoint_cli_offline_clone_and_parity(self):
        from contextcanon.cli import main
        from contextcanon.graph_cli import MANIFEST_SCHEMA

        def call(prefix, args, cwd):
            output, errors = io.BytesIO(), io.StringIO()
            with io.TextIOWrapper(output, encoding="utf-8") as stream:
                with contextlib.chdir(cwd), patch("sys.stdout", stream), contextlib.redirect_stderr(errors):
                    status = main(prefix + args)
                stream.flush()
                result = output.getvalue()
            return status, result, errors.getvalue()

        # Remove current projections before the checkpoint; the retained exact
        # accepted material must suffice, not regenerated entry files.
        for name in self.w.paths:
            for file in (LEGACY, "CONTEXT.md"):
                (self.repo / name / file).unlink()
        checkpoint(self.w)
        self.commit("checkpoint without current generated entry")
        manifest = self.base / "loaded.json"
        manifest.write_text(json.dumps({"schema": MANIFEST_SCHEMA, "workspaces": [
            {"scope": "project", "repo": "r", "control": "c", "store": "s",
             "node_paths": list(self.w.paths)}], "unavailable": []}), encoding="utf-8")
        active = ["context", "--manifest", str(manifest)]
        cases = [[], ["--format", "json"], ["--format", "official"],
                 ["--topic", "T"], ["--topic", "T", "--format", "json"]]
        baseline = []
        for args in cases:
            status, data, err = call(active, args, self.repo / "reader")
            self.assertEqual(0, status, err)
            baseline.append(data)
        target = json.loads(baseline[-1])["topic"]["targets"][0]["target"]["address"]
        cases.append(["--read", target])
        status, data, err = call(active, cases[-1], self.repo / "reader")
        self.assertEqual(0, status, err)
        self.assertEqual(b"# Exact guide\r\n\r\nDurable fixture.\n", data)
        baseline.append(data)
        clone = self.base / "clone"
        git(self.base, "clone", "--no-local", "--no-hardlinks", "--no-recurse-submodules",
            "-c", "core.autocrlf=true", self.repo.as_uri(), str(clone))
        git(clone, "remote", "remove", "origin")
        self.control.rename(self.base / "control-offline")
        self.store.rename(self.base / "store-offline")
        self.repo.rename(self.base / "repo-offline")
        direct = ["context", "--repo", str(clone)]
        scratch = self.base / "scratch"
        scratch.mkdir()
        with patch("contextcanon.durable_workspace.tempfile.gettempdir", return_value=str(scratch)):
            for args, expected in zip(cases, baseline):
                status, data, err = call(direct, args, clone / "reader")
                self.assertEqual(0, status, err)
                self.assertEqual(expected, data)
                self.assertIn("changes in another runtime are not included", err)
                self.assertEqual([], list(scratch.iterdir()))
            for args in (["--node", "../outside"], ["--read", "/etc/passwd"],
                         ["--expect-revision", "0" * 64], ["--scope", ""]):
                status, data, err = call(direct, args, clone / "reader")
                self.assertEqual(2, status, err)
                self.assertEqual(b"", data)
                self.assertEqual([], list(scratch.iterdir()))
            self.assertEqual(b"", git(clone, "status", "--porcelain", "--untracked-files=all"))
            guide = clone / "parent" / "guide.md"
            guide.write_bytes(guide.read_bytes() + b"changed")
            status, data, err = call(direct, [], clone / "reader")
            self.assertEqual(2, status, err)
            self.assertEqual(b"", data)
            self.assertIn("Resources or compiled result differ", err)
            self.assertEqual([], list(scratch.iterdir()))

    def test_checkpoint_projection_refuses_change_after_restore(self):
        from contextcanon.durable_workspace import temporary_checkpoint_workspace, checkpoint_projection
        checkpoint(self.w)
        scratch = self.base / "scratch"
        scratch.mkdir()
        with patch("contextcanon.durable_workspace.tempfile.gettempdir", return_value=str(scratch)):
            with temporary_checkpoint_workspace(self.repo) as (workspace, revision):
                checkpoint_projection(workspace, revision, "project")
                path = self.repo / "parent" / NODE_FILE
                raw = path.read_bytes()
                node = NodeAuthority.decode(raw)
                path.write_bytes(replace(node, rules=(replace(node.rules[0], statement="Edited after restore."),)).encode())
                with self.assertRaisesRegex(TypedNodeError, "changed after checkpoint restoration"):
                    checkpoint_projection(workspace, revision, "project")
        self.assertEqual([], list(scratch.iterdir()))
        with patch("contextcanon.durable_workspace.tempfile.gettempdir", return_value=str(self.repo)):
            with self.assertRaisesRegex(TypedNodeError, "outside the authorized checkout"):
                with temporary_checkpoint_workspace(self.repo):
                    self.fail("unexpected checkout-local temporary runtime")


    def test_write_through_serializes_runtime_and_retains_native_work(self):
        from contextcanon import work_records as work
        from contextcanon.durable_transaction import recover_write
        from contextcanon.durable_workspace import _project_lock, PENDING, LOCAL_PENDING
        first = checkpoint(self.w)
        stale = self.reopen(self.repo, self.base / "stale")
        private = self.w.store.put(b"Private unreferenced scratch")
        raw = (self.repo / "parent" / NODE_FILE).read_bytes()
        node = NodeAuthority.decode(raw)
        new = replace(node, rules=(replace(node.rules[0], statement="Project owned edit."),))
        with _project_lock(self.repo):
            with self.assertRaisesRegex(TypedNodeError, "Project checkpoint locked"):
                checkpoint(self.w, expected=ObjectRef(**first["revision"]))
        self.w.edit("parent", expected=ObjectRef.of(raw), content=new.encode(), project_owned=True)
        self.assertNotEqual(first["revision"], {"sha256": ObjectRef.of(self.index.read_bytes()).sha256, "size": ObjectRef.of(self.index.read_bytes()).size})
        self.assertEqual(new.encode(), (self.repo / "parent" / NODE_FILE).read_bytes())
        with self.assertRaisesRegex(TypedNodeError, "Runtime differs"):
            stale.edit("parent", expected=ObjectRef.of(new.encode()), content=raw, project_owned=True)
        self.assertNotIn(private.sha256.encode(), self.index.read_bytes())
        spec = {"id":"I","owner":"reader","title":"Review","goal":"Verify",
                "criteria":["Evidence"],"priority":10,"paths":["reader"],
                "prerequisites":[],"links":[]}
        result = work.apply(self.w, {"op":"create","spec":spec}, expected=None,
                            actor="fixture", rationale="Project event", write_through=True)
        restored = self.reopen(self.repo, self.base / "fresh")
        self.assertEqual(result, work.observe(restored))
        self.assertFalse((self.repo / DIRECTORY / PENDING).exists())
        self.assertFalse((self.control / LOCAL_PENDING).exists())
        with self.assertRaisesRegex(TypedNodeError, "originating runtime"):
            recover_write(restored)
        self.commit("write-through checkpoint")
        self.assertEqual(b"", git(self.repo, "status", "--porcelain", "--untracked-files=all"))

    def test_write_through_interruption_and_exact_recovery(self):
        from contextcanon.durable_transaction import recover_write
        from contextcanon import durable_workspace as durable
        checkpoint(self.w)
        stale = self.reopen(self.repo, self.base / "stale")
        raw = (self.repo / "parent" / NODE_FILE).read_bytes()
        node = NodeAuthority.decode(raw)
        changed = replace(node, rules=(replace(node.rules[0], statement="Interrupted edit."),)).encode()
        before = self.index.read_bytes()
        original = durable._checkpoint_locked
        with patch("contextcanon.durable_workspace._checkpoint_locked", side_effect=OSError("injected failure")):
            with self.assertRaisesRegex(TypedNodeError, "Project write interrupted"):
                self.w.edit("parent", expected=ObjectRef.of(raw), content=changed, project_owned=True)
        self.assertEqual(before, self.index.read_bytes())
        self.assertEqual(changed, (self.repo / "parent" / NODE_FILE).read_bytes())
        with self.assertRaisesRegex(TypedNodeError, "pending"):
            restore_checkpoint(self.repo, self.base / "blocked")
        with self.assertRaisesRegex(TypedNodeError, "pending"):
            checkpoint(stale, expected=ObjectRef.of(before))
        with self.assertRaisesRegex(TypedNodeError, "originating runtime"):
            recover_write(stale)
        recovered = recover_write(self.w)
        self.assertEqual("recovered", recovered["status"])
        self.assertEqual(packages(self.w), packages(self.reopen(self.repo, self.base / "recovered")))

        def published_then_failed(*args, **kwargs):
            original(*args, **kwargs)
            raise OSError("injected failure after index publication")

        with patch("contextcanon.durable_workspace._checkpoint_locked", side_effect=published_then_failed):
            with self.assertRaisesRegex(TypedNodeError, "Project write interrupted"):
                self.w.edit("parent", expected=ObjectRef.of(changed), content=raw, project_owned=True)
        published = self.index.read_bytes()
        self.assertEqual("recovered", recover_write(self.w)["status"])
        self.assertEqual(published, self.index.read_bytes())
        # A stale revision is refused before domain mutation; the journal
        # must not strand an otherwise valid project.
        with self.assertRaisesRegex(TypedNodeError, "Stale typed authority"):
            self.w.edit("parent", expected=ObjectRef.of(changed), content=changed, project_owned=True)
        self.assertFalse((self.repo / DIRECTORY / durable.PENDING).exists())
        self.assertFalse((self.control / durable.LOCAL_PENDING).exists())


    def test_readable_native_sources_exact_git_restore_and_refusal(self):
        from contextcanon import durable_workspace as durable, work_records as work
        checkpoint(self.w)
        spec = {"id":"I","owner":"reader","title":"Readable native authority","goal":"Verify",
                "criteria":["Evidence"],"priority":10,"paths":["reader"],
                "prerequisites":[],"links":[]}
        result = work.apply(self.w, {"op":"create","spec":spec}, expected=None,
                            actor="fixture", rationale="Project event", write_through=True)
        root = self.repo / DIRECTORY
        path = root / durable.NATIVE_DIRECTORY / work.FILE
        raw = path.read_bytes()
        self.assertIn(b'\n  "events": [', raw)
        self.assertEqual((self.control / work.FILE).read_bytes(),
                         durable._canonical(json.loads(raw)))
        first = self.commit("native readable record")
        self.assertIn(b"Readable native authority",
                      git(self.repo, "grep", "Readable native authority", "--", path.relative_to(self.repo).as_posix()))
        stale = self.reopen(self.repo, self.base / "native")
        self.assertEqual(result, work.observe(stale))
        # Missing, modified and unknown native source files are not repaired
        # or substituted silently from sealed evidence.
        path.unlink()
        with self.assertRaisesRegex(TypedNodeError, "Native record sources differ"):
            self.reopen(self.repo, self.base / "missing")
        path.write_bytes(raw + b" ")
        with self.assertRaisesRegex(TypedNodeError, "Native record sources differ"):
            self.reopen(self.repo, self.base / "modified")
        with self.assertRaisesRegex(TypedNodeError, "unknown bytes"):
            checkpoint(self.w, expected=ObjectRef.of(self.index.read_bytes()))
        self.assertEqual(raw + b" ", path.read_bytes())
        path.write_bytes(raw)
        unknown = path.parent / "unmanaged.json"
        unknown.write_bytes(b"{}")
        with self.assertRaisesRegex(TypedNodeError, "Unknown native"):
            self.reopen(self.repo, self.base / "unknown")
        self.assertEqual(b"{}", unknown.read_bytes())
        unknown.unlink()
        updated = work.apply(self.w, {"op":"create","spec":{**spec, "id":"J","title":"Second native issue"}},
                             expected=ObjectRef.of((self.control / work.FILE).read_bytes()),
                             actor="fixture", rationale="Second event", write_through=True)
        # Even an explicit index revision must not let a stale runtime erase
        # an already accepted native event.
        current_index = self.index.read_bytes()
        with self.assertRaisesRegex(TypedNodeError, "Native record history diverges"):
            checkpoint(stale, expected=ObjectRef.of(current_index))
        self.assertEqual(current_index, self.index.read_bytes())
        second = self.commit("second native record revision")
        diff = git(self.repo, "diff", first, second, "--", path.relative_to(self.repo).as_posix())
        self.assertIn(b"+", diff)
        self.assertIn(b"Second native issue", diff)
        clone = self.base / "native-clone"
        git(self.base, "clone", "--no-local", "--no-hardlinks", "--no-recurse-submodules",
            "-c", "core.autocrlf=true", self.repo.as_uri(), str(clone))
        git(clone, "remote", "remove", "origin")
        self.repo.rename(self.base / "repo-offline-native")
        self.control.rename(self.base / "control-offline-native")
        self.store.rename(self.base / "store-offline-native")
        self.assertEqual(updated, work.observe(self.reopen(clone, self.base / "native-clone-runtime")))
        self.assertEqual(b"", git(clone, "status", "--porcelain", "--untracked-files=all"))
        git(clone, "checkout", "--detach", first)
        self.assertEqual(result, work.observe(self.reopen(clone, self.base / "native-clone-first")))

    def test_native_source_legacy_upgrade_and_interrupted_publication(self):
        from contextcanon import durable_workspace as durable, work_records as work
        from contextcanon.durable_transaction import recover_write
        checkpoint(self.w)
        spec = {"id":"I","owner":"reader","title":"Legacy native","goal":"Verify",
                "criteria":["Evidence"],"priority":10,"paths":["reader"],
                "prerequisites":[],"links":[]}
        result = work.apply(self.w, {"op":"create","spec":spec}, expected=None,
                            actor="fixture", rationale="Project event", write_through=True)
        path = self.repo / DIRECTORY / durable.NATIVE_DIRECTORY / work.FILE
        raw = path.read_bytes()
        # Exact v1 transport has the same sealed object closure, no source file.
        value = json.loads(self.index.read_bytes())
        value["schema"] = durable.LEGACY_SCHEMA
        self.index.write_bytes(durable._canonical(value))
        path.unlink()
        path.parent.rmdir()
        (self.repo / DIRECTORY / ".gitattributes").write_bytes(durable.LEGACY_ATTRIBUTES)
        self.assertEqual(result, work.observe(self.reopen(self.repo, self.base / "legacy")))
        self.assertFalse(path.exists())
        checkpoint(self.w, expected=ObjectRef.of(self.index.read_bytes()))
        self.assertEqual(raw, path.read_bytes())
        self.assertEqual(durable.SCHEMA, json.loads(self.index.read_bytes())["schema"])
        before = self.index.read_bytes()
        real_write = durable._write

        def fail_index(target, expected, content):
            if target == self.index:
                raise OSError("injected index failure after native source publication")
            return real_write(target, expected, content)

        with patch("contextcanon.durable_workspace._write", side_effect=fail_index):
            with self.assertRaisesRegex(TypedNodeError, "Project write interrupted"):
                work.apply(self.w, {"op":"create","spec":{**spec,"id":"J"}},
                           expected=ObjectRef.of((self.control / work.FILE).read_bytes()),
                           actor="fixture", rationale="Second event", write_through=True)
        self.assertEqual(before, self.index.read_bytes())
        staged = path.read_bytes()
        self.assertNotEqual(raw, staged)
        with self.assertRaisesRegex(TypedNodeError, "pending"):
            self.reopen(self.repo, self.base / "interrupted")
        path.write_bytes(b"unknown bytes")
        with self.assertRaisesRegex(TypedNodeError, "unknown bytes"):
            recover_write(self.w)
        self.assertEqual(b"unknown bytes", path.read_bytes())
        self.assertEqual(before, self.index.read_bytes())
        path.write_bytes(staged)
        self.assertEqual("recovered", recover_write(self.w)["status"])
        self.assertEqual(work.observe(self.w), work.observe(self.reopen(self.repo, self.base / "recovered-native")))

    def test_write_through_refuses_uncheckpointed_resource_or_yaml(self):
        from contextcanon import work_records as work
        first=checkpoint(self.w)
        guide=self.repo/"parent"/"guide.md"
        guide.write_bytes(guide.read_bytes()+b"Uncheckpointed direct edit.")
        spec={"id":"I","owner":"reader","title":"Review","goal":"Verify",
              "criteria":["Evidence"],"priority":10,"paths":["reader"],"prerequisites":[],"links":[]}
        with self.assertRaisesRegex(TypedNodeError,"explicitly validate and checkpoint direct edits"):
            work.apply(self.w,{"op":"create","spec":spec},expected=None,
                       actor="fixture",rationale="Project event",write_through=True)
        self.assertEqual(first["revision"]["sha256"],ObjectRef.of(self.index.read_bytes()).sha256)
        self.assertFalse((self.control/work.FILE).exists())
        checkpoint(self.w,expected=ObjectRef(**first["revision"]))
        result=work.apply(self.w,{"op":"create","spec":spec},expected=None,
                          actor="fixture",rationale="Project event",write_through=True)
        self.assertEqual(result,work.observe(self.reopen(self.repo,self.base/"direct-recovered")))
