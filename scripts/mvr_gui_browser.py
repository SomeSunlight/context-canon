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
        # Persist explicit personal exclusion across reload, not a project edit.
        page.get_by_role("button",name="Clear selection",exact=True).click()
        assert page.locator(".library-node:enabled").count()==0
        page.reload()
        page.get_by_role("heading",name="Library",exact=True).wait_for()
        assert page.locator(".library-node:enabled").count()==0
        # Processing coverage is independent of the cleared personal Library.
        page.get_by_role("button",name="Changes",exact=True).click()
        page.get_by_role("heading",name="Changes",exact=True).wait_for()
        page.get_by_label("Processing owner").click(timeout=60000)
        page.locator(".ant-select-item-option-content:visible").filter(has_text="operator-progress-candidate").click()
        page.get_by_text("Git transport progress review",exact=True).wait_for(timeout=60000)
        page.get_by_text("endpoint absent",exact=True).wait_for()
        page.get_by_role("button",name="Record reconciliation",exact=True).click(timeout=60000)
        incoming=page.locator(".change-card").filter(has_text="CCW-018").filter(has_text="nodes/internal/framework-development")
        incoming.get_by_role("button",name="Record disposition",exact=True).click(timeout=60000)
        page.get_by_label("Actor",exact=True).fill("Disposable browser fixture")
        page.get_by_label("Rationale",exact=True).fill("Plan review separately from acceptance and implementation")
        page.get_by_label("Optional work group",exact=True).fill("GH-157")
        page.get_by_role("button",name="Save disposition",exact=True).click()
        page.get_by_role("dialog",name="Record finding disposition").wait_for(state="hidden",timeout=60000)
        page.get_by_text("plan review · GH-157",exact=False).first.wait_for()
        page.get_by_role("button",name="Register artifact relationship",exact=True).click()
        page.get_by_label("Title",exact=True).fill("Operator progress guidance audit")
        page.get_by_label("Source file (repo-relative)",exact=True).fill("nodes/library/development-workflow/docs/operator-progress.md")
        page.get_by_label("Dependent file (repo-relative)",exact=True).fill("src/contextcanon/git_transport.py")
        page.get_by_role("button",name="Save relationship",exact=True).click()
        page.get_by_role("dialog",name="Register artifact relationship").wait_for(state="hidden",timeout=60000)
        artifact=page.locator(".change-card").filter(has_text="Operator progress guidance audit")
        artifact.get_by_role("button",name="Assess artifact",exact=True).click(timeout=60000)
        page.get_by_label("Actor",exact=True).fill("Disposable browser audit")
        page.get_by_label("Rationale",exact=True).fill("Blocking quiet clone needs caller progress audit; no runtime compliance assertion")
        page.get_by_role("button",name="Save assessment",exact=True).click()
        page.get_by_role("dialog",name="Assess artifact").wait_for(state="hidden",timeout=60000)
        artifact.get_by_text("needs change",exact=True).wait_for()
        page.screenshot(path=str(output/"19-changes.png"),full_page=True)
        page.get_by_role("button",name="Library",exact=True).click()
        page.get_by_role("heading",name="Library",exact=True).wait_for()
        assert page.locator(".library-node:enabled").count()==0
        page.get_by_role("button",name="Select all",exact=True).click()
        assert page.locator(".library-node:enabled").count()==25
        page.screenshot(path=str(output/"01-library.png"),full_page=True)
        # Use real fixture identity/label, not a synthetic mock.
        button = page.locator(".workspace").filter(has=page.get_by_text("llama-dispatcher",exact=True)).locator(".library-node").first
        button.click()
        page.get_by_role("main",name="Object document").wait_for()
        page.get_by_text("Effective inherited knowledge",exact=False).count()
        page.locator(".tree-item:visible").first.wait_for()
        page.screenshot(path=str(output/"02-context.png"))
        official = page.get_by_text("Official Context · LLM preview",exact=True)
        official.wait_for()
        assert page.locator(".agent-preview").count()==0
        official.click()
        preview=page.locator(".agent-preview")
        preview.locator(".markdown").wait_for()
        page.screenshot(path=str(output/"10-llm-preview.png"))
        preview.get_by_role("button",name="Source",exact=True).click()
        source=preview.locator(".source-view").text_content()
        assert source and "Effective Context" in source
        with page.expect_download() as agent_event:
            preview.get_by_role("button",name="Download agent Markdown",exact=True).click()
        assert agent_event.value.suggested_filename=="effective-context.md"
        assert Path(agent_event.value.path()).read_bytes()==source.encode("utf-8")
        page.get_by_text("Exact legacy package · compatibility and provenance",exact=True).click()
        export = page.get_by_role("button",name="Export CONTEXT.md",exact=True)
        export.wait_for()
        with page.expect_download() as event:
            export.click()
        download = event.value
        assert download.suggested_filename == "CONTEXT.md"
        assert Path(download.path()).stat().st_size > 0
        page.locator(".exact-content .markdown").wait_for()
        page.screenshot(path=str(output/"06-official-context.png"))
        official.click()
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
        page.get_by_text("Official Context · LLM preview",exact=True).click()
        page.get_by_text("Exact legacy package · compatibility and provenance",exact=True).click()
        package_link=page.locator(".exact-content .markdown-link").filter(has_text="filesystem-cleanup.md").first
        package_link.wait_for()
        package_link.click()
        page.get_by_role("heading",name="filesystem-cleanup.md",exact=True).wait_for()
        page.get_by_role("button",name="Download original",exact=True).wait_for()
        page.screenshot(path=str(output/"09-package-link.png"))
        # Actual authoring is authorized only for the disposable candidate.
        page.get_by_role("button",name="Library",exact=True).click()
        candidate=page.locator(".workspace").filter(has=page.get_by_text("operator-progress-candidate",exact=True))
        candidate.get_by_role("button").filter(has_text="Development Workflow").click()
        search=page.get_by_placeholder("Search text or ID")
        search.fill("CCW-018")
        search.press("Enter")
        page.locator(".result-row").first.wait_for()
        page.locator(".result-row").first.click()
        page.get_by_role("button",name="Edit Rule",exact=True).click()
        modal=page.get_by_role("dialog",name="Edit local Rule")
        statement=modal.get_by_label("Rule statement · normative")
        old=statement.input_value()
        suffix=" Browser fixture edit; not for publication."
        statement.fill(old+suffix)
        page.screenshot(path=str(output/"11-rule-editor.png"))
        modal.get_by_role("button",name="Cancel",exact=True).click()
        modal.get_by_role("button",name="Discard draft",exact=True).click()
        modal.wait_for(state="hidden")
        page.get_by_role("button",name="Edit Rule",exact=True).click()
        statement=modal.get_by_label("Rule statement · normative")
        assert statement.input_value()==old
        statement.fill(old+suffix)
        modal.get_by_role("button",name="Save Rule",exact=True).click()
        modal.wait_for(state="hidden")
        page.get_by_text("Rule saved. Accepted packages are unchanged.",exact=True).wait_for()
        page.locator(".statement").filter(has_text=suffix.strip()).wait_for()
        page.get_by_role("button",name="Owning Context",exact=True).click()
        page.get_by_text("Official Context · LLM preview",exact=True).click()
        page.locator(".agent-preview .markdown").filter(has_text=suffix.strip()).wait_for()
        page.screenshot(path=str(output/"12-saved-rule-preview.png"))
        page.get_by_role("button",name="Add Rule",exact=True).click()
        create=page.get_by_role("dialog",name="Create local Rule")
        create.get_by_label("Title",exact=True).fill("Disposable new browser Rule")
        create.get_by_label("Group",exact=True).fill("Browser test")
        create.get_by_label("Rule statement · normative").fill("This Rule exists only in the disposable fixture.")
        create.get_by_label("Why · rationale").fill("Exercise stable identity allocation.")
        create.get_by_role("button",name="Create Rule",exact=True).click()
        create.wait_for(state="hidden")
        page.get_by_role("heading",name="Disposable new browser Rule",exact=True).wait_for()
        page.get_by_text("ⓘ Explanation (non-normative)",exact=True).click()
        page.get_by_role("button",name="Add Explanation",exact=True).click()
        annotation=page.get_by_role("dialog",name="Non-normative Explanation")
        example="Illustrative example; never an agent instruction."
        annotation.get_by_role("textbox",name="Explanation",exact=True).fill(example)
        page.screenshot(path=str(output/"16-explanation-editor.png"))
        annotation.get_by_role("button",name="Save Explanation",exact=True).click()
        annotation.wait_for(state="hidden")
        page.get_by_text("Explanation saved. Accepted packages are unchanged.",exact=True).wait_for()
        page.get_by_text("ⓘ Explanation (non-normative)",exact=True).click()
        page.get_by_text(example,exact=True).wait_for()
        page.screenshot(path=str(output/"17-explanation.png"))
        page.get_by_role("button",name="Reveal selected object",exact=True).click()
        page.locator(".ant-tree-node-selected").filter(has_text="Disposable new browser Rule").wait_for()
        page.get_by_role("link",name="Skip to document").focus()
        page.keyboard.press("Enter")
        assert page.locator("#object-document").evaluate("(e) => e === document.activeElement")
        page.set_viewport_size({"width":390,"height":844})
        page.screenshot(path=str(output/"18-mobile-keyboard.png"))
        # Report overflowing DOM candidates if the viewport contract fails.
        overflow=page.evaluate("() => ({width:document.body.scrollWidth, viewport:innerWidth, elements:[...document.querySelectorAll(\"body *\")].filter(e=>e.getBoundingClientRect().right>innerWidth+1).slice(0,20).map(e=>[e.tagName,String(e.className),Math.round(e.getBoundingClientRect().right)])})")
        assert overflow["width"] <= overflow["viewport"] + 1, overflow
        page.set_viewport_size({"width":1440,"height":1000})
        page.get_by_role("button",name="Owning Context",exact=True).click()
        page.get_by_text("Official Context · LLM preview",exact=True).click()
        page.locator(".agent-preview .markdown").filter(has_text="This Rule exists only in the disposable fixture.").wait_for()
        assert example not in page.locator(".agent-preview .markdown").inner_text()
        page.screenshot(path=str(output/"13-created-rule-preview.png"))
        page.get_by_role("button",name="Add Topic",exact=True).click()
        topic_editor=page.get_by_role("dialog",name="Create local Topic")
        topic_editor.get_by_label("Title",exact=True).fill("Disposable browser Topic")
        topic_editor.get_by_label("When to use",exact=True).fill("When verifying Topic authoring.")
        topic_editor.get_by_label("Source locator 1",exact=True).fill("docs/operator-progress.md")
        topic_editor.get_by_label("Resource Why 1 · optional",exact=True).fill("Exact authored locator.")
        topic_editor.get_by_role("button",name="Create Topic",exact=True).click()
        topic_editor.wait_for(state="hidden")
        page.get_by_role("heading",name="Disposable browser Topic",exact=True).wait_for()
        page.get_by_role("button",name="Edit Topic",exact=True).click()
        topic_editor=page.get_by_role("dialog",name="Edit local Topic")
        locator=topic_editor.get_by_label("Source locator 1",exact=True)
        locator.wait_for()
        assert locator.input_value()=="docs/operator-progress.md"
        topic_editor.get_by_label("When to use",exact=True).fill("When verifying revised Topic authoring.")
        page.screenshot(path=str(output/"14-topic-editor.png"))
        topic_editor.get_by_role("button",name="Save Topic",exact=True).click()
        topic_editor.wait_for(state="hidden")
        page.get_by_text("When verifying revised Topic authoring.",exact=True).wait_for()
        page.get_by_role("button",name="Owning Context",exact=True).click()
        page.get_by_text("Official Context · LLM preview",exact=True).click()
        page.locator(".agent-preview .markdown").filter(has_text="When verifying revised Topic authoring.").wait_for()
        page.screenshot(path=str(output/"15-saved-topic-preview.png"))
        assert not errors, errors
        print(f"Chromium real-corpus Library (25 Nodes), current/all, rule detail, browser history, search and raw edges verified in {time.monotonic()-start:.2f}s",flush=True)
        browser.close()


if __name__ == "__main__":
    smoke(sys.argv[1], Path(sys.argv[2]))
