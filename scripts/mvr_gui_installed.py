"""Exercise the installed product outside the development checkout in CI."""
from contextlib import contextmanager
from pathlib import Path
import os
import signal
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

PINS = {
    "context-canon": ("db5ea106d2f3605a04eb2171ff6f552ca3118cc4", 6),
    "Llama_Dispatcher": ("1416f14d814adad890a3c1903ed17689f6ab7585", 3),
}


@contextmanager
def running(tool, base, offline=False):
    env = dict(os.environ, CONTEXTCANON_PROFILE=str(base / "profile"))
    if offline:
        env["GIT_ALLOW_PROTOCOL"] = ""
        env["GIT_CONFIG_NOSYSTEM"] = "1"
    process = subprocess.Popen([tool, "gui"], cwd=base, env=env, stdout=subprocess.PIPE, text=True)
    try:
        url = process.stdout.readline().strip().split()[-1]
        assert url.startswith("http://127.0.0.1:8765/#session=")
        for _ in range(100):
            try:
                with urlopen(url.split("#")[0], timeout=1):
                    break
            except OSError:
                time.sleep(.1)
        yield url
    finally:
        if process.poll() is None:
            process.send_signal(signal.SIGINT)
            assert process.wait(timeout=15) == 0


def check(page):
    data = page.evaluate("""async () => {
      const headers = {Authorization:'Bearer '+sessionStorage.getItem('contextcanon-session'),
                       'Content-Type':'application/json'};
      const library=await (await fetch('/api/v1/library',{headers})).json();
      const result=[];
      for(const n of library.nodes){
        const read=async operation=>{
          const r=await fetch('/api/v1/query',{method:'POST',headers,body:JSON.stringify({
            operation,observation:library.observation,loaded:[n.scope],address:n.address})});
          if(!r.ok)throw Error('Query failed '+operation);
          return r;
        };
        const preview=(await (await read('context-preview')).json()).preview.text;
        if(preview!==await (await read('download-preview')).text())throw Error('Preview drift');
        const bytes=new Uint8Array(await (await read('download')).arrayBuffer());
        result.push([library.sources[n.scope],n.locator,Array.from(bytes),preview]);
      }
      return result;
    }""")
    assert len(data) == 9, len(data)
    for sha, count in PINS.values():
        assert sum(row[0]["revision"] == sha for row in data) == count
    for source, path, content, preview in data:
        blob = (Path(path) / "CONTEXT.md").as_posix()
        assert bytes(content) == subprocess.check_output(
            ["git", "-C", source["root"], "show", source["revision"] + ":" + blob])
        assert "Effective Context" in preview
    return data


