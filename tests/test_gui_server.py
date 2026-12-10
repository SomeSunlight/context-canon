"""HTTP adapter contract against actual typed graph/domain infrastructure."""
import json
from pathlib import Path
import tempfile
import unittest

try:
    from fastapi.testclient import TestClient
    from contextcanon.gui_server import create_app
except ImportError:
    TestClient = None

from contextcanon.compiler import Compiler
from contextcanon.outputs import write_outputs
from contextcanon.typed_workspace import TypedWorkspace, LEGACY
from contextcanon.snapshot_engine import LocalObjectStore
from contextcanon.graph_cli import load_observation
from tests.test_typed_workspace import source, edge


@unittest.skipIf(TestClient is None, "optional GUI test dependencies")
class GuiServerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="ccgui-")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        entries = []
        for scope in ("first", "second"):
            folder = self.root / scope
            repo, ctl, store = (folder / p for p in ("r", "c", "s"))
            for p in (repo, ctl, store):
                p.mkdir(parents=True)
            (repo / ".git").mkdir()
            (repo / "parent").mkdir()
            (repo / "reader").mkdir()
            (repo / "parent" / LEGACY).write_bytes(source("p", "Parent", "P"))
            (repo / "reader" / LEGACY).write_bytes(source(
                "r", "Reader", "R", edge("Parent", "../parent", "p")))
            for p in ("parent", "reader"):
                write_outputs(Compiler(repo).compile(repo / p))
            workspace = TypedWorkspace(repo, ctl, LocalObjectStore(store),
                                       node_paths=("parent", "reader"))
            workspace.prepare()
            workspace.activate()
            entries.append({"scope": scope, "repo": scope+"/r", "control": scope+"/c",
                            "store": scope+"/s", "node_paths": ["parent","reader"]})
        self.manifest = self.root / "loaded.json"
        self.manifest.write_text(json.dumps({"schema":"contextcanon/loaded-workspaces/v1",
            "workspaces": entries, "unavailable":[{"scope":"offline","availability":"unavailable",
                                                  "reason":"Fixture unavailable"}]}), encoding="utf-8")
        self.token = "x" * 48
        self.host = "127.0.0.1:8765"
        app = create_app(self.manifest, host=self.host, token=self.token)
        self.client = TestClient(app, base_url="http://" + self.host)
        self.headers = {"Authorization":"Bearer "+self.token}
        self.library = self.client.get("/api/v1/library", headers=self.headers).json()

    def query(self, operation, **params):
        return self.client.post("/api/v1/query", headers=self.headers, json={
            "operation":operation,"observation":self.library["observation"],
            "loaded":["first","second","offline"], **params})

    def test_http_queries_are_exact_shared_api_pages(self):
        direct = load_observation(self.manifest)
        self.assertEqual(direct.contexts(direct.all_loaded())["nodes"], self.library["nodes"])
        reader = next(n for n in self.library["nodes"] if n["scope"]=="first" and n["label"]=="Reader")
        scope = direct.current_context(reader["address"])
        actual = self.query("nodes", current=reader["address"], kinds=["rule"], limit=1)
        self.assertEqual(200, actual.status_code)
        expected = direct.nodes(scope, kinds=frozenset(["rule"]))["nodes"]
        self.assertEqual(expected[:1], actual.json()["nodes"])
        self.assertTrue(actual.json()["page"]["has_more"])
        page2 = self.query("nodes", current=reader["address"], kinds=["rule"], offset=1, limit=1)
        self.assertEqual(expected[1:2], page2.json()["nodes"])
        result = self.query("detail", address=expected[0]["address"], current=reader["address"]).json()
        self.assertEqual(direct.detail(scope,expected[0]["address"])["detail"], result["detail"])
        self.assertEqual(direct.search(direct.all_loaded(),"Parent")["nodes"], self.query("search",text="Parent").json()["nodes"])
        self.assertEqual("unavailable", next(c for c in self.library["coverage"] if c["scope"]=="offline")["availability"])

    def test_scope_revision_and_request_boundary(self):
        reader = next(n for n in self.library["nodes"] if n["scope"]=="first" and n["label"]=="Reader")
        self.assertEqual(401,self.client.get("/api/v1/library").status_code)
        self.assertEqual(403,self.client.get("/api/v1/library",headers={**self.headers,"Host":"attacker.example"}).status_code)
        self.assertEqual(403,self.client.get("/api/v1/library",headers={**self.headers,"Origin":"https://attacker.example"}).status_code)
        self.assertEqual(409,self.query("nodes",observation="0"*64).status_code)
        self.assertEqual(422,self.query("nodes",loaded=["foreign"]).status_code)
        self.assertEqual(422,self.query("nodes",loaded=["second"],current=reader["address"]).status_code)
        self.assertEqual(422,self.query("detail",address=reader["address"],loaded=["second"]).status_code)
        self.assertEqual(422,self.query("nodes",limit=999).status_code)
        self.assertEqual(422,self.query("nodes",path="/etc/passwd").status_code)
        self.assertEqual(415,self.client.post("/api/v1/query",headers=self.headers,data="x").status_code)
        self.assertEqual(413,self.client.post("/api/v1/query",headers={**self.headers,"Content-Type":"application/json"},
                                               content=b"x"*66000).status_code)
        self.assertEqual("no-store",self.client.get("/api/v1/library",headers=self.headers).headers["Cache-Control"])
        self.assertIn("frame-ancestors 'none'", self.client.get("/api/v1/library",headers=self.headers).headers["Content-Security-Policy"])

    def test_refresh_never_silently_drops_failed_scope(self):
        first = self.root / "first/r/reader/CONTEXT.node.yaml"
        first.write_bytes(b"schema: invalid")
        refreshed = self.client.post("/api/v1/refresh",headers=self.headers,json={}).json()
        self.assertNotEqual(self.library["observation"],refreshed["observation"])
        self.assertEqual({"second"}, {n["scope"] for n in refreshed["nodes"]})
        self.assertEqual("unavailable",next(c for c in refreshed["coverage"] if c["scope"]=="first")["availability"])
        self.assertEqual(409,self.query("nodes").status_code)


if __name__ == "__main__":
    unittest.main()
