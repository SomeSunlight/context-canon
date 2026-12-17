"""Explicit policy upgrade and exact Git restoration, never implicit staging."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from contextcanon.cli import main
from contextcanon.onboarding import prepare_onboarding_evidence
from contextcanon.onboarding_git_policy import update_policy
from contextcanon.onboarding_proposal import load_evidence_snapshot
from contextcanon.onboarding_workspace import open_inventory_workspace
from contextcanon.onboarding_inventory import refresh_inventory
from contextcanon.parser import ContextCanonError


def git(root, *args, check=True):
    result = subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=False)
    if check and result.returncode:
        raise AssertionError(result.stderr.decode("utf-8", errors="replace"))
    return result


class OnboardingGitPolicyTests(unittest.TestCase):
    def test_in_place_preview_and_git_round_trip(self):
        for autocrlf in ("true", "false"):
            with self.subTest(autocrlf=autocrlf), tempfile.TemporaryDirectory(prefix="ccgp-") as temp:
                base = Path(temp).resolve()
                repo = base / "repo"
                repo.mkdir()
                git(repo, "init", "-q")
                git(repo, "config", "core.autocrlf", autocrlf)
                git(repo, "config", "user.name", "Fixture")
                git(repo, "config", "user.email", "fixture@example.invalid")
                project = repo / "Nested project"
                project.mkdir()
                workspace = project / "custom review"
                root_user = b"# user prefix\r\nprivate/\r\n"
                root_suffix = b"# user suffix\n*.secret\n"
                nested_user = b"# nested rules\r\nuser-cache/\r\n"
                old = (b"# >>> ContextCanon shared onboarding scratch (managed)\r\n"
                       b"/contextcanon-onboarding-*/\r\n/.context/onboarding/**\r\n"
                       b"/.context/onboarding-migrations/\r\n"
                       b"# <<< ContextCanon shared onboarding scratch (managed)\r\n")
                (repo / ".gitignore").write_bytes(root_user + old + root_suffix)
                (project / ".gitignore").write_bytes(nested_user +
                    b"# >>> ContextCanon onboarding (managed)\r\n**/.context/onboarding/**\r\n/custom review/\r\n"
                    b"# <<< ContextCanon onboarding (managed)\r\n")
                attrs = b"# user attributes\r\n* text=auto eol=lf\r\n"
                (repo / ".gitattributes").write_bytes(attrs)
                original = {p: p.read_bytes() for p in
                            (repo / ".gitignore", project / ".gitignore", repo / ".gitattributes")}
                preview = update_policy(project, workspace)
                self.assertEqual(original, {p: p.read_bytes() for p in original})
                self.assertFalse(git(repo, "ls-files", "--stage").stdout)
                self.assertTrue(preview["workspace_in_repository"])
                with self.assertRaisesRegex(ContextCanonError, "Stale"):
                    update_policy(project, workspace, apply=True, expected="0" * 64)
                self.assertEqual(original, {p: p.read_bytes() for p in original})
                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    status = main(["onboard", "git-policy", str(project), "--workspace", str(workspace),
                                   "--apply", "--expected", preview["revision"]])
                self.assertEqual(0, status)
                self.assertEqual("applied", json.loads(stdout.getvalue())["status"])
                self.assertTrue((repo / ".gitignore").read_bytes().startswith(root_user))
                self.assertIn(root_suffix, (repo / ".gitignore").read_bytes())
                self.assertTrue((project / ".gitignore").read_bytes().startswith(nested_user))
                self.assertTrue((repo / ".gitattributes").read_bytes().startswith(attrs))
                self.assertFalse(git(repo, "ls-files", "--stage").stdout)
                self.assertFalse(any(row["changed"] for row in update_policy(project, workspace)["files"]))

                work = open_inventory_workspace(project, workspace)
                docs = project / "docs"
                docs.mkdir()
                content = {"lf.md": b"# LF\nOne\n", "crlf.md": b"# CRLF\r\nTwo\r\n",
                           "mixed.md": b"# Mixed\r\nThree\nFour\r\n"}
                for name, raw in content.items():
                    (docs / name).write_bytes(raw)
                review_doc = workspace / "docs" / "review.md"
                review_doc.parent.mkdir()
                review_doc.write_bytes(b"Reviewed human notes\r\n")
                other = project / "other review"
                open_inventory_workspace(project, other)
                nested_review = other / "docs" / "internal.md"
                nested_review.parent.mkdir()
                nested_review.write_bytes(b"Do not inventory this\n")
                prepared = prepare_onboarding_evidence(project)
                self.assertEqual({"docs/" + name for name in content},
                                 {entry.path for entry in prepared.included})
                inv = refresh_inventory(project, work.inventory_path)
                self.assertFalse(any(row.path.startswith(("custom review/", "other review/")) for row in inv.rows))
                with self.assertRaisesRegex(ContextCanonError, "onboarding-workspace"):
                    prepare_onboarding_evidence(project, explicit_paths=["other review/docs/internal.md"])
                binary = repo / ".context" / "versions" / "fixture" / "CONTEXT" / "asset.bin"
                binary.parent.mkdir(parents=True)
                binary.write_bytes(b"\x00\xff\r\n\x80\n")
                scratch = workspace / "handoffs" / "STEP-04" / "copy.md"
                scratch.parent.mkdir(parents=True)
                scratch.write_bytes(b"Reproducible copy\n")
                self.assertEqual(0, git(repo, "check-ignore", "--no-index", str(scratch), check=False).returncode)
                expected = {prepared.manifest_path: prepared.manifest_path.read_bytes(),
                            work.plan_path: work.plan_path.read_bytes(), review_doc: review_doc.read_bytes(),
                            nested_review: nested_review.read_bytes(), binary: binary.read_bytes()}
                expected.update({prepared.snapshot_root / "evidence" / "docs" / name: raw
                                 for name, raw in content.items()})
                for path in expected:
                    self.assertEqual(1, git(repo, "check-ignore", "--no-index", str(path), check=False).returncode, str(path))
                git(repo, "add", "-A")
                git(repo, "commit", "-qm", "Explicit fixture checkpoint")
                for path, raw in expected.items():
                    rel = path.relative_to(repo).as_posix()
                    self.assertEqual(raw, git(repo, "show", "HEAD:" + rel).stdout, rel)
                clone = base / "clone"
                git(base, "-c", "core.autocrlf=" + ("false" if autocrlf == "true" else "true"),
                    "clone", "-q", "--no-local", str(repo), str(clone))
                for path, raw in expected.items():
                    rel = path.relative_to(repo)
                    self.assertEqual(raw, (clone / rel).read_bytes(), str(rel))
                load_evidence_snapshot(clone / prepared.snapshot_root.relative_to(repo))
                self.assertFalse(git(clone, "status", "--porcelain").stdout)

    def test_unmanaged_workspace_and_duplicate_markers_refuse_without_write(self):
        with tempfile.TemporaryDirectory(prefix="ccgp-") as temp:
            repo = Path(temp).resolve()
            git(repo, "init", "-q")
            workspace = repo / "custom"
            workspace.mkdir()
            (workspace / "README.md").write_bytes(b"User project\n")
            with self.assertRaisesRegex(ContextCanonError, "without ContextCanon onboarding marker"):
                update_policy(repo, workspace)
            self.assertFalse((repo / ".gitignore").exists())
            path = repo / ".gitignore"
            raw = b"# >>> ContextCanon onboarding (managed)\n# >>> ContextCanon onboarding (managed)\n# <<< ContextCanon onboarding (managed)\n"
            path.write_bytes(raw)
            with self.assertRaisesRegex(ContextCanonError, "duplicate"):
                update_policy(repo, repo / "new")
            self.assertEqual(raw, path.read_bytes())
            self.assertFalse((repo / ".gitattributes").exists())
