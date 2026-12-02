import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from trial import Command, Edge, Failure, Workspace, init, make_app

SCRIPT = Path(__file__).resolve().parents[1] / "trial.py"
KEY = "dispatcher--draft"


@pytest.fixture
def ws(tmp_path):
    root = tmp_path / "workspace"
    init(root)
    return Workspace(root)


def cmd(ws, **kwargs):
    return Command(key=KEY, expected=ws.show(KEY)["expected"], action="add",
                   title="New rule", text="New text", **kwargs)


def cli(ws, *args):
    return subprocess.run([sys.executable, str(SCRIPT), "--workspace", str(ws.root),
                           *args], capture_output=True, text=True, check=True)


def test_graph_resolution_and_readonly(ws):
    assert len(ws.project()) == 6
    assert ws.project("workflow")[0]["key"] == "github--draft"
    assert [x["key"] for x in ws.neighbors(KEY)] == [
        "defaults--draft", "foundation--r1", "github--draft"]
    assert ws.neighbors("workflow--r1", "consumers")[0]["key"] == "github--draft"
    result = ws.resolve(KEY, "DW#17")
    assert result["status"] == "ambiguous"
    assert [m["revision"] for m in result["matches"]] == ["r1", "r2"]
    assert len({m["element_id"] for m in result["matches"]}) == 1
    assert ws.resolve(KEY, "#2")["matches"][0]["kind"] == "Question"
    assert ws.resolve(KEY, "F#3")["status"] == "resolved"
    assert ws.resolve(KEY, "DW#", True)["total"] == 3
    with pytest.raises(Failure, match="read-only"):
        ws.command(Command(key="workflow--r1", expected=ws.show("workflow--r1")["expected"],
                           action="add", title="No", text="No"), True)


def test_preview_apply_cli_and_external_edit(ws, tmp_path):
    c = cmd(ws)
    path = ws.path(KEY)
    original = path.read_bytes()
    before = ws.command(c)
    assert path.read_bytes() == original
    after = ws.command(c, True)
    assert before["after"] == after["after"]
    assert ws.resolve(KEY, "#4")["matches"][0]["title"] == "New rule"
    shown = json.loads(cli(ws, "show", KEY).stdout)
    assert shown["expected"] == after["expected"]
    element = shown["node"]["elements"][-1]
    proposal = Command(key=KEY, expected=shown["expected"], action="edit",
                       element_id=element["id"], title="CLI update", text="From CLI")
    file = tmp_path / "command.json"
    file.write_text(proposal.model_dump_json(), encoding="utf-8")
    cli(ws, "apply", str(file))
    assert ws.show(KEY)["node"]["elements"][-1]["title"] == "CLI update"
    assert ws.resolve(KEY, "#4")["matches"][0]["element_id"] == element["id"]
    external = path.read_text(encoding="utf-8").replace("CLI update", "External edit")
    path.write_text(external, encoding="utf-8")
    assert ws.show(KEY)["node"]["elements"][-1]["title"] == "External edit"
    with pytest.raises(Failure, match="Stale"):
        ws.command(proposal, True)


def test_concurrent_numbering_and_removal(ws):
    c = cmd(ws)
    def write():
        try:
            return ws.command(c, True)["applied"]
        except Failure as e:
            assert e.status == 409
            return False
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(lambda _: write(), range(2))) == [False, True]
    s = ws.show(KEY)
    e = s["node"]["elements"][-1]
    ws.command(Command(key=KEY, expected=s["expected"], action="remove",
                       element_id=e["id"]), True)
    ws.command(cmd(ws), True)
    assert ws.resolve(KEY, "#4")["status"] == "not-found"
    assert ws.resolve(KEY, "#5")["status"] == "resolved"


def test_missing_malformed_unsafe_and_cycle(ws):
    with pytest.raises(Failure):
        ws.show("../outside")
    p = ws.path("workflow--r1")
    raw = p.read_bytes()
    p.unlink()
    assert not ws.neighbors("github--draft")[0]["available"]
    assert ws.resolve(KEY, "DW#17")["status"] == "incomplete"
    assert ws.resolve(KEY, "#1")["status"] == "resolved"
    p.write_bytes(raw + b"\nid: duplicate\n")
    with pytest.raises(Failure, match="duplicate YAML key"):
        ws.show("workflow--r1")
    p.write_bytes(raw)
    with pytest.raises(Failure, match="cycle"):
        ws.command(Command(key="github--draft", expected=ws.show("github--draft")["expected"],
                           action="link", edge=Edge(kind="Parent", target=KEY)))
    with pytest.raises(Failure):
        init(ws.root)


def test_same_origin_diamond_and_duplicate_alias(ws):
    # Add a second path to r1: dedup the exact same identity/revision.
    ws.command(Command(key="defaults--draft", expected=ws.show("defaults--draft")["expected"],
                       action="link", edge=Edge(kind="Reference", target="workflow--r1")), True)
    assert ws.resolve(KEY, "DW#17")["total"] == 2
    # An unrelated origin with duplicate alias must not be picked arbitrarily.
    p = ws.path("foundation--r1")
    p.write_text(p.read_text(encoding="utf-8").replace("alias: F", "alias: DW")
                 .replace("number: 3", "number: 17").replace("next_number: 4", "next_number: 18"),
                 encoding="utf-8")
    assert ws.resolve(KEY, "DW#17")["total"] == 3


def test_http_security_shared_store_and_conflict(ws):
    app = make_app(ws, "test-secret", 8765, static=False)
    c = TestClient(app, base_url="http://127.0.0.1:8765")
    h = {"x-trial-token": "test-secret"}
    assert c.get("/api/project").status_code == 401
    assert c.get("/api/project", headers={**h, "origin": "https://evil.example"}).status_code == 403
    assert c.get("/api/project", headers={**h, "host": "evil.example"}).status_code == 403
    assert c.get("/api/openapi.json", headers=h).status_code == 200
    command = cmd(ws).model_dump(mode="json")
    assert c.post("/api/preview", headers=h, json=command).status_code == 200
    assert c.post("/api/apply", headers=h, json=command).status_code == 200
    assert json.loads(cli(ws, "resolve", KEY, "#4").stdout)["status"] == "resolved"
    assert c.post("/api/apply", headers=h, json=command).status_code == 409


def test_query_timing(ws):
    start = time.perf_counter()
    for _ in range(20):
        assert ws.resolve(KEY, "DW#", True)["total"] == 3
    print(f"\n20 fixture completion queries: {(time.perf_counter()-start)*1000:.1f} ms total; six nodes, not a scale benchmark.")
