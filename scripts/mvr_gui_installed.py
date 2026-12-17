"""Exercise the installed product outside the development checkout in CI."""
from contextlib import contextmanager
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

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
        process.terminate()
        process.wait(timeout=15)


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
        add(source)
        page.get_by_text("0 of 1 Nodes selected", exact=True).wait_for()
        assert list(source.iterdir()) == [source / "CONTEXT.src.md"]
        page.get_by_text("Upgrade project", exact=True).click()
        click("Review upgrade")
        upgraded = base / "Working"
        page.get_by_placeholder("New private folder (absolute path)").fill(str(upgraded))
        click("Apply reviewed changes")
        project = page.locator(".workspace").filter(has_text=str(upgraded))
        project.get_by_text("Project actions", exact=True).click()
        click("Enable editing for this session")
        page.wait_for_function("""() => Array.from(document.querySelectorAll('button')).some(
          b=>b.innerText==='Enable editing for this session' && b.disabled)""")
        project.get_by_text("0 of 1 Nodes selected", exact=True).click()
        project.get_by_role("button", name="Company", exact=True).click()
        page.locator(".tree-item").filter(has_text="Team practice").first.click()
        click("Find Usages")
        page.get_by_role("dialog").locator(".result-row").first.wait_for()
        page.keyboard.press("Escape")
        click("Copy (1)")
        click("Paste before")
        page.get_by_role("button", name="Add Rule", exact=True).wait_for()
        assert (upgraded / "CONTEXT.node.yaml").read_text().count("Check the examples.") == 2
        assert (source / "CONTEXT.src.md").read_bytes() == original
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
            page.get_by_text("Selected Contexts", exact=True).click()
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
