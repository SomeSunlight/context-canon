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
        app = create_app(self.manifest, host=self.host, token=self.token, edit_scopes=("first",),
                         processing_manifest=self.manifest,work_edit_scopes=("first",))
        self.client = TestClient(app, base_url="http://" + self.host)
        self.headers = {"Authorization":"Bearer "+self.token}
        self.library = self.client.get("/api/v1/library", headers=self.headers).json()

    def query(self, operation, **params):
        return self.client.post("/api/v1/query", headers=self.headers, json={
            "operation":operation,"observation":self.library["observation"],
            "loaded":["first","second","offline"], **params})

    def test_tree_order_and_moving_rules(self):
        from contextcanon.typed_nodes import NODE_FILE, NodeAuthority
        roots = [n for n in self.library["nodes"] if n["scope"] == "first"]
        self.assertEqual(["Parent", "Reader"], [n["label"] for n in roots])
        rule = self.query("nodes", current=roots[1]["address"], roles=["local"], kinds=["rule"]).json()["nodes"][0]
        spec = dict(observation=self.library["observation"], loaded=["first"], address=roots[1]["address"],
                    sources=[rule["address"]], cut=False)
        self.library = self.client.post("/api/v1/paste-rules", headers=self.headers, json=spec).json()
        path = self.root / "first/r/reader" / NODE_FILE
        before = NodeAuthority.decode(path.read_bytes()).rules
        def tree():
            reader = next(n for n in self.library["nodes"] if n["scope"]=="first" and n["label"]=="Reader")
            return self.query("nodes", current=reader["address"], tree=True, roles=["local"], kinds=["rule"]).json()["nodes"]
        rows = tree()
        self.assertEqual([r.id for r in before], [n["aliases"][0] for n in rows])
        move = dict(observation=self.library["observation"], loaded=["first"], address=rows[1]["address"], direction="up")
        result = self.client.post("/api/v1/move-rule", headers=self.headers, json=move)
        self.assertEqual(200, result.status_code, result.text)
        self.library = result.json()
        self.assertEqual(before[::-1], NodeAuthority.decode(path.read_bytes()).rules)
        self.assertEqual(before[1].id, tree()[0]["aliases"][0])
        self.assertEqual(409, self.client.post("/api/v1/move-rule", headers=self.headers, json=move).status_code)

        rows = tree()
        move.update(observation=self.library["observation"], address=rows[0]["address"],
                    direction="after", anchor=rows[1]["address"])
        result = self.client.post("/api/v1/move-rule", headers=self.headers, json=move)
        self.assertEqual(200, result.status_code, result.text)
        self.assertEqual(before, NodeAuthority.decode(path.read_bytes()).rules)
        self.library = result.json()
        self.assertIn("match", {item["comparison"] for item in self.library["tree_metadata"].values()})
        rows = tree()
        move.update(observation=self.library["observation"], address=rows[0]["address"], anchor=rows[0]["address"])
        self.assertGreaterEqual(self.client.post("/api/v1/move-rule", headers=self.headers, json=move).status_code, 400)
        self.assertEqual(before, NodeAuthority.decode(path.read_bytes()).rules)

    def test_usage_and_clipboard(self):
        from contextcanon.typed_nodes import NODE_FILE, NodeAuthority
        node = next(n for n in self.library["nodes"] if n["scope"]=="first" and n["label"]=="Reader")
        items = self.query("nodes", loaded=["first"], kinds=["rule"], roles=["local"]).json()["nodes"]
        self.assertEqual(2, len(items))
        usage = self.query("usages", address=items[0]["object"]).json()
        self.assertGreater(len(usage["nodes"]), 1)
        path = self.root / "first/r/reader" / NODE_FILE
        before = path.read_bytes()
        spec = dict(address=node["address"], sources=[n["address"] for n in items],
                    cut=True, loaded=["first"], observation=self.library["observation"])
        def paste():
            return self.client.post("/api/v1/paste-rules", headers=self.headers, json=spec)
        self.assertEqual(422, paste().status_code)
        self.assertEqual(before, path.read_bytes())
        spec["cut"] = False
        result = paste()
        self.assertEqual(200, result.status_code, result.text)
        self.assertEqual(409, paste().status_code)
        rules = NodeAuthority.decode(path.read_bytes()).rules
        self.assertEqual(3, len({r.id for r in rules}))
        self.assertEqual({"r"}, {r.origin_node_id for r in rules})
        self.library = result.json()
        current = next(n for n in self.library["nodes"] if n["scope"]=="first" and n["label"]=="Reader")
        rows = self.query("nodes", current=current["address"], kinds=["rule"], roles=["local"]).json()["nodes"]
        spec.update(observation=self.library["observation"], cut=True, address=current["address"],
                    sources=[next(n["address"] for n in rows if n["object"]==item["object"])
                             for item in items if item["owner_occurrence"]==node["address"]])
        self.assertEqual(200, paste().status_code)
        self.assertEqual(rules[0], NodeAuthority.decode(path.read_bytes()).rules[-1])

    def test_knowledge_actions_exact_source_and_promotion_grants(self):
        from contextcanon.graph_cli import load_workspaces
        from contextcanon.snapshot_engine import ObjectRef
        from contextcanon.typed_nodes import NODE_FILE
        workspaces,_,_=load_workspaces(self.manifest)
        w=workspaces["first"]
        path="reader/source.txt"
        (w.repo/path).write_bytes("Grüezi source".encode())
        base={"scope":"first","loaded":["first","second"]}
        actor={"actor":"fixture","rationale":"Explicit knowledge"}
        def call(endpoint,**fields):
            return self.client.post("/api/v1/"+endpoint,headers=self.headers,json=fields)
        preview=call("knowledge-preview",**base,command={"op":"file","path":path})
        self.assertEqual(200,preview.status_code,preview.text)
        ref=preview.json()["revision"]
        self.assertEqual(403,call("knowledge-preview",scope="second",loaded=base["loaded"],command={"op":"file","path":path}).status_code)
        source={"op":"source-create","id":"S","owner":"reader","title":"Source","path":path,"original":ref,"representation":ref}
        response=call("knowledge-apply",**base,expected=None,command=source,**actor)
        self.assertEqual(200,response.status_code,response.text)
        value=response.json()["knowledge"]
        revision=value["sources"][0]["current"]["revision"]
        exact=call("knowledge-preview",**base,command={"op":"source","id":"S","revision":revision})
        self.assertEqual("Grüezi source",exact.json()["text"])
        quote=call("knowledge-preview",**base,command={"op":"excerpt","source":"S","revision":revision,"start":0,"end":7})
        self.assertEqual(200,quote.status_code,quote.text)
        e=quote.json()
        self.assertEqual("Grüezi",e.pop("text"))
        response=call("knowledge-apply",**base,expected=value["ledger_revision"],command={"op":"excerpt-create","id":"E","owner":"reader",**e},**actor)
        self.assertEqual(200,response.status_code,response.text)
        value=response.json()["knowledge"]
        response=call("knowledge-apply",**base,expected=value["ledger_revision"],command={"op":"interpretation-create","id":"I","owner":"reader","title":"Interpretation","text":"A reading","excerpts":["E"]},**actor)
        self.assertEqual(200,response.status_code,response.text)
        value=response.json()["knowledge"]
        lesson={"op":"lesson-create","id":"L","owner":"reader","title":"Lesson","lesson":"Learn","basis":[{"kind":"interpretation","id":"I","revision":value["interpretations"][0]["current"]["revision"]}],"proposed_rule":{"title":"Rule","statement":"Review exact source.","why":"Traceability.","group":"Learning"}}
        response=call("knowledge-apply",**base,expected=value["ledger_revision"],command=lesson,**actor)
        self.assertEqual(200,response.status_code,response.text)
        value=response.json()["knowledge"]
        before=(w.repo/"reader"/NODE_FILE).read_bytes()
        authority=call("knowledge-preview",**base,command={"op":"authority","id":"L"})
        self.assertEqual(200,authority.status_code,authority.text)
        response=call("knowledge-apply",**base,expected=value["ledger_revision"],command={"op":"prepare-promotion","id":"L","authority":authority.json()["authority"],"rule_id":"RULE-LEARNING"},**actor)
        self.assertEqual(200,response.status_code,response.text)
        self.assertEqual(before,(w.repo/"reader"/NODE_FILE).read_bytes())
        value=response.json()["knowledge"]
        response=call("knowledge-apply",**base,expected=value["ledger_revision"],command={"op":"apply-promotion","id":"L"},**actor)
        self.assertEqual(200,response.status_code,response.text)
        self.assertEqual("applied",response.json()["knowledge"]["lessons"][0]["promotion"]["state"])
        self.assertNotEqual(before,(w.repo/"reader"/NODE_FILE).read_bytes())

    def test_task_actions_use_exact_shared_authority(self):
        from contextcanon.graph_cli import load_workspaces
        workspaces,_,_=load_workspaces(self.manifest)
        w=workspaces["first"]
        path="reader/task.txt"
        (w.repo/path).write_bytes(b"before")
        def call(endpoint,**fields):
            return self.client.post("/api/v1/"+endpoint,headers=self.headers,json=fields)
        base={"scope":"first","loaded":["first","second"]}
        spec={"id":"T","owner":"reader","title":"Task","goal":"Review","criteria":["Verified"],
              "priority":1,"paths":["reader"],"prerequisites":[],"links":[]}
        actor={"actor":"fixture","rationale":"Explicit"}
        created=call("work-record-apply",**base,expected=None,command={"op":"create","spec":spec},**actor)
        self.assertEqual(200,created.status_code,created.text)
        work_rev=created.json()["records"]["ledger_revision"]
        preview=call("task-brief",**base,issue="T",inputs=[path])
        self.assertEqual(200,preview.status_code,preview.text)
        b=preview.json()["brief"]
        cmd={"op":"prepare","id":"attempt","issue":"T","inputs":[path],"brief_revision":b["revision"]}
        self.assertEqual(403,call("task-action",scope="second",loaded=base["loaded"],expected=None,command=cmd,**actor).status_code)
        self.assertEqual(409,call("task-action",**base,expected=None,command={**cmd,"brief_revision":"0"*64},**actor).status_code)
        response=call("task-action",**base,expected=None,command=cmd,**actor)
        self.assertEqual(200,response.status_code,response.text)
        t=response.json()["tasks"]
        (w.repo/path).write_bytes(b"after")
        result=call("task-result-draft",**base,identity="attempt",summary="Changed file",evidence_paths=[path],unresolved_questions=[])
        self.assertEqual(200,result.status_code,result.text)
        response=call("task-action",**base,expected=t["ledger_revision"],command={"op":"submit","id":"attempt","result":result.json()["result"]},**actor)
        self.assertEqual(200,response.status_code,response.text)
        t=response.json()["tasks"]
        response=call("task-action",**base,expected=t["ledger_revision"],command={"op":"review","id":"attempt","disposition":"accepted","criteria":["met"]},**actor)
        self.assertEqual(200,response.status_code,response.text)
        t=response.json()["tasks"]
        review=t["tasks"][0]["record"]["reviews"][-1]["id"]
        response=call("task-action",**base,expected=work_rev,command={"op":"close","id":"T","criteria":["met"],"evidence":[],"task":{"id":"attempt","review":review}},**actor)
        self.assertEqual(200,response.status_code,response.text)
        self.assertEqual("closed",response.json()["records"]["issues"][0]["status"])

    def test_shared_descriptive_guidance(self):
        from contextcanon.process_guidance import describe
        result=self.client.post('/api/v1/guidance',headers=self.headers,json={'process':'decision','state':'answered'})
        self.assertEqual(200,result.status_code,result.text)
        self.assertEqual(describe('decision','answered'),result.json())
        self.assertEqual(422,self.client.post('/api/v1/guidance',headers=self.headers,json={'process':'task','state':'executing'}).status_code)

    def test_work_index_scope_native_decision_and_brief(self):
        def call(path,**fields):
            return self.client.post("/api/v1/"+path,headers=self.headers,json=fields)
        loaded=["first","second","offline"]
        spec={"id":"T","owner":"reader","title":"Implement fixture","goal":"Review exact requirement",
              "criteria":["Evidence reviewed"],"priority":10,"paths":["reader"],"prerequisites":[],"links":[]}
        payload={"scope":"first","loaded":loaded,"expected":None,"command":{"op":"create","spec":spec},
                 "actor":"fixture","rationale":"Explicit task"}
        self.assertEqual(403,call("work-record-apply",**{**payload,"scope":"second"}).status_code)
        self.assertEqual(422,call("work-record-apply",**{**payload,"loaded":["second"]}).status_code)
        created=call("work-record-apply",**payload)
        self.assertEqual(200,created.status_code,created.text)
        state=created.json()
        self.assertTrue(state["editable"])
        self.assertEqual(409,call("work-record-apply",**payload).status_code)
        ask={"op":"ask","id":"D","owner":"reader","question":"Choose fixture approach","options":["A","B"],
             "issues":["T"],"blocking":True}
        response=call("work-record-apply",**{**payload,"expected":state["records"]["ledger_revision"],"command":ask})
        self.assertEqual(200,response.status_code,response.text)
        index=call("work-index",loaded=loaded,kind="decision",decision_state="pending").json()
        self.assertEqual(["D"],[r["id"] for r in index["rows"]])
        self.assertFalse(index["complete"])
        filtered=call("work-index",loaded=loaded,owner_scope="first",owner_node="parent").json()
        self.assertEqual([],filtered["rows"])
        self.assertEqual(422,call("work-index",loaded=["second"],owner_scope="first",owner_node="reader").status_code)
        brief=call("task-brief",scope="first",loaded=loaded,issue="T",inputs=[])
        self.assertEqual(200,brief.status_code,brief.text)
        value=brief.json()["brief"]
        self.assertFalse(value["ready_for_preparation"])
        self.assertEqual("blocked",value["issue"]["readiness"]["state"])
        self.assertIn(value["revision"],brief.json()["markdown"])
        from contextcanon import work_index
        from contextcanon.graph_cli import load_workspaces
        workspaces,unavailable,_=load_workspaces(self.manifest)
        self.assertEqual(index,work_index.index(workspaces,loaded=loaded,unavailable=unavailable,kind="decision",decision_state="pending"))

    def test_work_scope_and_shared_projection(self):
        from contextcanon.graph_cli import load_workspaces
        from contextcanon.work_status import observe,render
        from contextcanon.snapshot_engine import ObjectRef
        from contextcanon.typed_nodes import NODE_FILE,NodeAuthority
        from dataclasses import replace
        workspaces,unavailable,_=load_workspaces(self.manifest)
        w=workspaces["first"]
        raw=(w.repo/"parent"/NODE_FILE).read_bytes()
        n=NodeAuthority.decode(raw)
        changed=replace(n,metadata=replace(n.metadata,version="2"),
                        rules=(replace(n.rules[0],statement="New source requirement."),))
        w.edit("parent",expected=ObjectRef.of(raw),content=changed.encode(),
               project_owned="first" in self.library.get("durable_edit_scopes",[]))
        def call(path,**fields):
            return self.client.post("/api/v1/"+path,headers=self.headers,json=fields)
        self.assertEqual(["first","second"],self.library["processing_scopes"])
        self.assertEqual(422,call("work-status",owner="outside").status_code)
        self.assertEqual(403,call("work-record",owner="second",imports=None,artifacts=None).status_code)
        self.assertEqual(422,call("work-status",owner="first",loaded=[]).status_code)
        spec={"id":"A-GUIDE","owner":"reader","source":{"kind":"rule","origin":"p","rule":"P"},
              "dependent":"parent/guide.md","relation":"implements","title":"Guide review"}
        self.assertEqual(403,call("work-register-artifact",owner="second",artifacts=None,spec=spec).status_code)
        registered=call("work-register-artifact",owner="first",artifacts=None,spec=spec)
        self.assertEqual(200,registered.status_code,registered.text)
        response=call("work-status",owner="first")
        self.assertEqual(200,response.status_code,response.text)
        actual=response.json()
        direct=observe(workspaces,"first",unavailable=unavailable)
        self.assertEqual(direct,actual["work"])
        self.assertEqual(render(direct),actual["markdown"])
        result=call("work-record",owner="first",imports=None,artifacts=direct["artifacts"]["ledger_revision"])
        self.assertEqual(200,result.status_code,result.text)
        work=result.json()["work"]
        self.assertFalse(work["imports"]["stale"])
        self.assertTrue(work["artifacts"]["tracks"][0]["persisted"])
        self.assertEqual(409,call("work-record",owner="first",imports=None,artifacts=None).status_code)
        row=next(r for r in work["imports"]["current"] if r["finding_id"])
        payload={"owner":"first","imports":work["imports"]["ledger_revision"],"finding":row["finding_id"],
                 "observation":row["observation"],"disposition":"plan-review","actor":"fixture","rationale":"Inspect","group":"GH-157"}
        self.assertEqual(403,call("work-decide",**{**payload,"owner":"second"}).status_code)
        response=call("work-decide",**payload)
        self.assertEqual(200,response.status_code,response.text)
        work=response.json()["work"]
        self.assertEqual("GH-157",work["imports"]["findings"][0]["group"])
        self.assertEqual("not-assessed",work["artifacts"]["tracks"][0]["status"])
        self.assertEqual(409,call("work-decide",**payload).status_code)
        a=work["artifacts"]["tracks"][0]
        result=call("work-assess-artifact",owner="first",artifacts=work["artifacts"]["ledger_revision"],
                    identity=a["spec"]["id"],finding=a["finding"],disposition="compliant",
                    actor="fixture",rationale="Explicit fixture evidence",evidence_path=a["spec"]["dependent"],
                    evidence=a["current"]["dependent"]["revision"])
        self.assertEqual(200,result.status_code,result.text)
        self.assertEqual("compliant",result.json()["work"]["artifacts"]["tracks"][0]["status"])
        direct=observe(workspaces,"first",unavailable=unavailable)
        self.assertEqual(direct,result.json()["work"])
        self.assertEqual(render(direct),result.json()["markdown"])
        import contextlib,io
        from contextcanon.cli import main
        stdout=io.StringIO()
        with contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(0,main(["reconcile","--manifest",str(self.manifest),"--owner","first","--work","--format","json"]))
        self.assertEqual(direct,json.loads(stdout.getvalue()))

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

    def test_exact_reveal_page_never_broadens_scope(self):
        first=self.query("nodes",limit=250).json()["nodes"]
        target=first[-1]
        response=self.query("nodes",address=target["address"],limit=1)
        self.assertEqual(200,response.status_code,response.text)
        page=response.json()
        self.assertEqual("found",page["page"]["reveal"])
        self.assertEqual([target],page["nodes"])
        self.assertEqual(len(first)-1,page["page"]["offset"])
        other="second" if target["scope"]=="first" else "first"
        excluded=self.query("nodes",address=target["address"],loaded=[other],limit=1).json()
        self.assertEqual("not-in-view",excluded["page"]["reveal"])
        self.assertTrue(all(n["scope"]==other for n in excluded["nodes"]))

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
        policy = self.client.get("/api/v1/library", headers=self.headers).headers["Content-Security-Policy"]
        self.assertIn("frame-ancestors 'none'", policy)
        self.assertIn("script-src 'self'", [directive.strip() for directive in policy.split(";")])
        self.assertNotIn("'unsafe-eval'", policy)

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

    def test_rule_editor_revision_scope_and_accepted_consumer_isolation(self):
        from dataclasses import replace
        from contextcanon.typed_nodes import NodeAuthority, NODE_FILE
        parent = next(n for n in self.library["nodes"] if n["scope"]=="first" and n["label"]=="Parent")
        reader = next(n for n in self.library["nodes"] if n["scope"]=="first" and n["label"]=="Reader")
        other = next(n for n in self.library["nodes"] if n["scope"]=="second" and n["label"]=="Parent")
        def rules(ctx):
            return self.query("nodes",current=ctx["address"],kinds=["rule"]).json()["nodes"]
        local = next(n for n in rules(parent) if n["role"]=="local")
        inherited = next(n for n in rules(reader) if n["role"]=="inherited")
        accepted = next(n for n in rules(reader) if n["role"]=="accepted-parent")
        foreign = next(n for n in rules(other) if n["role"]=="local")
        original = self.query("detail",address=local["address"]).json()["detail"]
        fields = {k:original[k] for k in ("title","statement","why","group")}
        fields["statement"] += " Edited via GUI."
        def edit(address=local["address"], **overrides):
            return self.client.post("/api/v1/edit-rule",headers=self.headers,json={
                "observation":self.library["observation"],"loaded":["first","second"],"address":address,
                **fields,**overrides})
        def source_files():
            return {str(p.relative_to(self.root)):p.read_bytes()
                    for scope in ("first","second")
                    for p in (self.root/scope/"r").rglob("*") if p.is_file()}
        before = source_files()
        self.assertEqual(["first"],self.library["editable_scopes"])
        self.assertEqual(403,edit(foreign["address"]).status_code)
        self.assertEqual(422,edit(inherited["address"]).status_code)
        self.assertEqual(422,edit(accepted["address"]).status_code)
        self.assertEqual(422,edit(loaded=["second"]).status_code)
        self.assertEqual(422,edit(path="parent").status_code)
        self.assertEqual(422,edit(statement=" ").status_code)
        self.assertEqual(409,edit(observation="0"*64).status_code)
        self.assertEqual(before,source_files())
        old_reader = self.query("download-preview",address=reader["address"]).content
        old_package = self.query("download",address=parent["address"]).content
        # No write authority is implied by a read-only manifest.
        read_only = TestClient(create_app(self.manifest,host=self.host,token=self.token),
                               base_url="http://"+self.host)
        self.assertEqual([],read_only.get("/api/v1/library",headers=self.headers).json()["editable_scopes"])
        self.assertEqual(403,read_only.post("/api/v1/edit-rule",headers=self.headers,json={
            "observation":self.library["observation"],"loaded":["first"],"address":local["address"],**fields}).status_code)
        # A direct editor change to any field of the owner makes the old
        # authoring revision stale, even if the Rule occurrence itself is unchanged.
        source_path=self.root/"first/r/parent"/NODE_FILE
        authored=NodeAuthority.decode(source_path.read_bytes())
        external=replace(authored,overview="External editor change").encode()
        source_path.write_bytes(external)
        self.assertEqual(409,edit().status_code)
        self.assertEqual(external,source_path.read_bytes())
        # Restore exact fixture authority and explicitly refresh before saving.
        source_path.write_bytes(before[str(source_path.relative_to(self.root))])
        self.library=self.client.post("/api/v1/refresh",headers=self.headers,json={}).json()
        old_observation=self.library["observation"]
        response=edit()
        self.assertEqual(200,response.status_code,response.text)
        result=response.json()
        self.assertEqual("saved",result["status"])
        self.assertIsNone(result["warning"])
        self.assertNotEqual(old_observation,result["library"]["observation"])
        self.assertEqual(local["object"],result["saved_node"]["object"])
        self.assertNotEqual(local["address"],result["saved_node"]["address"])
        self.assertEqual(409,edit().status_code)
        self.library=result["library"]
        self.assertEqual(422,edit().status_code)
        changed=source_files()
        self.assertEqual({str(source_path.relative_to(self.root))},
                         {p for p in before if before[p]!=changed[p]})
        self.assertEqual(set(before),set(changed))
        revised=NodeAuthority.decode(source_path.read_bytes())
        self.assertEqual(replace(authored,rules=(replace(authored.rules[0],statement=fields["statement"]),)),revised)
        new_parent=next(n for n in self.library["nodes"] if n["scope"]=="first" and n["label"]=="Parent")
        new_reader=next(n for n in self.library["nodes"] if n["scope"]=="first" and n["label"]=="Reader")
        self.assertIn(b"Edited via GUI.",self.query("download-preview",address=new_parent["address"]).content)
        self.assertNotEqual(old_package,self.query("download",address=new_parent["address"]).content)
        self.assertEqual(old_reader,self.query("download-preview",address=new_reader["address"]).content)
        self.assertEqual(reader["address"],new_reader["address"])
        self.assertEqual(fields["statement"],self.query("detail",address=result["saved_node"]["address"]).json()["detail"]["statement"])
        receipt=result["receipt"]
        self.assertTrue((self.root/"first/c"/("edit-"+receipt["record"]["sha256"]+".json")).is_file())

    def test_rule_creation_exact_owner_and_accepted_consumer_isolation(self):
        from dataclasses import replace
        from contextcanon.typed_nodes import NodeAuthority, NODE_FILE
        parent = next(n for n in self.library["nodes"] if n["scope"]=="first" and n["label"]=="Parent")
        reader = next(n for n in self.library["nodes"] if n["scope"]=="first" and n["label"]=="Reader")
        other = next(n for n in self.library["nodes"] if n["scope"]=="second" and n["label"]=="Parent")
        rules = self.query("nodes",current=reader["address"],kinds=["rule"]).json()["nodes"]
        accepted = next(n for n in rules if n["role"]=="accepted-parent")
        original_observation = self.library["observation"]
        payload = {"observation":original_observation,"loaded":["first","second"],
                   "address":parent["address"],"title":"New local Rule","statement":"Create only locally.",
                   "why":"Prove isolation.","group":"Authoring"}
        def create(**overrides):
            return self.client.post("/api/v1/create-rule",headers=self.headers,json={**payload,**overrides})
        source_path = self.root/"first/r/parent"/NODE_FILE
        before = source_path.read_bytes()
        authored = NodeAuthority.decode(before)
        self.assertEqual(403,create(address=other["address"]).status_code)
        self.assertEqual(422,create(address=accepted["address"]).status_code)
        self.assertEqual(422,create(loaded=["second"]).status_code)
        self.assertEqual(422,create(rule_id="FORGED").status_code)
        self.assertEqual(422,create(statement=" ").status_code)
        self.assertEqual(409,create(observation="0"*64).status_code)
        self.assertEqual(before,source_path.read_bytes())
        external=replace(authored,overview="Outside edit").encode()
        source_path.write_bytes(external)
        self.assertEqual(409,create().status_code)
        self.assertEqual(external,source_path.read_bytes())
        source_path.write_bytes(before)
        self.library=self.client.post("/api/v1/refresh",headers=self.headers,json={}).json()
        payload["observation"]=self.library["observation"]
        old_reader=self.query("download-preview",address=reader["address"]).content
        response=create()
        self.assertEqual(200,response.status_code,response.text)
        result=response.json()
        self.assertIsNone(result["warning"])
        self.assertEqual("local",result["saved_node"]["role"])
        self.assertEqual(409,create().status_code)
        self.library=result["library"]
        revised=NodeAuthority.decode(source_path.read_bytes())
        self.assertEqual(authored.rules,revised.rules[:-1])
        rule=revised.rules[-1]
        self.assertTrue(rule.id.startswith("RULE-"))
        self.assertEqual(replace(authored,rules=(*authored.rules,rule)).numbered(),revised)
        self.assertIn("#1", result["saved_node"]["aliases"])
        self.assertEqual(rule.id, revised.short_ids[0].id)
        self.assertEqual(payload["statement"],rule.statement)
        self.assertEqual(rule.id,self.query("detail",address=result["saved_node"]["address"]).json()["detail"]["id"])
        new_parent=next(n for n in self.library["nodes"] if n["scope"]=="first" and n["label"]=="Parent")
        self.assertIn(b"Create only locally.",self.query("download-preview",address=new_parent["address"]).content)
        self.assertEqual(old_reader,self.query("download-preview",address=reader["address"]).content)

    def test_explanation_is_local_revision_bound_and_non_normative(self):
        parent = next(n for n in self.library["nodes"] if n["scope"]=="first" and n["label"]=="Parent")
        reader = next(n for n in self.library["nodes"] if n["scope"]=="first" and n["label"]=="Reader")
        def rule(ctx, role):
            return next(n for n in self.query("nodes",current=ctx["address"],kinds=["rule"]).json()["nodes"] if n["role"]==role)
        local = rule(parent, "local")
        inherited = rule(reader, "inherited")
        def explanation(n):
            response = self.query("rule-explanation",address=n["address"])
            self.assertEqual(200,response.status_code,response.text)
            return response.json()["explanation"]
        def post(operation, address, **fields):
            return self.client.post("/api/v1/"+operation,headers=self.headers,json={
                "observation":self.library["observation"],"loaded":["first"],"address":address,**fields})
        old_package = self.query("download",address=parent["address"]).content
        old_preview = self.query("download-preview",address=parent["address"]).content
        old_reader = self.query("download-preview",address=reader["address"]).content
        self.assertEqual("not-authored",explanation(local)["status"])
        self.assertEqual("unavailable",explanation(inherited)["status"])
        self.assertEqual(422,post("edit-explanation",inherited["address"],text="Not local").status_code)
        self.assertEqual(422,post("edit-explanation",local["address"],text=" ").status_code)
        response = post("edit-explanation",local["address"],text="Optional example only.")
        self.assertEqual(200,response.status_code,response.text)
        result = response.json()
        self.assertIsNone(result["warning"])
        self.library = result["library"]
        local = result["saved_node"]
        current = explanation(local)
        self.assertEqual("current",current["status"])
        self.assertEqual(local["revision"],current["detail"]["rule_revision"])
        parent = next(n for n in self.library["nodes"] if n["scope"]=="first" and n["label"]=="Parent")
        self.assertEqual(old_package,self.query("download",address=parent["address"]).content)
        preview = self.query("download-preview",address=parent["address"]).content
        def content_only(b):
            return b"\n".join(line for line in b.splitlines() if not line.startswith(b"Observed Context revision:"))
        self.assertEqual(content_only(old_preview),content_only(preview))
        self.assertNotIn(b"Optional example only.",preview)
        self.assertEqual(old_reader,self.query("download-preview",address=reader["address"]).content)
        import contextlib, io
        from contextcanon.cli import main
        out=io.StringIO()
        with contextlib.redirect_stdout(out),contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(0,main(["context","--manifest",str(self.manifest),"--scope","first","--node","parent",
                                    "--explanation",local["address"],"--format","json"]))
        self.assertEqual(current,json.loads(out.getvalue())["explanation"])
        original=self.query("detail",address=local["address"]).json()["detail"]
        fields={k:original[k] for k in ("title","statement","why","group")}
        fields["statement"] += " Changed."
        response=post("edit-rule",local["address"],**fields)
        self.assertEqual(200,response.status_code,response.text)
        result=response.json()
        self.library=result["library"]
        local=result["saved_node"]
        self.assertEqual("stale",explanation(local)["status"])
        self.assertEqual(current["detail"]["rule_revision"],explanation(local)["detail"]["rule_revision"])
        response=post("edit-explanation",local["address"],text="Optional example only.")
        self.assertEqual(200,response.status_code,response.text)
        result=response.json()
        self.library=result["library"]
        self.assertEqual("current",explanation(result["saved_node"])["status"])
        response=post("edit-explanation",result["saved_node"]["address"],text=None)
        self.assertEqual(200,response.status_code,response.text)
        result=response.json()
        self.library=result["library"]
        self.assertEqual("not-authored",explanation(result["saved_node"])["status"])

    def test_topic_authoring_original_locators_order_and_resource_identities(self):
        from contextcanon.typed_nodes import NodeAuthority, NODE_FILE
        parent = next(n for n in self.library["nodes"] if n["scope"]=="first" and n["label"]=="Parent")
        reader = next(n for n in self.library["nodes"] if n["scope"]=="first" and n["label"]=="Reader")
        other = next(n for n in self.library["nodes"] if n["scope"]=="second" and n["label"]=="Parent")
        local=next(n for n in self.query("nodes",current=parent["address"],kinds=["topic"]).json()["nodes"] if n["role"]=="local")
        inherited=next(n for n in self.query("nodes",current=reader["address"],kinds=["topic"]).json()["nodes"] if n["role"]=="inherited")
        def post(operation,address,**fields):
            return self.client.post("/api/v1/"+operation,headers=self.headers,json={
                "observation":self.library["observation"],"loaded":["first","second"],"address":address,**fields})
        old_draft=post("topic-draft",local["address"]).json()
        self.assertEqual("guide.md",old_draft["targets"][0]["locator"])
        self.assertEqual(422,post("topic-draft",inherited["address"]).status_code)
        source_path=self.root/"first/r/parent"/NODE_FILE
        before=source_path.read_bytes()
        original=NodeAuthority.decode(before)
        old_reader=self.query("download-preview",address=reader["address"]).content
        listing=post("reference-choices",parent["address"],contexts=False)
        self.assertIn("guide.md", listing.json()["items"])
        fields={"group":"Examples","title":"Additional reading","condition":"When adding a Topic.",
                "targets":[{"kind":"resource","intent":"required","locator":"guide.md","why":"Read first."},
                           {"kind":"resource","intent":"optional","locator":"details file.md","why":None}]}
        self.assertEqual(403,post("create-topic",other["address"],**fields).status_code)
        self.assertEqual(422,post("edit-topic",inherited["address"],**fields).status_code)
        self.assertEqual(422,post("create-topic",parent["address"],**{**fields,"targets":[{**fields["targets"][0],"resource_id":"FORGED"}]}).status_code)
        self.assertEqual(422,post("create-topic",parent["address"],**{**fields,"targets":[{**fields["targets"][0],"locator":"missing.md"}]}).status_code)
        self.assertEqual(422,post("create-topic",parent["address"],**{**fields,"targets":[{**fields["targets"][0],"locator":"C:/outside.md"}]}).status_code)
        self.assertEqual(before,source_path.read_bytes())
        response=post("create-topic",parent["address"],**fields)
        self.assertEqual(200,response.status_code,response.text)
        result=response.json()
        self.assertIsNone(result["warning"])
        self.library=result["library"]
        created=result["saved_node"]
        authored=NodeAuthority.decode(source_path.read_bytes())
        self.assertEqual(original.topics,authored.topics[:-1])
        topic=authored.topics[-1]
        self.assertTrue(topic.id.startswith("TOPIC-"))
        self.assertIn("#1", created["aliases"])
        self.assertEqual("GUIDE",topic.targets[0].resource_id)
        self.assertTrue(topic.targets[1].resource_id.startswith("RESOURCE-"))
        self.assertEqual(fields,post("topic-draft",created["address"]).json())
        reordered={**fields,"condition":"Revised condition.","targets":list(reversed(fields["targets"]))}
        response=post("edit-topic",created["address"],**reordered)
        self.assertEqual(200,response.status_code,response.text)
        result=response.json()
        self.assertIsNone(result["warning"])
        self.assertEqual(created["object"],result["saved_node"]["object"])
        self.library=result["library"]
        updated=NodeAuthority.decode(source_path.read_bytes())
        self.assertEqual(tuple(reversed(topic.targets)),updated.topics[-1].targets)
        self.assertEqual(reordered,post("topic-draft",result["saved_node"]["address"]).json())
        self.assertEqual(old_reader,self.query("download-preview",address=reader["address"]).content)
        new_parent=next(n for n in self.library["nodes"] if n["scope"]=="first" and n["label"]=="Parent")
        self.assertIn(b"### Examples",self.query("download-preview",address=new_parent["address"]).content)
        self.assertIn(b"Revised condition.",self.query("download-preview",address=new_parent["address"]).content)

    def test_refresh_never_silently_drops_failed_scope(self):
        first = self.root / "first/r/reader/CONTEXT.node.yaml"
        first.write_bytes(b"schema: invalid")
        refreshed = self.client.post("/api/v1/refresh",headers=self.headers,json={}).json()
        self.assertNotEqual(self.library["observation"],refreshed["observation"])
        self.assertEqual({"second"}, {n["scope"] for n in refreshed["nodes"]})
        self.assertEqual("unavailable",next(c for c in refreshed["coverage"] if c["scope"]=="first")["availability"])
        self.assertEqual(409,self.query("nodes").status_code)


    def _enable_durable_gui(self):
        from contextcanon.graph_cli import load_workspaces
        from contextcanon.durable_workspace import checkpoint
        from contextcanon.dependency_core import GraphError
        workspaces,_,_=load_workspaces(self.manifest)
        w=workspaces["first"]
        checkpoint(w)
        with self.assertRaisesRegex(GraphError,"separate existing edit scope"):
            create_app(self.manifest,host=self.host,token=self.token,durable_edit_scopes=("first",))
        with self.assertRaisesRegex(GraphError,"separate existing edit scope"):
            create_app(self.manifest,host=self.host,token=self.token,durable_work_scopes=("first",))
        self.client=TestClient(create_app(self.manifest,host=self.host,token=self.token,edit_scopes=("first",),
            processing_manifest=self.manifest,work_edit_scopes=("first",),
            durable_edit_scopes=("first",),durable_work_scopes=("first",)),base_url="http://"+self.host)
        self.library=self.client.get("/api/v1/library",headers=self.headers).json()
        self.assertEqual(["first"],self.library["durable_edit_scopes"])
        self.assertEqual(["first"],self.library["durable_work_scopes"])
        return w

    def test_durable_gui_rule_and_task_lifecycle_restore(self):
        from contextcanon.durable_workspace import restore_checkpoint, DIRECTORY
        from contextcanon import work_records,task_records
        w=self._enable_durable_gui()
        self._exercise_durable_rule_edit(w)
        self.test_task_actions_use_exact_shared_authority()
        runtime=restore_checkpoint(w.repo,self.root/"restored")
        restored=TypedWorkspace(w.repo,Path(runtime["control"]),LocalObjectStore(Path(runtime["store"])),node_paths=w.paths)
        self.assertEqual(work_records.observe(w),work_records.observe(restored))
        self.assertEqual(task_records.observe(w),task_records.observe(restored))
        self.assertEqual("closed",work_records.observe(restored)["issues"][0]["status"])
        self.assertFalse((self.root/"second"/"r"/DIRECTORY).exists())

    def _exercise_durable_rule_edit(self,w):
        from contextcanon.durable_workspace import restore_checkpoint, DIRECTORY
        parent=next(n for n in self.library["nodes"] if n["scope"]=="first" and n["label"]=="Parent")
        local=next(n for n in self.query("nodes",current=parent["address"],kinds=["rule"]).json()["nodes"] if n["role"]=="local")
        detail=self.query("detail",address=local["address"]).json()["detail"]
        fields={k:detail[k] for k in ("title","statement","why","group")}
        fields["statement"]+=" Durable edit."
        payload={"observation":self.library["observation"],"loaded":["first","second"],"address":local["address"],**fields}
        response=self.client.post("/api/v1/edit-rule",headers=self.headers,json=payload)
        self.assertEqual(200,response.status_code,response.text)
        self.library=response.json()["library"]
        result=restore_checkpoint(w.repo,self.root/"rule-restored")
        restored=TypedWorkspace(w.repo,Path(result["control"]),LocalObjectStore(Path(result["store"])),node_paths=w.paths)
        from contextcanon.package import artifact_files
        self.assertEqual({p:artifact_files(c) for p,c in w.build().items()},
                         {p:artifact_files(c) for p,c in restored.build().items()})
        self.assertFalse((self.root/"second"/"r"/DIRECTORY).exists())


    def test_durable_gui_reconciliation_and_knowledge_restore(self):
        from contextcanon.durable_workspace import restore_checkpoint, DIRECTORY
        from contextcanon import import_findings, artifact_tracker, knowledge_records
        w=self._enable_durable_gui()
        self.test_work_scope_and_shared_projection()
        self.test_knowledge_actions_exact_source_and_promotion_grants()
        runtime=restore_checkpoint(w.repo,self.root/"restored-ledgers")
        restored=TypedWorkspace(w.repo,Path(runtime["control"]),LocalObjectStore(Path(runtime["store"])),node_paths=w.paths)
        self.assertEqual(artifact_tracker.observe(w),artifact_tracker.observe(restored))
        self.assertEqual(knowledge_records.observe(w),knowledge_records.observe(restored))
        self.assertEqual("applied",knowledge_records.observe(restored)["lessons"][0]["promotion"]["state"])
        with w._locked(),restored._locked():
            self.assertEqual(import_findings._load(w,w._receipt()),import_findings._load(restored,restored._receipt()))
        self.assertFalse((self.root/"second"/"r"/DIRECTORY).exists())



