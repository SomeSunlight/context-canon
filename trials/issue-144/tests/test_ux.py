"""Smoke-test the standard component UX sketch; not a production domain test."""
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright, expect

from trial import init

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(os.getenv("TRIAL_BROWSER") != "1", reason="set TRIAL_BROWSER=1 after building GUI")
def test_ux_standard_tree_document_and_rule_form(tmp_path):
    root = tmp_path / "workspace"
    init(root)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    process = subprocess.Popen([sys.executable, str(ROOT/"trial.py"), "--workspace",
                                str(root), "serve", "--port", str(port)],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        assert process.stdout.readline().startswith("Open http")
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width":1440,"height":900}, color_scheme="dark")
            for attempt in range(30):
                try:
                    page.goto(f"http://127.0.0.1:{port}/ux.html", timeout=2000)
                    break
                except Exception:
                    if attempt == 29:
                        raise
                    time.sleep(.2)
            expect(page.get_by_role("heading", name="Llama Dispatcher LD")).to_be_visible()
            expect(page.get_by_role("heading", name="#1 Keep configuration in its owning layer")).to_be_visible()
            # Standard tree selection, independent of the visible Workspace.
            tree = page.get_by_role("tree")
            tree.get_by_text("Dispatcher Code", exact=False).first.click()
            expect(page.get_by_role("heading", name="Dispatcher Code DC")).to_be_visible()
            expect(page.get_by_text("Needs attention", exact=True)).to_be_visible()
            # A document can contain multiple Context sections. Target the selected owner.
            page.get_by_role("heading", name="Dispatcher Code DC", exact=True).locator("..").get_by_role("button", name="Add rule", exact=True).click()
            dialog = page.get_by_role("dialog")
            expect(dialog).to_be_visible()
            dialog.get_by_label("Title").fill("A new UX rule")
            dialog.get_by_label("Rule", exact=True).fill("Example text, no Markdown grammar.")
            dialog.get_by_text("Binding requirement", exact=True).click()
            # Ant Design virtualizes an invisible ARIA option proxy; click the actual visible option.
            option = page.locator(".ant-select-dropdown:visible .ant-select-item-option").filter(has_text="Recommendation")
            expect(option).to_be_visible()
            option.click()
            dialog.get_by_role("button", name="Apply to sketch").click()
            expect(page.get_by_role("heading", name="A new UX rule", exact=False)).to_be_visible()
            # Standard relationship dialog; inspect only, do not edit existing binding.
            tree.get_by_text("Dispatcher Code", exact=False).first.dblclick()
            expect(page.get_by_role("dialog")).to_be_visible()
            expect(page.get_by_role("dialog").get_by_text("Llama Dispatcher → Dispatcher Code")).to_be_visible()
            page.get_by_role("button", name="Cancel").click()
            page.get_by_text("Dependencies", exact=True).click()
            expect(page.get_by_role("tree").get_by_text("README.md", exact=True).first).to_be_visible()
            page.get_by_text("Changes", exact=True).click()
            expect(page.get_by_role("tree").get_by_text("Planned changes", exact=True)).to_be_visible()
            expect(page.get_by_role("tree").get_by_text("Grouped work", exact=True)).to_be_visible()
            page.get_by_text("Parents", exact=True).click()
            if os.getenv("TRIAL_UX_SCREENSHOT"):
                page.screenshot(path=os.environ["TRIAL_UX_SCREENSHOT"], full_page=True)
            browser.close()
    finally:
        process.terminate()
        process.wait(timeout=10)
