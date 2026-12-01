"""Real browser integration; requires npm build and playwright install chromium."""
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright, expect

from trial import Workspace, init

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(os.getenv("TRIAL_BROWSER") != "1", reason="set TRIAL_BROWSER=1 after building GUI")
def test_browser_cli_file_roundtrip(tmp_path):
    root = tmp_path / "workspace"
    init(root)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    process = subprocess.Popen([sys.executable, str(ROOT / "trial.py"), "--workspace",
                                str(root), "serve", "--port", str(port)],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        url = process.stdout.readline().strip().removeprefix("Open ")
        assert url.startswith("http://127.0.0.1:")
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            for attempt in range(30):
                try:
                    page.goto(url, timeout=2000)
                    break
                except Exception:
                    if attempt == 29:
                        raise
                    time.sleep(.2)
            expect(page.get_by_role("heading", name="Llama Dispatcher")).to_be_visible()
            page.get_by_role("button", name="Expand github--draft").click()
            page.get_by_role("button", name="Expand defaults--draft").click()
            expect(page.get_by_role("button", name="Development Workflow").first).to_be_visible()
            page.get_by_label("Element address").fill("DW#17")
            page.get_by_role("button", name="Resolve", exact=True).click()
            expect(page.get_by_text("ambiguous", exact=True)).to_be_visible()
            page.get_by_role("button", name="+ Rule / element").click()
            page.get_by_label("Title", exact=True).fill("Browser rule")
            page.get_by_label("Markdown text").fill("Written through the API")
            page.get_by_role("button", name="Preview element").click()
            expect(page.get_by_text("No file has been changed yet.")).to_be_visible()
            page.get_by_role("button", name="Apply to YAML").click()
            expect(page.get_by_role("status")).to_contain_text("Applied to YAML")
            ws = Workspace(root)
            def cli(*args):
                return subprocess.run([sys.executable, str(ROOT/"trial.py"), "--workspace", str(root), *args],
                                      check=True, capture_output=True, text=True)
            s = json.loads(cli("show", "dispatcher--draft").stdout)
            e = s["node"]["elements"][-1]
            assert e["title"] == "Browser rule"
            page.get_by_label("Title", exact=True).fill("Browser unsaved")
            page.get_by_role("button", name="Preview element").click()
            expect(page.get_by_text("No file has been changed yet.")).to_be_visible()
            command = {"key": s["key"], "expected": s["expected"], "action": "edit",
                       "element_id": e["id"], "title": "CLI wins", "text": "Concurrent writer"}
            file = tmp_path / "command.json"
            file.write_text(json.dumps(command), encoding="utf-8")
            cli("apply", str(file))
            page.get_by_role("button", name="Apply to YAML").click()
            expect(page.get_by_role("alert")).to_contain_text("409")
            expect(page.get_by_label("Title", exact=True)).to_have_value("Browser unsaved")
            page.on("dialog", lambda d: d.accept())
            page.get_by_role("button", name="Reload YAML").click()
            expect(page.get_by_role("button", name="CLI wins")).to_be_visible()
            path = ws.path(s["key"])
            path.write_text(path.read_text(encoding="utf-8").replace("CLI wins", "Direct YAML edit"), encoding="utf-8")
            page.get_by_role("button", name="Reload YAML").click()
            expect(page.get_by_role("button", name="Direct YAML edit")).to_be_visible()
            if os.getenv("TRIAL_SCREENSHOT"):
                page.screenshot(path=os.environ["TRIAL_SCREENSHOT"], full_page=True)
            browser.close()
    finally:
        process.terminate()
        process.wait(timeout=10)
