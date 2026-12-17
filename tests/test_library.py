"""Personal Library contract: discovery is bounded and registration is not adoption."""
import json
from pathlib import Path
import tempfile
import unittest

from contextcanon.graph_cli import load_workspaces
from contextcanon.library_cli import discover, register, remove
from contextcanon.dependency_core import GraphError


class LibraryTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.repo=self.root/"repo"
        self.repo.mkdir()
        (self.repo/".git").mkdir()
        (self.repo/"node").mkdir()
        (self.repo/"node"/"CONTEXT.src.md").write_text("not loaded",encoding="utf-8")
        self.control=self.root/"control"
        self.store=self.root/"store"
        self.control.mkdir()
        self.store.mkdir()
        self.manifest=self.root/"library.json"

    def test_bounded_discovery_no_read_or_adoption(self):
        original=(self.repo/"node"/"CONTEXT.src.md").read_bytes()
        result=discover(self.root)
        self.assertTrue(result["complete"])
        self.assertEqual([{"path":"repo/node","repository":str(self.repo.resolve()),
                           "node_path":"node","formats":["CONTEXT.src.md"]}],result["candidates"])
        self.assertFalse(discover(self.root,max_depth=0)["complete"])
        self.assertFalse(discover(self.root,max_entries=1)["complete"])
        self.assertEqual(original,(self.repo/"node"/"CONTEXT.src.md").read_bytes())
        self.assertFalse(self.manifest.exists())
        self.assertEqual([],list(self.control.iterdir()))
        self.assertEqual([],list(self.store.iterdir()))

    def test_local_remote_registry_only(self):
        args={"repo":self.repo,"control":self.control,"store":self.store,"node_paths":["node"]}
        register(self.manifest,"project",**args)
        before=self.manifest.read_bytes()
        with self.assertRaises(GraphError):
            register(self.manifest,"project",**args)
        with self.assertRaises(GraphError):
            register(self.manifest,"duplicate-repo",**args)
        with self.assertRaises(GraphError):
            register(self.manifest,"secret",remote="https://token@example.org/repo")
        self.assertEqual(before,self.manifest.read_bytes())
        register(self.manifest,"remote",remote="https://example.org/repo.git")
        workspaces,unavailable,_=load_workspaces(self.manifest)
        self.assertEqual(["project"],list(workspaces))
        self.assertEqual("unknown",unavailable[0].availability.value)
        self.assertEqual("remote",unavailable[0].scope)
        remove(self.manifest,"project")
        self.assertEqual([],json.loads(self.manifest.read_text(encoding="utf-8"))["workspaces"])
        self.assertTrue(self.repo.is_dir())
        self.assertEqual([],list(self.control.iterdir()))
        self.assertEqual([],list(self.store.iterdir()))


class SchemaTests(unittest.TestCase):
    def test_inspect_diagnostics_leave_bytes_untouched(self):
        from contextlib import redirect_stderr
        from io import StringIO
        from contextcanon.cli import main
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "CONTEXT.node.yaml"
            for content, message in (
                ("schema: contextcanon/node/v2", "Please update ContextCanon"),
                ("schema: contextcanon/other/v9", "Unknown"),
                ("schema: contextcanon/node/v2x", "Malformed"),
                ("name: X", "Missing schema"),
                ("schema: [", "Invalid Node YAML"),
                ("schema: contextcanon/node/v1", "node: missing"),
            ):
                with self.subTest(content=content):
                    target.write_bytes(content.encode())
                    with redirect_stderr(StringIO()) as errors:
                        self.assertEqual(2, main(["library", "inspect", "--root", tmp]))
                    self.assertIn(message, errors.getvalue())
                    self.assertEqual("Please update" in errors.getvalue(), content.endswith("/v2"))
                    self.assertEqual(content.encode(), target.read_bytes())
                    self.assertEqual([target], list(target.parent.iterdir()))

    def test_raw_pin_verification_ignores_no_files(self):
        import subprocess
        from contextcanon.personal import pinned_files, acquire
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            def git(*args):
                return subprocess.check_output(["git", "-C", tmp, *args]).decode().strip()

            git("init", "-q")
            path = repo / "guide.md"
            path.write_bytes(b"exact\n")
            git("-c", "core.autocrlf=false", "add", "guide.md")
            git("-c", "user.name=Fixture", "-c", "user.email=test@example.invalid", "commit", "-qm", "test")
            revision = git("rev-parse", "HEAD")
            path.unlink()
            pinned_files(repo, revision, create=True)
            self.assertEqual(b"exact\n", path.read_bytes())
            git("update-index", "--assume-unchanged", "guide.md")
            path.write_bytes(b"other\n")
            with self.assertRaisesRegex(GraphError, "Cached bytes"):
                pinned_files(repo, revision)
            path.unlink()
            with self.assertRaisesRegex(GraphError, "Missing files"):
                pinned_files(repo, revision)
            with patch("contextcanon.personal.git") as command:
                for url in ("https://user:secret@example.org/r", "http://example.org/r",
                            "https://example.org/r?token=secret", "file:///tmp/repo"):
                    with self.assertRaises(GraphError) as error:
                        acquire(repo, url, "HEAD")
                    self.assertNotIn("secret", str(error.exception))
                command.assert_not_called()

    def test_discover_sibling_projects_with_independent_scopes(self):
        from contextcanon.personal import Profile
        from tests.test_typed_workspace import source
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            parent = base / "company"
            for name in ["one", "two"]:
                repo = parent / name
                (repo / ".git").mkdir(parents=True)
                (repo / "CONTEXT.src.md").write_bytes(source(name, name, "R"))
            p = Profile(base / "profile")
            p.add(str(parent), "")
            workspaces, unavailable, _ = p.load()
            self.assertEqual(2, len(workspaces))
            self.assertFalse(unavailable)
            p.runtime.cleanup()
