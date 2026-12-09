"""Focused I0 tests; use disposable local Git repositories, never remote data."""
from pathlib import Path
import shutil
import tempfile
import unittest

from scripts.mvr_corpus import canonical_bytes, checkout_raw, freeze, git, summary, verify


@unittest.skipUnless(shutil.which("git"), "Git is required")
class CorpusCaptureTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / "source"
        self.source.mkdir()
        git(self.source, "init", "--template=")
        git(self.source, "config", "user.name", "Corpus test")
        git(self.source, "config", "user.email", "corpus@example.invalid")
        git(self.source, "config", "core.autocrlf", "false")
        (self.source / ".gitattributes").write_bytes(b"hidden.bin export-ignore\n*.ps1 text eol=crlf\n")
        (self.source / "test.ps1").write_bytes(b"one\ntwo\n")
        (self.source / "hidden.bin").write_bytes(b"\x00\xff\r\n")
        (self.source / "CONTEXT.src.md").write_bytes(b"# Frozen\n")
        (self.source / ".context").mkdir()
        (self.source / ".context/package.json").write_bytes(b"{}")
        git(self.source, "add", "-A")
        git(self.source, "commit", "-m", "first")
        self.commit = git(self.source, "rev-parse", "HEAD").decode().strip()
        (self.source / "CONTEXT.src.md").write_bytes(b"# New head\n")
        git(self.source, "add", "-A")
        git(self.source, "commit", "-m", "second")
        (self.source / "CONTEXT.src.md").write_bytes(b"# Uncommitted\n")
        (self.source / "untracked.txt").write_bytes(b"not in Git")

    def test_exact_old_commit_raw_bytes_and_offline_independence(self):
        before = git(self.source, "status", "--porcelain")
        snap = self.root / "frozen"
        data = freeze(self.source, snap, self.commit)
        self.assertEqual(before, git(self.source, "status", "--porcelain"))
        self.assertEqual(b"# Frozen\n", git(snap / "repository.git", "show",
                                            self.commit + ":CONTEXT.src.md"))
        self.assertEqual(b"\x00\xff\r\n", git(snap / "repository.git", "show",
                                              self.commit + ":hidden.bin"))
        self.assertNotIn("untracked.txt", [e["path"] for e in data["entries"]])
        self.assertEqual(1, summary(data)["package_manifests"])
        self.source.rename(self.root / "unavailable")
        self.assertEqual(data, verify(snap, self.commit))

    def test_raw_checkout_preserves_blobs_despite_attributes(self):
        snap = self.root / "frozen"
        freeze(self.source, snap, self.commit)
        checkout = self.root / "checkout"
        checkout_raw(snap / "repository.git", checkout, self.commit)
        self.assertEqual(b"one\ntwo\n", (checkout / "test.ps1").read_bytes())
        self.assertEqual(b"", git(checkout, "status", "--porcelain"))
        with self.assertRaisesRegex(ValueError, "already exists"):
            checkout_raw(snap / "repository.git", checkout, self.commit)

    def test_repeatability_and_no_overwrite(self):
        first, second = self.root / "first", self.root / "second"
        a = freeze(self.source, first, self.commit)
        b = freeze(self.source, second, self.commit)
        self.assertEqual(canonical_bytes(a), canonical_bytes(b))
        with self.assertRaisesRegex(ValueError, "already exists"):
            freeze(self.source, first, self.commit)
        self.assertEqual(a, verify(first, self.commit))

    def test_reject_non_exact_ref_and_live_target(self):
        with self.assertRaisesRegex(ValueError, "exact"):
            freeze(self.source, self.root / "ref", "HEAD")
        with self.assertRaisesRegex(ValueError, "outside"):
            freeze(self.source, self.source / "frozen", self.commit)

    def test_manifest_tampering_and_wrong_commit_fail(self):
        snap = self.root / "frozen"
        freeze(self.source, snap, self.commit)
        with self.assertRaisesRegex(ValueError, "ref does not match"):
            verify(snap, "0" * 40)
        (snap / "manifest.json").write_bytes(b"{}\n")
        with self.assertRaisesRegex(ValueError, "manifest"):
            verify(snap, self.commit)

    def test_external_alternates_are_rejected(self):
        snap = self.root / "frozen"
        freeze(self.source, snap, self.commit)
        path = snap / "repository.git/objects/info/alternates"
        path.write_text(str(self.source / ".git/objects") + "\n")
        with self.assertRaisesRegex(ValueError, "external object store"):
            verify(snap, self.commit)


if __name__ == "__main__":
    unittest.main()