def local_trial(tool, browser, base):
    """Use only local data and fail on every attempted external browser request."""
    base.mkdir()
    source = base / "Company"
    source.mkdir()
    original = (b'# Company\n<!-- ctx:node id="company" name="Company" version="1" -->\n\n'
                b'## Local Rules\n\n- **Team practice:** Check the examples.\n'
                b'  Why: Repeatability.\n  <!-- ctx:rule id="C1" -->\n')
    (source / "CONTEXT.src.md").write_bytes(original)
    page = browser.new_page()
    page.set_default_timeout(30000)
    external = []
    def guard(route):
        if route.request.url.startswith("http://127.0.0.1:8765/"):
            route.continue_()
        else:
            external.append(route.request.url)
            route.abort()
    page.route("**/*", guard)

    def click(label):
        page.get_by_role("button", name=label, exact=True).click()

    def add(path):
        page.get_by_label("Source location").fill(str(path))
        click("Add source")

    with running(tool, base, offline=True) as url:
        page.goto(url)
        duplicate = subprocess.run([tool, "gui"], cwd=base, timeout=30, text=True,
                                   env=dict(os.environ, CONTEXTCANON_PROFILE=str(base / "duplicate")),
                                   capture_output=True)
        assert duplicate.returncode == 2 and "local port 8765" in duplicate.stderr
        assert "#session=" not in duplicate.stdout and not (base / "duplicate").exists()
        add(source)
        page.get_by_text("0 of 1 Nodes selected", exact=True).wait_for()
        assert list(source.iterdir()) == [source / "CONTEXT.src.md"]
        page.get_by_role("checkbox", name="Company", exact=True).check()
        page.get_by_text("Update project", exact=True).click()
        page.get_by_text("Try on a separate copy instead", exact=True).click()
        click("Preview project copy")
        page.get_by_text("Main project folder", exact=True).wait_for()
        upgraded = base / "Working"
        destination = page.get_by_label("New folder for the project copy", exact=True)
        expect(destination).to_have_value(str(source) + "-editable")
        assert not Path(destination.input_value()).exists()
        page.get_by_text("New Rules will be saved only", exact=False).wait_for()
        destination.fill(str(upgraded))
        click("Create project copy")
        project = page.locator(".workspace").filter(has_text=str(upgraded))
        project.get_by_role("button", name="Edit project for this session").wait_for()
        assert (source / "CONTEXT.src.md").read_bytes() == original
        expect(page.locator(".workspace")).to_have_count(2)
        # Keep editing the original checkout. Exercise restoration before authoring.
        project = page.locator(".workspace").filter(has_text=str(source))
        project.get_by_role("button", name="Preview update").click()
        project.get_by_text("Update CONTEXT.src.md", exact=True).wait_for()
        assert not (source / "CONTEXT.node.yaml").exists()
        project.get_by_role("button", name="Update this folder").click()
        project.get_by_role("button", name="Preview undoing the update").click()
        project.get_by_role("button", name="Restore original files").click()
        project.get_by_role("button", name="Preview update").wait_for()
        assert (source / "CONTEXT.src.md").read_bytes() == original
        assert not (source / "CONTEXT.node.yaml").exists()
        project.get_by_role("button", name="Preview update").click()
        project.get_by_role("button", name="Update this folder").click()
        project.get_by_role("button", name="Edit project for this session").wait_for()
        previous = source / ".context/context.yaml"
        previous.write_bytes(b"earlier output")
        project.get_by_role("button", name="Edit project for this session").click()
        project.get_by_role("button", name="Review existing files").click()
        page.get_by_role("dialog", name="First comparison with existing files").wait_for()
        assert previous.read_bytes() == b"earlier output"
        click("Back up changes and regenerate listed files")
        project.get_by_text("Previous files backed up", exact=False).wait_for()
        assert previous.read_bytes() != b"earlier output"
        project.get_by_role("button", name="Switch to read only").wait_for()
        project.get_by_text("1 of 1 Nodes selected", exact=True).wait_for()
        click("Open workspace (1)")
        page.get_by_role("heading", name="Company", exact=True).wait_for()
        sidebar = page.get_by_role("complementary", name="Knowledge navigation")
        divider = page.get_by_role("separator", name="Tree width")
        before = sidebar.bounding_box()["width"]
        divider.press("ArrowRight")
        width = sidebar.bounding_box()["width"]
        assert width > before
        for action in ("Switch to read only", "Edit project for this session"):
            with page.expect_response(lambda r: r.url.endswith("/project")) as grant:
                sidebar.get_by_role("button", name=action, exact=True).click()
            assert grant.value.ok, grant.value.status
        sidebar.get_by_role("button", name="Switch to read only").wait_for()
        page.locator(".tree-item").filter(has_text="Team practice").first.click()
        click("Find Usages")
        page.get_by_role("dialog").locator(".result-row").first.wait_for()
        page.keyboard.press("Escape")
        click("Copy (1)")
        click("Paste before")
        expect(page.locator(".tree-item").filter(has_text="Team practice")).to_have_count(2, timeout=30000)
        assert (source / "CONTEXT.node.yaml").read_text().count("Check the examples.") == 2
        page.locator(".tree-item").filter(has_text="C1").first.click()
        with page.expect_response(lambda r: r.url.endswith("/move-rule")) as move:
            click("↑ Move up")
        assert move.value.ok
        rules = page.locator('.tree-item[draggable="true"]')
        expect(rules.first.locator(".node-id")).to_have_text("C1")
        expect(rules.nth(1).locator(".node-id")).to_have_text("#1")
        with page.expect_response(lambda r: r.url.endswith("/move-rule")) as dropped:
            rules.nth(1).drag_to(rules.first, target_position={"x": 5, "y": 2})
        assert dropped.value.ok
        expect(rules.nth(1).locator(".node-id")).to_have_text("C1")
        for index, title in enumerate(("Review tests", "Review evidence")):
            click("Add Rule")
            create = page.get_by_role("dialog", name="Create local Rule")
            create.get_by_label("Title", exact=True).fill(title)
            group = create.get_by_label("Group", exact=True)
            if index:
                expect(group).to_have_value("Review")
            else:
                group.fill("Review")
            create.get_by_label("Rule statement · normative").fill(title + " before approval.")
            create.get_by_label("Why · rationale").fill("Make decisions reproducible.")
            click("Create Rule")
            page.get_by_text(f"Rule #{index + 2} saved. Accepted packages are unchanged.", exact=True).wait_for()
            page.get_by_role("heading", name=title, exact=True).wait_for()
        assert "Review evidence" in (source / "CONTEXT.node.yaml").read_text()
        output = source / "CONTEXT.md"
        official = output.read_bytes()
        assert b"Review evidence" in official
        output.chmod(0o600)
        output.write_bytes(b"external change")
        click("Check generated files")
        click("Review external changes (1)")
        click("Back up changes and regenerate listed files")
        page.get_by_text("Previous files backed up", exact=False).wait_for()
        assert output.read_bytes() == official
        assert "Review evidence" not in (upgraded / "CONTEXT.node.yaml").read_text()
        page.goto("about:blank")
    with running(tool, base, offline=True) as url:
        page.goto(url)
        page.get_by_role("heading", name="Company", exact=True).wait_for()
        page.get_by_role("button", name="Edit project for this session").wait_for()
        assert abs(sidebar.bounding_box()["width"] - width) < 2
        for number, title in enumerate(("Review tests", "Review evidence"), start=2):
            row = page.locator(".tree-item").filter(has_text=title)
            expect(row.locator(".node-id")).to_have_text(f"#{number}")
            row.click()
            expect(page.locator(".document .meta code")).to_have_text(f"#{number}")
            page.get_by_role("heading", name=title, exact=True).wait_for()
            expect(page.get_by_role("button", name="Edit Rule", exact=True)).to_have_count(0)
        click("Library")
        empty = base / "Empty"
        empty.mkdir()
        page.get_by_text("Add a source", exact=True).click()
        add(empty)
        page.get_by_text("Create Context", exact=True).click()
        page.get_by_placeholder("Context name").fill("New Company")
        click("Review creation")
        click("Apply reviewed changes")
        page.locator(".workspace").filter(has_text=str(empty)).get_by_text(
            "0 of 1 Nodes selected", exact=True).wait_for()
        assert (empty / "CONTEXT.node.yaml").is_file()
        markdown = base / "Handbook"
        subprocess.run(["git", "init", "-q", markdown], check=True)
        (markdown / "README.md").write_text("# Team handbook\n")
        if not page.get_by_label("Source location").is_visible():
            page.get_by_text("Add a source", exact=True).click()
        add(markdown)
        page.get_by_text("Onboarding", exact=True).click()
        click("Initialize onboarding")
        page.get_by_text("Continue with Step 01", exact=False).wait_for()
        assert not (markdown / "CONTEXT.node.yaml").exists()
        large = base / "Many"
        for i in range(11):
            folder = large / f"n{i}"
            folder.mkdir(parents=True)
            rules = "".join(f'- **Example {j}:** Check example {j}.\n  Why: Keep coverage.\n  <!-- ctx:rule id="R{j}" -->\n' for j in range(12))
            (folder / "CONTEXT.src.md").write_text(
                f'# Group {i}\n<!-- ctx:node id="group{i}" name="Group {i}" version="1" -->\n\n## Local Rules\n\n'+rules)
        if not page.get_by_label("Source location").is_visible():
            page.get_by_text("Add a source", exact=True).click()
        add(large)
        many = page.locator(".workspace").filter(has_text=str(large))
        many.get_by_text("0 of 11 Nodes selected",exact=True).wait_for()
        many.get_by_text("Update project", exact=True).click()
        many.get_by_role("button", name="Preview update").click()
        expect(many.locator(".upgrade-summary > ul:first-of-type > li")).to_have_count(11, timeout=60000)
        expect(many.get_by_text("The original formatting", exact=False)).to_have_count(1)
        many.get_by_role("button", name="Cancel").click()
        click("Clear")
        many.get_by_role("checkbox",name="Many",exact=True).check()
        click("Workspace")
        expect(page.locator(".workspace-branch")).to_have_count(11)
        page.locator(".branch-name").filter(has_text="Group 10").click()
        page.get_by_role("heading",name="Group 10",exact=True).wait_for()
        click("Issues & Work")
        page.get_by_role("heading",name="Issues & Work",exact=True).wait_for()
        click("Changes")
        page.get_by_text("No projects set up for change review",exact=True).wait_for()
    assert not external
    page.close()


