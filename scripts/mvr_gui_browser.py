"""Real Chromium smoke against the HTTP API and pinned corpus, not mock data."""
import json
from pathlib import Path
import sys
import time

from playwright.sync_api import sync_playwright


def smoke(url, output):
    output.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width":1440,"height":1000}, device_scale_factor=1)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(url)
        page.get_by_role("heading",name="Library",exact=True).wait_for(timeout=60000)
        page.get_by_text("offline-example",exact=True).wait_for()
        assert page.locator(".library-node").count() == 25
        page.screenshot(path=str(output/"01-library.png"),full_page=True)
        # Use real fixture identity/label, not a synthetic mock.
        button = page.locator(".workspace").filter(has=page.get_by_text("llama-dispatcher",exact=True)).locator(".library-node").first
        button.click()
        page.get_by_role("main",name="Object document").wait_for()
        page.get_by_text("Effective inherited knowledge",exact=False).count()
        page.locator(".tree-item:visible").first.wait_for()
        page.screenshot(path=str(output/"02-context.png"))
        page.get_by_text("Official Context · exact observed package",exact=True).click()
        export = page.get_by_role("button",name="Export CONTEXT.md",exact=True)
        export.wait_for()
        with page.expect_download() as event:
            export.click()
        download = event.value
        assert download.suggested_filename == "CONTEXT.md"
        assert Path(download.path()).stat().st_size > 0
        page.locator(".exact-content .markdown").wait_for()
        page.screenshot(path=str(output/"06-official-context.png"))
        page.get_by_text("Official Context · exact observed package",exact=True).click()
        # Select an actual Rule through the tree, then inspect Why and exact identity.
        rule = page.locator(".tree-item:visible").filter(has_text="§").first
        rule.wait_for()
        rule.click()
        page.get_by_role("heading",name="Rule",exact=True).wait_for()
        page.get_by_role("heading",name="Why",exact=True).wait_for()
        page.screenshot(path=str(output/"03-rule.png"))
        old_url = page.url
        page.go_back()
        page.get_by_role("main",name="Object document").wait_for()
        page.go_forward()
        page.get_by_role("heading",name="Rule",exact=True).wait_for()
        assert page.url == old_url
        # All loaded scope and search over real repeated logical identities.
        page.get_by_text("All loaded Contexts",exact=True).click()
        search = page.get_by_placeholder("Search text or ID")
        search.fill("Development Workflow")
        search.press("Enter")
        page.locator(".result-row").first.wait_for()
        page.screenshot(path=str(output/"04-cross-context-search.png"))
        search.fill("")
        page.locator(".controls .ant-select").filter(has_text="Knowledge").click()
        page.locator(".ant-select-item-option-content:visible").filter(has_text="Raw Edges").click()
        page.locator(".edge-row").first.wait_for()
        page.screenshot(path=str(output/"05-raw-edges.png"))
        # Navigate an actual unpublished #158 Topic; do not rely on a
        # conditional "if present" assertion. The accepted baseline remains separate.
        page.get_by_role("button",name="Library",exact=True).click()
        candidate = page.locator(".workspace").filter(has=page.get_by_text("operator-progress-candidate",exact=True))
        candidate.get_by_role("button").filter(has_text="Development Workflow").click()
        search = page.get_by_placeholder("Search text or ID")
        search.fill("CCW-TOPIC-OPERATOR-PROGRESS")
        search.press("Enter")
        page.locator(".result-row").filter(has_text="Progress feedback for long-running operations").first.click()
        page.get_by_role("heading",name="Targets",exact=True).wait_for()
        link = page.get_by_role("button",name="operator-progress.md",exact=True)
        link.wait_for()
        page.screenshot(path=str(output/"07-topic.png"))
        topic_url = page.url
        link.click()
        page.get_by_role("button",name="Download original",exact=True).wait_for()
        page.locator(".exact-content .markdown").wait_for()
        page.screenshot(path=str(output/"08-resource.png"))
        with page.expect_download() as event:
            page.get_by_role("button",name="Download original",exact=True).click()
        assert event.value.suggested_filename == "operator-progress.md"
        page.go_back()
        page.get_by_role("heading",name="Targets",exact=True).wait_for()
        assert page.url == topic_url
        # A real compiled Official Context link must open its exact Resource,
        # with no direct filesystem or network URL navigation.
        page.get_by_role("button",name="Library",exact=True).click()
        candidate=page.locator(".workspace").filter(has=page.get_by_text("operator-progress-candidate",exact=True))
        candidate.get_by_role("button").filter(has_text="Development Workflow").click()
        page.get_by_text("Official Context · exact observed package",exact=True).click()
        package_link=page.locator(".exact-content .markdown-link").filter(has_text="filesystem-cleanup.md").first
        package_link.wait_for()
        package_link.click()
        page.get_by_role("heading",name="filesystem-cleanup.md",exact=True).wait_for()
        page.get_by_role("button",name="Download original",exact=True).wait_for()
        page.screenshot(path=str(output/"09-package-link.png"))
        assert not errors, errors
        print(f"Chromium real-corpus Library (25 Nodes), current/all, rule detail, browser history, search and raw edges verified in {time.monotonic()-start:.2f}s",flush=True)
        browser.close()


if __name__ == "__main__":
    smoke(sys.argv[1], Path(sys.argv[2]))
