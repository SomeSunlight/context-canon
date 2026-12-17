"""Drive IntelliJ IDEA's actual Linux Replace in Files dialog in a disposable project."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time

from contextcanon.durable_workspace import DIRECTORY, checkpoint
from contextcanon.typed_layout import projection_layout
from scripts.mvr_exposure_trial import stage
from tests.test_typed_workspace import TypedWorkspaceTests


def run(*args):
    return subprocess.check_output(args, stderr=subprocess.DEVNULL).decode().strip()


def main(launcher, evidence):
    evidence.mkdir()
    fixture = TypedWorkspaceTests()
    fixture.setUp()
    try:
        workspace = fixture.activate()
        checkpoint(workspace)
        stage(workspace.repo)
        preview = projection_layout(workspace, "on-demand")
        projection_layout(workspace, "on-demand", expected=preview["revision"])
        authority = workspace.repo / "parent/CONTEXT.node.yaml"
        old = authority.read_bytes()
        objects = workspace.repo / DIRECTORY / "objects"
        sealed = {p: p.read_bytes() for p in objects.rglob("*") if p.is_file()}
        original_sources = {p: p.read_bytes() for p in workspace.repo.rglob("CONTEXT.node.yaml")}
        log = (evidence / "launcher.log").open("w")
        process = subprocess.Popen([str(launcher), str(workspace.repo)], stdout=log, stderr=log)
        try:
            def screen(label):
                path = evidence / (label + ".png")
                run("import", "-window", "root", str(path))
                return run("tesseract", str(path), "stdout", "--psm", "11")

            def key(*keys):
                run("xdotool", "key", "--clearmodifiers", *keys)

            def click_words(label, phrase):
                image = evidence / (label + ".png")
                run("import", "-window", "root", str(image))
                rows = run("tesseract", str(image), "stdout", "--psm", "11", "tsv")
                words = []
                for line in rows.splitlines()[1:]:
                    cols = line.split("\t")
                    if len(cols) == 12 and cols[0] == "5":
                        words.append((cols[11].strip().casefold(), tuple(map(int, cols[6:10])), cols[1:5]))
                for i in range(len(words) - len(phrase) + 1):
                    group = words[i:i + len(phrase)]
                    if [w[0] for w in group] == phrase and group[0][2] == group[-1][2]:
                        x, y, width, height = group[-1][1]
                        run("xdotool", "mousemove", str(x + width // 2), str(y + height // 2), "click", "1")
                        return True
                return False

            deadline = time.monotonic() + 150
            while time.monotonic() < deadline:
                time.sleep(3)
                text = screen("startup").lower()
                if "terms" in text and "user agreement" in text and "accept" in text:
                    print(json.dumps({"status": "unverified", "reason": "interactive vendor agreement",
                                      "observed": "IntelliJ Community Edition startup", "qualified": False}),
                          flush=True)
                    return False
                if "trust" in text and "project" in text:
                    click_words("trust", ["trust", "project"])
                if "project" in text and ("context.node.yaml" in text or "search everywhere" in text
                                          or "project files" in text or "open file" in text):
                    break
            key("Escape", "ctrl+shift+r")
            time.sleep(2)
            if "replace in files" not in screen("replace-dialog").lower() and "replace in path" not in screen("replace-dialog").lower():
                raise RuntimeError("IntelliJ Replace in Files dialog was not observed")
            key("ctrl+a")
            run("xdotool", "type", "--clearmodifiers", "Apply P.")
            key("Tab")
            run("xdotool", "type", "--clearmodifiers", "Apply revised P.")
            time.sleep(3)
            matches = screen("search-results").lower()
            if "context.node.yaml" not in matches:
                raise RuntimeError("The actual result list did not identify the typed Node")
            if not click_words("replace-action", ["replace", "all"]):
                raise RuntimeError("Replace All action was unavailable")
            time.sleep(2)
            confirmation = screen("after-replace").lower()
            if "replace" in confirmation and ("occurrence" in confirmation or "confirmation" in confirmation):
                click_words("confirm", ["replace"])
            key("Escape", "ctrl+s")
            for _ in range(20):
                if authority.read_bytes() != old:
                    break
                time.sleep(0.5)
            if authority.read_bytes() != old.replace(b"Apply P.", b"Apply revised P."):
                raise RuntimeError("IDE edit did not match the exact expected bytes")
            if any(p.read_bytes() != data for p, data in original_sources.items() if p != authority):
                raise RuntimeError("IDE changed a different authoritative source")
            if sealed != {p: p.read_bytes() for p in objects.rglob("*") if p.is_file()}:
                raise RuntimeError("IDE changed the historical object store")
            if "Apply revised P." not in workspace.build()[authority.parent].official_markdown:
                raise RuntimeError("Edited authority did not validate and compile")
            print(json.dumps({"product": "IntelliJ IDEA Community 2024.3.5", "os": "Ubuntu/X11",
                              "operation": "Replace in Files / Replace All", "changed_sources": 1,
                              "unchanged_historical_objects": len(sealed)}))
            return True
        finally:
            process.terminate()
            log.close()
    finally:
        fixture.doCleanups()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("launcher", type=Path)
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args()
    qualified = main(args.launcher, args.evidence)
    (args.evidence / "outcome.json").write_text(json.dumps({"qualified": qualified,
        "result": "exact replacement and unchanged history" if qualified else "interactive vendor agreement"}),
        encoding="utf-8")
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as record:
            record.write(f"qualified={str(qualified).lower()}\n")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as report:
            report.write("Actual Linux IntelliJ Replace in Files: " +
                         ("qualified on the disposable checkout.\n" if qualified else
                          "**unverified**. The installed IDE displayed its interactive user agreement.\n"))