def run(tool):
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as playwright:
        base = Path(tmp)
        browser = playwright.chromium.launch()
        page = browser.new_page()
        page.set_default_timeout(90000)
        with running(tool, base) as url:
            page.goto(url)
            page.get_by_role("heading", name="Sources", exact=True).wait_for()
            for index, (name, (sha, count)) in enumerate(PINS.items()):
                if index:
                    page.get_by_text("Add a source", exact=True).click()
                else:
                    page.locator(".source-form .ant-select").click()
                    page.locator(".ant-select-item-option-content:visible").filter(
                        has_text="GitHub").click()
                page.get_by_label("Source location").fill("SomeSunlight/" + name)
                page.get_by_label("Revision").fill(sha)
                page.get_by_role("button", name="Add source", exact=True).click()
                page.get_by_text(f"0 of {count} Nodes selected", exact=True).wait_for()
            expected = check(page)
            page.get_by_text("0 of 6 Nodes selected", exact=True).click()
            page.get_by_label("Select ContextCanon Gateway", exact=True).check()
            page.get_by_role("button", name="ContextCanon Gateway", exact=True).click()
            page.locator(".document").wait_for()
        with running(tool, base, offline=True) as url:
            page.goto("about:blank")
            page.goto(url)
            page.locator(".document").wait_for()
            page.get_by_role("button", name="Library", exact=True).click()
            page.get_by_text("1 of 6 Nodes selected", exact=True).wait_for()
            assert check(page) == expected
            page.get_by_text("1 of 6 Nodes selected", exact=True).click()
            page.get_by_role("button", name="ContextCanon Gateway", exact=True).click()
            page.get_by_text("Workspace (1)", exact=True).click()
            search = page.get_by_placeholder("Search text or ID")
            search.fill("Llama Dispatcher")
            search.press("Enter")
            page.get_by_text("No matching observed objects", exact=True).wait_for()
            page.get_by_text("Entire Library", exact=True).click()
            page.locator(".result-row").filter(has_text="Llama Dispatcher").first.click()
            page.get_by_role("button", name="Add to selection", exact=True).click()
            page.get_by_role("button", name="Library", exact=True).click()
            page.get_by_text("1 of 3 Nodes selected", exact=True).wait_for()
        local_trial(tool, browser, base / "local")
        browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve())
