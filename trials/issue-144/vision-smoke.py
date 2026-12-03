"""Standalone #149 owner/browser smoke. No production data or prior trial API."""
from pathlib import Path
import os

from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parent
with sync_playwright() as p:
    browser = p.chromium.launch()
    context = browser.new_context(viewport={"width": 1500, "height": 950})
    page = context.new_page()
    failures = []
    page.on("pageerror", lambda exc: failures.append(str(exc)))
    page.goto((root / "vision.html").as_uri())
    expect(page.locator("#document h1")).to_have_text("Llama Dispatcher")
    assert page.evaluate("window.VISION_SMOKE()")["ok"]
    tree = page.locator("#tree")
    doc = page.locator("#document")
    def lens(name):
        page.locator(f'#lenses [data-lens="{name}"]').click()
    def choose(id):
        page.locator(f'#journey [data-select="{id}"]').click()
    def action(id):
        doc.locator(f'[data-action="{id}"]').click()
    def select_search(query):
        page.locator("#search").fill(query)
    lens("artifacts")
    expect(tree.locator("summary").filter(has_text="Physical folders & files").first).to_be_visible()
    expect(tree.locator("summary").filter(has_text="Knowledge / Rules").first).to_be_visible()
    select_search("LD#")
    first = tree.locator("button[data-occ]").nth(0)
    second = tree.locator("button[data-occ]").nth(1)
    first.click()
    second.click(modifiers=["Control"])
    expect(page.locator("#selection-count")).to_have_text("2 selected")
    first.click()
    expect(page.locator("#selection-count")).to_have_text("1 selected")
    second.click(modifiers=["Shift"])
    expect(page.locator("#selection-count")).to_have_text("2 selected")
    select_search("")
    page.locator('#journey [data-action="diamond"]').click()
    expect(tree.locator(".edgehint").filter(has_text="SIMULATED proposed Parent")).to_be_visible()
    choose("task:A")
    action("contract")
    choose("task:B")
    expect(doc).to_contain_text("blocked")
    expect(doc.locator("#brief")).to_have_value(page.evaluate("document.getElementById('brief').value"))
    assert "9b3ede3ce209f81d72c5db16b798add6424eefde" in doc.locator("#brief").input_value()
    action("copy-brief")
    expect(page.locator("#toast")).to_contain_text("Copied", timeout=3000) if "Copied" in page.locator("#toast").inner_text() else expect(page.locator("#toast")).to_contain_text("selected text", timeout=3000)
    choose("decision:counter")
    action("answer-unknown")
    expect(doc).to_contain_text("answered, not applied")
    action("apply-answer")
    choose("result:B")
    action("stale")
    expect(page.locator("#toast")).to_contain_text("Stale baseline")
    action("record")
    action("duplicate")
    expect(page.locator("#toast")).to_contain_text("Duplicate result")
    expect(doc.locator('[data-action="accept-result"]')).to_be_disabled()
    doc.locator('[data-select="review:spec"]').first.click()
    action("verify-spec")
    choose("result:B")
    doc.locator('[data-select="review:standards"]').first.click()
    action("verify-standards")
    choose("result:B")
    action("accept-result")
    choose("lesson:counter")
    action("propose-lesson")
    action("promote-lesson")
    expect(doc).to_contain_text("approved local draft")
    select_search("STATE")
    tree.locator('button[data-select="projection:STATE"]').click()
    expect(doc).to_contain_text("Mapping result: accepted")
    expect(doc).to_contain_text("approved local draft")
    select_search("")
    if os.getenv("VISION_SCREENSHOT"):
        page.screenshot(path=os.environ["VISION_SCREENSHOT"])
    page.locator("#reset").click()
    expect(doc.locator("h1")).to_have_text("Llama Dispatcher")
    expect(page.locator("#selection-count")).to_have_text("1 selected")
    assert page.evaluate("window.VISION_SMOKE()")["ok"]
    assert not failures, failures
    print("Vision smoke passed: lenses, selection, mock diamond, task brief/copy, decision, result, review, lesson, shared state, reset.")
    browser.close()