if __name__ == "__main__":
    unittest.main()


@unittest.skipIf(TestClient is None, "optional GUI test dependencies")
class PersonalTests(unittest.TestCase):
    def test_existing_folder_upgrade_and_recovery(self):
        from unittest.mock import patch
        import subprocess
        from contextcanon import project_upgrade as update
        from contextcanon.personal import Profile, prepare_project
        from contextcanon.dependency_core import GraphError
        from contextcanon.domain_commands import DomainCommands
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            root = base / "Company"
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            code = root / "main.py"
            code.write_bytes(b"print(1)\n")
            subprocess.run(["git", "-C", str(root), "add", "main.py"], check=True)
            for key in (".", "A", "B"):
                folder = root / key
                folder.mkdir(exist_ok=True)
                (folder / LEGACY).write_bytes(source("node"+key.replace(".", "Main"), "Company", "R1"))
            profile = Profile(base / "private")
            profile.add(str(root), "")
            scope = next(iter(profile.sources))

            def snapshot():
                return {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}

            def preview():
                result = prepare_project(profile, scope)
                changes = update.review_files(result)
                self.assertEqual(3, sum(c["action"] == "Update" for c in changes))
                return result

            original = snapshot()
            review = preview()
            self.assertEqual(original, snapshot())
            code.write_bytes(b"print(2)")
            with self.assertRaisesRegex(GraphError, "changed"):
                update.apply(profile, review)
            code.write_bytes(original[code])
            with patch.object(update, "restore_checkpoint", side_effect=OSError("interrupted")):
                with self.assertRaisesRegex(OSError, "interrupted"):
                    update.apply(profile, preview())
            self.assertEqual(original, snapshot())
            self.assertFalse(update.backup(profile.home, root).exists())
            review = preview()
            with patch.object(update, "restore_checkpoint", side_effect=SystemExit):
                with self.assertRaises(SystemExit):
                    update.apply(profile, review)
            profile.runtime.cleanup()
            profile = Profile(base / "private")
            profile.load()
            self.assertEqual(profile.info[scope]["mode"], "Update interrupted")
            update.recover(profile.home, root, update.recovery_review(profile.home, root)["revision"])
            self.assertEqual(original, snapshot())
            update.apply(profile, preview())
            for path, data in original.items():
                if path.name != LEGACY:
                    self.assertEqual(data, path.read_bytes())
            undo = update.recovery_review(profile.home, root)
            update.recover(profile.home, root, undo["revision"])
            self.assertEqual(original, snapshot())
            update.apply(profile, preview())
            workspace = profile.edit_runtime(scope, profile.load()[0][scope])
            _, revisions = workspace.read_authorities()
            DomainCommands(workspace, project_owned=True).create_rule(
                "A", expected=revisions[root / "A"], title="New Rule", statement="Keep",
                why="Retain new work", group="General")
            from contextcanon.generated_files import maintain
            from contextcanon.typed_nodes import TypedNodeError
            output = root / "A/CONTEXT.md"
            output.write_bytes(b"unknown")
            self.assertIn("A/CONTEXT.md", maintain(workspace, profile.home, publish=True)["unknown"])
            self.assertEqual(output.read_bytes(), b"unknown")
            first = maintain(workspace, profile.home)
            self.assertTrue(first["first"])
            self.assertFalse(first["drift"])
            maintain(workspace, profile.home, publish=True, reviewed=first["revision"])
            self.assertEqual(output.read_bytes(), b"unknown")
            adopted = maintain(workspace, profile.home, publish=True, reviewed=first["revision"], adopt=True)
            self.assertEqual((Path(adopted["backup"]) / "A/CONTEXT.md").read_bytes(), b"unknown")
            self.assertFalse(adopted["unknown"])
            expected = output.read_bytes()
            self.assertIn(b"New Rule", expected)
            output.chmod(0o600)
            output.write_bytes(b"outside")
            report = maintain(workspace, profile.home, publish=True)
            self.assertEqual(report["drift"], ["A/CONTEXT.md"])
            output.write_bytes(b"later")
            with self.assertRaisesRegex(TypedNodeError, "changed again"):
                maintain(workspace, profile.home, publish=True, reviewed=report["revision"])
            review = maintain(workspace, profile.home)
            fixed = maintain(workspace, profile.home, publish=True, reviewed=review["revision"])
            self.assertEqual((Path(fixed["backup"]) / "A/CONTEXT.md").read_bytes(), b"later")
            self.assertEqual(output.read_bytes(), expected)
            edited = snapshot()
            with self.assertRaisesRegex(GraphError, "changed"):
                update.recovery_review(profile.home, root)
            self.assertEqual(edited, snapshot())
            self.assertEqual(profile.sources[scope]["root"], str(root))
            self.assertIn(b"New Rule", (root / "A/CONTEXT.node.yaml").read_bytes())
            profile.runtime.cleanup()

    def test_offline_start_selection_restart_and_isolation(self):
        from unittest.mock import patch
        import socket
        connect = socket.socket.connect

        def offline(sock, address):
            # Windows asyncio builds its socket pair over IPv4 loopback.
            if not isinstance(address, tuple) or address[0] not in ("127.0.0.1", "::1"):
                raise AssertionError("outbound connection")
            return connect(sock, address)

        with tempfile.TemporaryDirectory() as tmp, patch.dict(
                "os.environ", CONTEXTCANON_PROFILE=str(Path(tmp) / "personal")), patch(
                "socket.socket.connect", offline):
            root = Path(tmp).resolve() / "Company"
            root.mkdir()
            for key in ("A", "B"):
                (root / key).mkdir()
                (root / key / LEGACY).write_bytes(source(key, key, key))

            def snapshot():
                return {p: p.read_bytes() if p.is_file() else None for p in root.rglob("*")}

            def client():
                host = "127.0.0.1:8765"
                token = "a" * 40
                return TestClient(create_app(None, host=host, token=token), base_url="http://" + host,
                                  headers={"Authorization": "Bearer " + token})

            before = snapshot()
            with client() as c:
                for path in ("", str(root)):
                    with patch("contextcanon.folder_dialog.choose_folder", return_value=path):
                        self.assertEqual({"path": path}, c.post("/api/v1/choose-folder", json={}).json())
                    self.assertEqual({}, c.get("/api/v1/library").json()["sources"])
                self.assertEqual([], c.get("/api/v1/library").json()["nodes"])
                result = c.post("/api/v1/sources", json={"location": str(root)}).json()
                self.assertEqual(2, len(result["nodes"]), result)
                self.assertEqual([], result["editable_scopes"])
            with client() as c:
                data = c.get("/api/v1/library").json()
                self.assertEqual(data["nodes"], result["nodes"])
                spec = dict(observation=data["observation"], loaded=list(data["sources"]),
                            selected=[data["nodes"][0]["address"]], operation="contexts")
                self.assertEqual(data["nodes"][:1], c.post("/api/v1/query", json=spec).json()["nodes"])
                bad = root.parent / "bad"
                bad.mkdir()
                (bad / "CONTEXT.node.yaml").write_text("schema: contextcanon/node/v2")
                result = c.post("/api/v1/sources", json={"location": str(bad)}).json()
                self.assertEqual(data["nodes"], result["nodes"])
                self.assertIn("Please update ContextCanon", str(result["coverage"]))
                self.assertIn("contextcanon/node/v2", str(result["coverage"]))
                self.assertIn("contextcanon/node/v1", str(result["coverage"]))
                for raw, expected in ((b"schema: [", "Invalid Node YAML"),
                                      (b"name: missing", "Missing schema"),
                                      (b"schema: contextcanon/unknown/v8", "Unknown"),
                                      (b"schema: contextcanon/node/v1", "node: missing")):
                    target = bad / "CONTEXT.node.yaml"
                    target.write_bytes(raw)
                    result = c.post("/api/v1/refresh", json={}).json()
                    self.assertEqual(data["nodes"], result["nodes"])
                    self.assertIn(expected, str(result["coverage"]))
                    self.assertNotIn("Please update", str(result["coverage"]))
                    self.assertEqual(raw, target.read_bytes())
            self.assertEqual(before, snapshot())

    def test_review_creation_upgrade_and_restore(self):
        from contextcanon.personal import Profile, prepare_project, publish_project
        from contextcanon.typed_layout import projection_layout
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            folder = base / "empty"
            folder.mkdir()
            profile = Profile(base / "profile")
            self.addCleanup(profile.runtime.cleanup)
            profile.add(str(folder), "")
            scope = next(iter(profile.sources))
            review = prepare_project(profile, scope, "New Context")
            self.assertEqual([], list(folder.iterdir()))
            (folder / "unexpected").write_bytes(b"keep")
            with self.assertRaisesRegex(ValueError, "no longer empty"):
                publish_project(profile, review, "")
            self.assertEqual(b"keep", (folder / "unexpected").read_bytes())
            (folder / "unexpected").unlink()
            publish_project(profile, review, "")
            legacy = base / "legacy"
            legacy.mkdir()
            original = source("alpha", "Alpha", "RULE")
            (legacy / LEGACY).write_bytes(original)
            profile.add(str(legacy), "")
            review = prepare_project(profile, list(profile.sources)[-1])
            dest = base / "upgraded"
            publish_project(profile, review, str(dest))
            self.assertEqual(original, (legacy / LEGACY).read_bytes())
            workspaces, unavailable, _ = profile.load()
            self.assertFalse(unavailable)
            self.assertEqual(2, len(workspaces))
            self.assertNotIn(review["scope"], registered := json.loads(profile.file.read_text()))
            self.assertEqual(str(dest), list(registered.values())[-1]["root"])
            workspace = workspaces[list(profile.sources)[-1]]
            for mode in ("on-demand", "compatibility"):
                preview = projection_layout(workspace, mode)
                self.assertTrue(projection_layout(workspace, mode, expected=preview["revision"])["applied"])
            self.assertTrue((dest / LEGACY).is_file())

    def test_private_edit_recovery_after_restart(self):
        from unittest.mock import patch
        from contextcanon.domain_commands import DomainCommands
        from contextcanon.personal import Profile, prepare_project, publish_project
        from contextcanon.typed_nodes import TypedNodeError
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            root = base / "company"
            root.mkdir()
            home = base / "profile"
            p = Profile(home)
            p.add(str(root), "")
            scope = next(iter(p.sources))
            publish_project(p, prepare_project(p, scope, "Local"), "")
            w = p.edit_runtime(scope, p.load()[0][scope])
            _, revisions = w.read_authorities()
            with patch("contextcanon.durable_workspace._checkpoint_locked", side_effect=OSError("disk")):
                with self.assertRaisesRegex(TypedNodeError, "interrupted"):
                    DomainCommands(w, project_owned=True).create_rule(
                        ".", expected=revisions[root], title="Title", statement="Preserve",
                        why="Local safety", group="General")
            p.runtime.cleanup()
            p = Profile(home)
            p.load()
            self.assertEqual("Recovery required", p.info[scope]["mode"])
            p.recover(scope)
            self.assertEqual("Preserve", p.load()[0][scope].read_authorities()[0][root].rules[0].statement)
            p.runtime.cleanup()
