"""Personal Library contract: discovery is bounded and registration is not adoption."""
import json
from pathlib import Path
import tempfile
import unittest

from contextcanon.graph_cli import load_workspaces
from contextcanon.library_cli import discover, register, remove
from contextcanon.parser import ContextCanonError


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
        with self.assertRaises(ContextCanonError):
            register(self.manifest,"project",**args)
        with self.assertRaises(ContextCanonError):
            register(self.manifest,"duplicate-repo",**args)
        with self.assertRaises(ContextCanonError):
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
