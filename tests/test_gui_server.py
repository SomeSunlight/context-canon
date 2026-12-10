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
            topic = ('\n## Local Topics\n\n### Read guide\n\nWhen useful:\n\n'
                     'Required:\n- Resource: \x60guide.md\x60\n'
                     '  <!-- ctx:resource id="GUIDE" -->\n'
                     '<!-- ctx:topic id="T" -->\n')
            (repo / "parent" / "guide.md").write_bytes(b"# Exact guide\n\n<!-- private machine comment -->\n\n**Bold**\n\n[Details](details%20file.md)\n")
            (repo / "parent" / "details file.md").write_bytes(b"# Old exact detail\n\n[Back](guide.md)\n")
            (repo / "parent" / LEGACY).write_bytes(source("p", "Parent", "P", topic=topic))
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

    def test_effective_context_and_topic_use_shared_read_contract(self):
        reader = next(n for n in self.library["nodes"] if n["scope"]=="first" and n["label"]=="Reader")
        app=load_observation(self.manifest)
        scope=app.current_context(reader["address"])
        expected=app.effective_context(scope,reader["address"])
        actual=self.query("effective-context",address=reader["address"],current=reader["address"])
        self.assertEqual(200,actual.status_code,actual.text)
        actual=actual.json()
        del actual["observation"]
        self.assertEqual(expected,actual)
        topic=self.query("effective-topic",address=reader["address"],text="T")
        self.assertEqual(200,topic.status_code,topic.text)
        result=topic.json()
        del result["observation"]
        self.assertEqual(app.effective_topic(scope,reader["address"],"T"),result)
        self.assertEqual(422,self.query("effective-context",address=reader["address"],loaded=["second"]).status_code)
        self.assertEqual(409,self.query("effective-context",address=reader["address"],observation="0"*64).status_code)

    def test_agent_preview_is_exact_cli_output_and_distinct_from_legacy(self):
        import contextlib
        from hashlib import sha256
        import io
        from unittest.mock import patch
        from contextcanon.cli import main
        reader = next(n for n in self.library["nodes"] if n["scope"]=="first" and n["label"]=="Reader")
        address = reader["address"]
        app = load_observation(self.manifest)
        scope = app.current_context(address)
        raw = io.BytesIO()
        out = io.TextIOWrapper(raw,encoding="utf-8")
        errors = io.StringIO()
        with patch("sys.stdout",out), contextlib.redirect_stderr(errors):
            code = main(["context","--manifest",str(self.manifest),"--scope","first","--node","reader",
                         "--expect-revision",reader["revision"]])
        out.flush()
        self.assertEqual(0,code,errors.getvalue())
        expected = raw.getvalue()
        preview = self.query("context-preview",address=address,current=address)
        self.assertEqual(200,preview.status_code,preview.text)
        data = preview.json()["preview"]
        self.assertEqual(expected,data["text"].encode("utf-8"))
        self.assertEqual({"sha256":sha256(expected).hexdigest(),"size":len(expected)},data["revision"])
        self.assertEqual(expected,app.context_preview_bytes(scope,address))
        download = self.query("download-preview",address=address)
        self.assertEqual(200,download.status_code)
        self.assertEqual(expected,download.content)
        self.assertEqual("application/octet-stream",download.headers["content-type"])
        self.assertNotEqual(expected,self.query("download",address=address).content)
        self.assertEqual(422,self.query("context-preview",address=address,loaded=["second"]).status_code)
        self.assertEqual(409,self.query("download-preview",address=address,observation="0"*64).status_code)
        accepted=next(n for n in app.nodes(scope,kinds=frozenset(("context",)))["nodes"]
                      if n["role"]=="accepted-parent")
        self.assertEqual(422,self.query("context-preview",address=accepted["address"]).status_code)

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

    def test_exact_documents_and_topic_links_stay_bound_to_observation(self):
        from hashlib import sha256
        parent = next(n for n in self.library["nodes"] if n["scope"]=="first" and n["label"]=="Parent")
        reader = next(n for n in self.library["nodes"] if n["scope"]=="first" and n["label"]=="Reader")
        direct = load_observation(self.manifest)
        scope = direct.current_context(reader["address"])
        old_content = b"# Exact guide\n\n<!-- private machine comment -->\n\n**Bold**\n\n[Details](details%20file.md)\n"
        rows = self.query("nodes", current=reader["address"], kinds=["topic"]).json()["nodes"]
        accepted = next(n for n in rows if n["role"]=="accepted-parent")
        links = self.query("links", address=accepted["address"], current=reader["address"]).json()["links"]
        self.assertEqual(1, len(links))
        target = links[0]["target"]
        self.assertEqual("required", links[0]["declaration"]["intent"])
        self.assertTrue(links[0]["in_scope"])
        self.assertEqual(sha256(old_content).hexdigest(), target["revision"])
        doc = self.query("document", address=target["address"], current=reader["address"]).json()
        self.assertEqual(old_content.decode(), doc["document"]["text"])
        self.assertEqual(direct.document(scope,target["address"])["document"], doc["document"])
        response = self.query("download", address=target["address"], current=reader["address"])
        self.assertEqual(old_content,response.content)
        self.assertEqual("application/octet-stream",response.headers["content-type"])
        self.assertEqual("attachment",response.headers["content-disposition"])
        self.assertEqual(422,self.query("download",address=target["address"],loaded=["second"]).status_code)
        self.assertEqual(422,self.query("document",address="/etc/passwd").status_code)
        imported = next(n for n in self.query("nodes",current=reader["address"],kinds=["context"]).json()["nodes"]
                        if n["role"]=="accepted-parent")
        official = self.query("download",address=imported["address"],current=reader["address"])
        self.assertEqual(direct.document_bytes(scope,imported["address"]),official.content)
        self.assertIn(b"Parent",official.content)
        # The headless CLI uses the same exact bytes and graph relationships.
        import contextlib
        import io
        from unittest.mock import patch
        from contextcanon.cli import main
        prefix = ["graph","--manifest",str(self.manifest),"--current",reader["address"]]
        raw = io.BytesIO()
        out = io.TextIOWrapper(raw,encoding="utf-8")
        errors = io.StringIO()
        with patch("sys.stdout",out), contextlib.redirect_stderr(errors):
            code = main(prefix+["export",target["address"]])
        out.flush()
        self.assertEqual(0,code,errors.getvalue())
        self.assertEqual(old_content,raw.getvalue())
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(errors):
            code = main(prefix+["--json","links",accepted["address"],"--kind","requires"])
        self.assertEqual(0,code,errors.getvalue())
        self.assertEqual(links,json.loads(stdout.getvalue())["links"])
        current = self.query("download",address=parent["address"]).content
        self.assertEqual((self.root/"first/r/parent/CONTEXT.md").read_bytes(),current)
        (self.root/"first/r/parent/guide.md").write_bytes(b"# New guide\n")
        self.assertEqual(old_content,self.query("download",address=target["address"]).content)
        refreshed = self.client.post("/api/v1/refresh",headers=self.headers,json={}).json()
        self.assertNotEqual(self.library["observation"],refreshed["observation"])
        self.assertEqual(409,self.query("download",address=target["address"]).status_code)
        self.library=refreshed
        self.assertEqual(old_content,self.query("download",address=target["address"]).content)
        # The new observed current file is different; no alias to the accepted bytes.
        new_parent=next(n for n in refreshed["nodes"] if n["scope"]=="first" and n["label"]=="Parent")
        local = self.query("nodes",current=new_parent["address"],kinds=["resource"]).json()["nodes"][0]
        self.assertEqual(b"# New guide\n",self.query("download",address=local["address"]).content)

    def test_relative_package_links_are_exact_and_never_escape(self):
        reader = next(n for n in self.library["nodes"] if n["scope"]=="first" and n["label"]=="Reader")
        parent = next(n for n in self.library["nodes"] if n["scope"]=="first" and n["label"]=="Parent")
        topics = self.query("nodes",current=reader["address"],kinds=["topic"]).json()["nodes"]
        accepted = next(n for n in topics if n["role"]=="accepted-parent")
        guide = self.query("links",address=accepted["address"],current=reader["address"]).json()["links"][0]["target"]
        def resolve(href, **kwargs):
            response = self.query("resolve-link",address=guide["address"],text=href, **kwargs)
            self.assertEqual(200,response.status_code,response.text)
            return response.json()["resolution"]
        resolved = resolve("details%20file.md",current=reader["address"])
        self.assertEqual("resolved", resolved["status"])
        detail = resolved["target"]
        self.assertEqual("package-file",detail["kind"])
        exact = b"# Old exact detail\n\n[Back](guide.md)\n"
        self.assertEqual(exact,self.query("download",address=detail["address"]).content)
        back=self.query("resolve-link",address=detail["address"],text="guide.md").json()["resolution"]
        self.assertEqual(guide["address"],back["target"]["address"])
        self.assertEqual("section",resolve("details%20file.md#section")["fragment"])
        for href, status in (("../missing.md","not-in-package"),("../../../../etc/passwd","outside-package"),
                             ("%2e%2e/%2e%2e/%2e%2e/%2e%2e/etc/passwd","outside-package"),
                             ("/etc/passwd","external-or-absolute"),("https://example.com/x","external-or-absolute"),
                             ("//example.com/x","external-or-absolute"),("C:\\Windows\\file","external-or-absolute"),
                             ("%5cetc","unsupported"),("details%20file.md?x=1","unsupported"),
                             ("details%2520file.md","not-in-package"),("bad%ff","unsupported"),
                             ("#heading","fragment-only"),("not-present.md","not-in-package")):
            with self.subTest(href=href):
                result=resolve(href)
                self.assertEqual(status,result["status"])
                self.assertIsNone(result["target"])
        self.assertEqual(422,self.query("resolve-link",address=guide["address"],text="details%20file.md",loaded=["second"]).status_code)
        # CLI and HTTP resolution are the same headless contract.
        import contextlib, io
        from contextcanon.cli import main
        out=io.StringIO()
        with contextlib.redirect_stdout(out),contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(0,main(["graph","--manifest",str(self.manifest),"--json","--current",reader["address"],
                                    "resolve-link",guide["address"],"details%20file.md"]))
        self.assertEqual(resolved,json.loads(out.getvalue())["resolution"])
        (self.root/"first/r/parent/details file.md").write_bytes(b"# New detail\n")
        self.assertEqual(exact,self.query("download",address=detail["address"]).content)
        updated=self.client.post("/api/v1/refresh",headers=self.headers,json={}).json()
        self.assertEqual(409,self.query("resolve-link",address=guide["address"],text="details%20file.md").status_code)
        self.library=updated
        self.assertEqual(detail["address"],resolve("details%20file.md")["target"]["address"])
        self.assertEqual(exact,self.query("download",address=detail["address"]).content)
        current_parent=next(n for n in updated["nodes"] if n["scope"]=="first" and n["label"]=="Parent")
        current_guide=self.query("nodes",current=current_parent["address"],kinds=["resource"]).json()["nodes"][0]
        new_detail=self.query("resolve-link",address=current_guide["address"],text="details%20file.md").json()["resolution"]["target"]
        self.assertNotEqual(detail["address"],new_detail["address"])
        self.assertEqual(b"# New detail\n",self.query("download",address=new_detail["address"]).content)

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
