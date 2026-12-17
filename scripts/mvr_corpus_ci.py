"""Explicit acquisition of the public I0 cases for isolated regression CI.

Private projects must instead be captured from authorized local clones.
No source content, credentials, report contents or snapshots are uploaded.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from scripts.mvr_corpus import canonical_bytes, freeze, git, summary

REGISTRY = Path(__file__).with_name("mvr_corpus_cases.json")


def acquire(case: dict, target: Path) -> None:
    name = case["repository"]
    commit = case["commit"]
    if not re.fullmatch(r"SomeSunlight/[A-Za-z0-9_-]+", name):
        raise ValueError("Only explicitly listed public owner repositories are allowed")
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("Exact public revision required")
    target.mkdir()
    git(target, "init", "--bare", "--template=")
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_TERMINAL_PROMPT="0", GIT_NO_LAZY_FETCH="1")
    subprocess.run(
        ["git", "-C", str(target), "-c", "protocol.allow=never",
         "-c", "protocol.https.allow=always", "-c", "credential.helper=",
         "fetch", "--depth=1", "--no-tags", "--no-recurse-submodules",
         "--no-write-fetch-head", "https://github.com/" + name + ".git",
         commit + ":refs/heads/frozen"],
        env=env, check=True,
    )
    git(target, "symbolic-ref", "HEAD", "refs/heads/frozen")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--capture-only", action="store_true",
                        help="Capture all exact public snapshots before installing the legacy oracle")
    args = parser.parse_args()
    output = args.output.resolve()
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    if args.capture_only:
        output.mkdir(parents=True, exist_ok=False)
        for case in registry["cases"]:
            print("Capturing " + case["id"] + " at " + case["commit"], flush=True)
            source = output / (case["id"] + ".source.git")
            acquire(case, source)
            snapshot = output / case["id"]
            data = freeze(source, snapshot, case["commit"])
            info = summary(data)
            for key in ("tracked_entries", "package_manifests", "tree", "manifest_sha256"):
                expected = case.get("expected_" + key)
                if expected is not None and info[key] != expected:
                    raise ValueError(f"{case['id']}: {key} {info[key]} != {expected}")
            for fixture in case.get("fixture_paths", []):
                if not any(e["path"].startswith(fixture + "/") for e in data["entries"]):
                    raise ValueError(f"Missing fixture {fixture}")
            print(json.dumps(info, ensure_ascii=True), flush=True)
        return

    from scripts.mvr_legacy_oracle import qualify, report_summary
    summaries = {}
    for case in registry["cases"]:
        print("Qualifying " + case["id"], flush=True)
        report = qualify(output / case["id"], case["commit"])
        info = report_summary(report)
        expected = case.get("expected_node_paths")
        if expected is not None and sorted(info["live_nodes"]) != sorted(expected):
            raise ValueError(f"{case['id']}: discovered live Nodes differ from pinned inventory")
        if info["drift"] != case["expected_drift"]:
            raise ValueError(f"{case['id']}: published output drift differs from frozen oracle")
        if info["report_sha256"] != case["expected_oracle_report_sha256"]:
            raise ValueError(f"{case['id']}: semantic/byte report differs from frozen oracle")
        # Candidate drift is deliberately expected and never repaired here.
        path = output / (case["id"] + ".oracle.json")
        if path.exists():
            raise ValueError("Refusing to overwrite existing oracle report")
        path.write_bytes(canonical_bytes(report))
        summaries[case["id"]] = info
        print(json.dumps(info, ensure_ascii=True), flush=True)
    (output / "oracle-summaries.json").write_bytes(canonical_bytes(summaries))


if __name__ == "__main__":
    main()
