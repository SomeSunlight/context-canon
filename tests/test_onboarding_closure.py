import contextlib
import io
import json
import subprocess
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from contextcanon.cli import main
from contextcanon.onboarding_closure import provisional_close
from contextcanon.onboarding_handoff import build_semantic_handoff
from contextcanon.onboarding_full_closure import full_close
from contextcanon.parser import ContextCanonError
from tests import test_onboarding_placement_publish as publication


class OnboardingClosureTests(unittest.TestCase):
    def completed(self):
        def initialize(repo):
            # This fixture used the low-level prepare API. Enter via the normal
            # operator init so exact managed files are protected before Git add.
            # The project chooses the byte policy for its authored Resource.
            (repo / ".gitattributes").write_bytes(b"* text=auto eol=lf\n/docs/architecture.md -text\n")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(["onboard", "init", str(repo)]), 0)
        repo, prepared, work, source, *_ = publication.PlacementPublicationTests().make_case(initialize=initialize)
        snapshot = prepared.snapshot_root
        tasks = []
        for step, instruction, result in (
                (4, work.structure_instruction_path, work.structure_proposal_path),
                (8, work.placement_instruction_path, work.placement_proposal_path)):
            instruction.write_text("Read the frozen evidence.\n", encoding="utf-8")
            task = build_semantic_handoff(snapshot, work.root, step=step)
            task.result_path.write_bytes(result.read_bytes())
            tasks.append(task)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(["onboard", "placement-publish", str(snapshot),
                                   "--project", str(repo), "--catalog-package", str(source)]), 0)
        return repo.resolve(), snapshot.resolve(), work, source.resolve(), tasks

    def test_review_retire_retry_and_preserve_accepted_state(self):
        repo, snapshot, work, catalog, tasks = self.completed()
        keep = [repo / "CONTEXT.src.md", work.plan_path, work.placement_followup_path,
                snapshot / "placement-acceptance.json", work.structure_proposal_path,
                work.placement_proposal_path]
        before = [p.read_bytes() for p in keep]
        def close(**kwargs):
            return provisional_close(snapshot, catalog=[catalog], **kwargs)
        preview = close()
        self.assertEqual(preview["phase"], "preview")
        self.assertFalse((snapshot / "closure-13.json").exists())
        self.assertIn(tasks[1].result_path.relative_to(repo).as_posix(), preview["plan"]["delete"])
        with self.assertRaisesRegex(ContextCanonError, "exact revision"):
            close(apply=True, expected="wrong")
        from contextcanon import onboarding_closure
        remove = onboarding_closure._remove
        def interrupt(path, data):
            remove(path, data)
            raise OSError("interrupted")
        with patch.object(onboarding_closure, "_remove", interrupt), self.assertRaises(OSError):
            close(apply=True, expected=preview["revision"])
        self.assertEqual(close()["phase"], "pending")
        self.assertEqual(close(apply=True, expected=preview["revision"])["phase"], "complete")
        self.assertEqual(close()["remaining"], 0)
        for task in tasks:
            self.assertFalse(task.root.exists())
            self.assertFalse(task.zip_path.exists())
        self.assertEqual(before, [p.read_bytes() for p in keep])

    def test_explicit_reset_after_provisional_closure_can_reclose(self):
        from contextcanon.onboarding_reset import reset_onboarding
        repo, snapshot, work, catalog, _ = self.completed()
        preview = provisional_close(snapshot, catalog=[catalog])
        provisional_close(snapshot, catalog=[catalog], apply=True, expected=preview["revision"])
        receipt = (snapshot / "closure-13.json").read_bytes()
        copy = snapshot / "validated-step-08.json"
        original = copy.read_bytes()
        copy.write_bytes(original + b" ")
        with self.assertRaisesRegex(ContextCanonError, "Changed validated result"):
            reset_onboarding(snapshot, from_step=12)
        self.assertEqual((snapshot / "closure-13.json").read_bytes(), receipt)
        copy.write_bytes(original)
        reset_onboarding(snapshot, from_step=12)
        self.assertEqual((repo / ".context/closed/superseded" / (preview["revision"] + ".json")).read_bytes(), receipt)
        self.assertFalse(copy.exists())
        self.assertFalse((snapshot / "closure-13.json").exists())
        fresh = provisional_close(snapshot, catalog=[catalog])
        self.assertEqual(fresh["phase"], "preview")
        self.assertEqual(provisional_close(snapshot, catalog=[catalog], apply=True,
                                          expected=fresh["revision"])["phase"], "complete")

    def test_unimported_result_survives_clone_without_task_inputs_or_acceptance(self):
        from tests.test_onboarding_git_policy import git
        repo, snapshot, work, catalog, tasks = self.completed()
        selected = [json.loads(tasks[0].manifest_path.read_bytes())["evidence"][0]["path"]]
        tasks[0] = build_semantic_handoff(snapshot, work.root, step=4, evidence_paths=selected, refresh=True)
        raw = b'{\r\n "unreviewed": true\n}\r\n'
        tasks[0].result_path.write_bytes(raw)
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "Interrupted semantic review")
        with tempfile.TemporaryDirectory() as temp:
            clone = Path(temp).resolve() / "clone"
            git(repo, "clone", "-q", "--no-local", "-c", "core.autocrlf=true", str(repo), str(clone))
            def cloned(path):
                return clone / path.resolve().relative_to(repo)
            run = cloned(snapshot)
            tree = cloned(tasks[0].root)
            self.assertEqual(cloned(tasks[0].result_path).read_bytes(), raw)
            self.assertFalse(cloned(tasks[0].zip_path).exists())
            self.assertTrue(all(p.name in {".owner.json", "manifest.json", "RESULT.json"}
                                for p in tree.rglob("*") if p.is_file()))
            # The workflow state still owns the previous validated proposal.
            with self.assertRaisesRegex(ContextCanonError, "validated result"):
                provisional_close(run, catalog=[cloned(catalog)])
            self.assertNotEqual(cloned(work.structure_proposal_path).read_bytes(), raw)
            rebuilt = build_semantic_handoff(run, cloned(work.root), step=4)
            self.assertEqual(rebuilt.result_path.read_bytes(), raw)
            self.assertTrue(rebuilt.zip_path.is_file())
            self.assertEqual(rebuilt.zip_path.read_bytes(), tasks[0].zip_path.read_bytes())
            rebuilt.result_path.write_bytes(cloned(work.structure_proposal_path).read_bytes())
            preview = provisional_close(run, catalog=[cloned(catalog)])
            self.assertTrue(any(v.get("compact") for v in preview["plan"]["tasks"].values()))
            provisional_close(run, catalog=[cloned(catalog)], expected=preview["revision"], apply=True)

    def test_unique_result_unowned_file_and_changed_publication_refuse(self):
        _, snapshot, _, catalog, tasks = self.completed()
        task = tasks[0]
        original = task.result_path.read_bytes()
        task.result_path.write_bytes(original + b" ")
        with self.assertRaisesRegex(ContextCanonError, "retained inputs or validated result"):
            provisional_close(snapshot, catalog=[catalog])
        task.result_path.write_bytes(original)
        unknown = task.root / "operator-notes"
        unknown.write_bytes(b"private")
        with self.assertRaisesRegex(ContextCanonError, "Unexpected"):
            provisional_close(snapshot, catalog=[catalog])
        unknown.unlink()
        acceptance = snapshot / "placement-acceptance.json"
        value = json.loads(acceptance.read_bytes())
        value["review_digest"] = "bad"
        acceptance.write_text(json.dumps(value), encoding="utf-8")
        with self.assertRaisesRegex(ContextCanonError, "completed review"):
            provisional_close(snapshot, catalog=[catalog])
        self.assertFalse((snapshot / "closure-13.json").exists())
        self.assertEqual(original, task.result_path.read_bytes())

    def test_full_closure_git_clone_and_interrupted_retirement(self):
        from contextcanon import onboarding_full_closure as closure
        from contextcanon.compiler import Compiler
        from contextcanon.outputs import check_outputs
        repo, snapshot, work, catalog, _ = self.completed()
        preview = provisional_close(snapshot, catalog=[catalog])
        provisional_close(snapshot, catalog=[catalog], expected=preview["revision"], apply=True)
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-qm", "provisional state"], check=True)
        with tempfile.TemporaryDirectory() as temp:
            clone = Path(temp).resolve() / "offline checkout"
            subprocess.run(["git", "clone", "--quiet", "--no-local", str(repo), str(clone)], check=True)
            snapshot = clone / snapshot.relative_to(repo)
            work = clone / work.root.relative_to(repo)
            catalog = clone / catalog.relative_to(repo)
            sibling = snapshot.parent / "other-run" / "notes"
            sibling.parent.mkdir()
            sibling.write_bytes(b"independent")
            notes = work / "private-notes"
            notes.write_bytes(b"keep")
            with self.assertRaisesRegex(ContextCanonError, "Unrecognized"):
                full_close(snapshot, catalog=[catalog])
            self.assertTrue(notes.is_file())
            notes.unlink()
            review = full_close(snapshot, catalog=[catalog])
            self.assertTrue(review["plan"]["followups"])
            self.assertTrue(all(row["evidence"] for row in review["plan"]["followups"]))
            receipt = clone / review["receipt"]
            self.assertFalse(receipt.exists())
            apply = dict(catalog=[catalog], apply=True, expected=review["revision"])
            original = Path.rename
            def interrupt(path, destination):
                if path == snapshot:
                    raise OSError("interrupted after workspace detachment")
                return original(path, destination)
            with patch.object(Path, "rename", interrupt), self.assertRaisesRegex(OSError, "workspace detachment"):
                full_close(snapshot, **apply)
            self.assertEqual(full_close(snapshot)["phase"], "reserved")
            remove = closure._remove
            def stop_deletion(path, data):
                remove(path, data)
                raise OSError("interrupted after verified retirement")
            with patch.object(closure, "_remove", stop_deletion), self.assertRaisesRegex(OSError, "verified retirement"):
                full_close(snapshot, **apply)
            self.assertEqual(full_close(snapshot)["phase"], "retiring")
            self.assertEqual(full_close(snapshot, **apply)["phase"], "complete")
            self.assertFalse(snapshot.exists())
            self.assertFalse(work.exists())
            self.assertEqual(sibling.read_bytes(), b"independent")
            self.assertEqual(full_close(snapshot)["plan"]["followups"], review["plan"]["followups"])
            for row in review["plan"]["nodes"].values():
                node = Compiler(clone).compile(clone / row["path"])
                self.assertEqual(row["package_digest"], node.package_digest)
                self.assertEqual(check_outputs(node), [])

    def test_same_evidence_can_close_a_later_run_with_an_independent_receipt(self):
        import shutil
        repo, snapshot, work, catalog, _ = self.completed()
        review = provisional_close(snapshot, catalog=[catalog])
        provisional_close(snapshot, catalog=[catalog], expected=review["revision"], apply=True)
        with tempfile.TemporaryDirectory() as temp:
            backup = Path(temp)
            shutil.copytree(snapshot, backup / "run")
            shutil.copytree(work.root, backup / "work")
            first = full_close(snapshot, catalog=[catalog])
            full_close(snapshot, catalog=[catalog], expected=first["revision"], apply=True)
            old = (repo / first["receipt"]).read_bytes()
            shutil.copytree(backup / "run", snapshot)
            shutil.copytree(backup / "work", work.root)
            retried = full_close(snapshot, catalog=[catalog], expected=first["revision"], apply=True)
            self.assertTrue(retried["live_locator_reused"])
            self.assertTrue(snapshot.is_dir())
            second = full_close(snapshot, catalog=[catalog])
            self.assertEqual(second["phase"], "preview")
            self.assertNotEqual(first["receipt"], second["receipt"])
            self.assertEqual(second["plan"]["previous_closure"], first["revision"])
            self.assertEqual(full_close(snapshot, catalog=[catalog], expected=second["revision"],
                                        apply=True)["phase"], "complete")
            self.assertEqual(full_close(snapshot)["revision"], second["revision"])
            self.assertEqual((repo / first["receipt"]).read_bytes(), old)

    def test_nested_custom_legacy_and_migrated_runs_keep_relationship_maintenance(self):
        from contextcanon.onboarding_migration import migrate_onboarding
        from tests import test_onboarding_migration
        for migrated in (False, True):
            with self.subTest(migrated=migrated):
                fixture = test_onboarding_migration.OnboardingMigrationTests()
                self.addCleanup(fixture.doCleanups)
                helper, case, accepted = fixture.case(subtree=True, stage=12, custom=True, handoff4=True)
                repo, project, evidence, work, _, provider = case
                snapshot = evidence.snapshot_root
                if migrated:
                    migration = migrate_onboarding(project, snapshot=snapshot, workspace=work.root, apply=True)
                    snapshot = Path(migration["snapshot"])
                # Take the original provider offline after publication.
                provider.rename(provider.with_name("unavailable-provider"))
                for close in (provisional_close, full_close):
                    preview = close(snapshot, workspace=work.root)
                    self.assertEqual(close(snapshot, workspace=work.root, apply=True,
                                           expected=preview["revision"])["phase"], "complete")
                for root in accepted.catalog_roots:
                    self.assertTrue((root / ".context/package.json").is_file())
                helper.command(["build", "--all", str(repo)])
                helper.command(["check", "--all", str(repo)])
                helper.command(["propagate", "--status", "--all", str(repo)])

    def test_fresh_onboarding_to_typed_git_restore_with_independent_legacy_oracle(self):
        from tests import test_onboarding_relationships
        from contextcanon.compiler import Compiler
        from contextcanon.durable_workspace import checkpoint, restore_checkpoint
        from contextcanon.package import artifact_files
        from contextcanon.snapshot_engine import LocalObjectStore
        from contextcanon.typed_workspace import TypedWorkspace
        from tests.test_onboarding_git_policy import git

        fixture = test_onboarding_relationships.OnboardingRelationshipTests()
        self.addCleanup(fixture.doCleanups)
        case = fixture.make_case(operator_init=True)
        repo, project, prepared, work, _, provider = case
        fixture.accept_imports(case, [("Project (.)", "Workflow", "parent"), ("Project (.)", "Knowledge", "reference")])
        fixture.placement(case)
        fixture.publish(case)
        for operation in (provisional_close, full_close):
            review = operation(prepared.snapshot_root)
            self.assertEqual(operation(prepared.snapshot_root, expected=review["revision"],
                                       apply=True)["phase"], "complete")
        repo = repo.resolve()
        paths = (".", "child")
        oracle = {p: artifact_files(Compiler(repo).compile(repo / p)) for p in paths}
        original = {p: (repo / p / "CONTEXT.src.md").read_bytes() for p in paths}
        with tempfile.TemporaryDirectory(prefix="ccf-") as temp:
            base = Path(temp).resolve()
            control, store = base / "c", base / "s"
            control.mkdir()
            store.mkdir()
            typed = TypedWorkspace(repo, control, LocalObjectStore(store), node_paths=paths)
            typed.prepare()
            typed.activate()
            checkpoint(typed)
            git(repo, "add", "-A")
            git(repo, "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid", "commit", "-qm", "typed")
            clone = base / "clone"
            git(repo, "clone", "--no-local", str(repo), str(clone))
            provider.rename(provider.with_name("offline-catalog"))
            repo.rename(repo.with_name("offline-project"))
            control.rename(base / "offline-control")
            store.rename(base / "offline-store")
            restored = restore_checkpoint(clone, base / "restored")
            fresh = TypedWorkspace(clone, Path(restored["control"]), LocalObjectStore(Path(restored["store"])),
                                   node_paths=paths)
            for root, result in fresh.build().items():
                self.assertEqual(artifact_files(result), oracle[root.relative_to(clone).as_posix()])
            fresh.rollback_activation()
            for p in paths:
                self.assertEqual((clone / p / "CONTEXT.src.md").read_bytes(), original[p])
                self.assertEqual(artifact_files(Compiler(clone).compile(clone / p)), oracle[p])
