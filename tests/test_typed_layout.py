import unittest
from unittest.mock import patch

from contextcanon.durable_workspace import checkpoint
from contextcanon.package import compiled_package
from contextcanon.typed_layout import projection_layout
from contextcanon.typed_nodes import TypedNodeError
from contextcanon.typed_retained_layout import retained_layout
from contextcanon.version_store import install_version
from tests import test_typed_workspace
from tests.test_onboarding_git_policy import git


class LayoutTests(unittest.TestCase):
    def setUp(self):
        self.fixture = test_typed_workspace.TypedWorkspaceTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.repo = self.fixture.repo
        git(self.repo, "init", "-q")
        package = compiled_package(self.fixture.expected["parent"])
        self.carrier = install_version(self.repo / "reader", self.repo / "parent", package)
        self.w = self.fixture.activate()
        checkpoint(self.w)

    def test_projections_refuse_unknown_and_resume_after_interruption(self):
        from contextcanon import typed_layout
        guide = self.repo / "parent/CONTEXT.md"
        original = guide.read_bytes()
        review = projection_layout(self.w, "on-demand")
        guide.write_bytes(b"User modification")
        with self.assertRaisesRegex(TypedNodeError, "Unrecognized"):
            projection_layout(self.w, "on-demand", expected=review["revision"])
        guide.write_bytes(original)
        remove = typed_layout._remove
        def interrupt(path, data):
            remove(path, data)
            raise OSError("interrupted")
        with patch.object(typed_layout, "_remove", interrupt), self.assertRaises(OSError):
            projection_layout(self.w, "on-demand", expected=review["revision"])
        projection_layout(self.w, "on-demand", expected=review["revision"])
        self.assertFalse(guide.exists())
        self.assertTrue((self.repo / "ref/guide.md").is_file())
        back = projection_layout(self.w, "compatibility")
        projection_layout(self.w, "compatibility", expected=back["revision"])
        self.assertEqual(guide.read_bytes(), original)

    def test_retained_history_requires_visibility_ownership_and_exact_recovery(self):
        from contextcanon import typed_retained_layout
        gitignore = self.repo / ".gitignore"
        gitignore.write_bytes(b"/.context/retained/\n")
        with self.assertRaisesRegex(TypedNodeError, "excluded by Git"):
            retained_layout(self.w, "compact")
        gitignore.unlink()
        other = self.repo / "other"
        other.mkdir()
        (other / "CONTEXT.node.yaml").write_bytes(b"Independent Node")
        with self.assertRaisesRegex(TypedNodeError, "all project Nodes"):
            retained_layout(self.w, "compact")
        (other / "CONTEXT.node.yaml").unlink()
        run = self.repo / ".context/onboarding/run/manifest.json"
        run.parent.mkdir(parents=True)
        run.write_bytes(b"Independent run")
        with self.assertRaisesRegex(TypedNodeError, "Active onboarding"):
            retained_layout(self.w, "compact")
        run.unlink()
        extra = self.carrier / "private.txt"
        extra.write_bytes(b"preserve")
        with self.assertRaisesRegex(TypedNodeError, "Unrecognized"):
            retained_layout(self.w, "compact")
        extra.unlink()
        before = {p: p.read_bytes() for p in self.carrier.rglob("*") if p.is_file()}
        review = retained_layout(self.w, "compact")
        remove = typed_retained_layout._remove
        def interrupt(path, data):
            remove(path, data)
            raise OSError("interrupted")
        with patch.object(typed_retained_layout, "_remove", interrupt), self.assertRaises(OSError):
            retained_layout(self.w, "compact", expected=review["revision"])
        retained_layout(self.w, "compact", expected=review["revision"])
        self.assertTrue(all(not p.exists() for p in before))
        run.write_bytes(b"Fresh run requesting its legacy catalog")
        back = retained_layout(self.w, "expanded")
        envelope = next((self.repo / ".context/retained/objects").rglob("*.cco"))
        exact = envelope.read_bytes()
        envelope.write_bytes(exact + b"extra")
        with self.assertRaises(TypedNodeError):
            retained_layout(self.w, "expanded", expected=back["revision"])
        self.assertTrue(all(not p.exists() for p in before))
        envelope.write_bytes(exact)
        retained_layout(self.w, "expanded", expected=back["revision"])
        self.assertEqual(before, {p: p.read_bytes() for p in before})
        self.assertEqual(run.read_bytes(), b"Fresh run requesting its legacy catalog")
        run.unlink()
        ref = compiled_package(self.fixture.expected["ref"])
        install_version(self.repo / "reader", self.repo / "ref", ref)
        next_review = retained_layout(self.w, "compact")
        self.assertEqual(next_review["packages"], 2)
        retained_layout(self.w, "compact", expected=next_review["revision"])
        self.assertEqual(retained_layout(self.w, "expanded")["packages"], 2)
