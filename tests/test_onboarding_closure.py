import contextlib
import io
import json
import unittest
from unittest.mock import patch

from contextcanon.cli import main
from contextcanon.onboarding_closure import provisional_close
from contextcanon.onboarding_handoff import build_semantic_handoff
from contextcanon.parser import ContextCanonError
from tests import test_onboarding_placement_publish as publication


class OnboardingClosureTests(unittest.TestCase):
    def completed(self):
        repo, prepared, work, source, *_ = publication.PlacementPublicationTests().make_case()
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
        return repo, snapshot, work, source, tasks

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
