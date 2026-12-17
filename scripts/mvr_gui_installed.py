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
        browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve())
