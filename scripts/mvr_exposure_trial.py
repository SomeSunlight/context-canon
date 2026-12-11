"""Run the I6.6 checkout exposure and optional Codex bootstrap discovery trial.

Usage: python -m scripts.mvr_exposure_trial [--codex]
Only disposable repositories are used. No model request is made.
"""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

from contextcanon.durable_workspace import DIRECTORY, checkpoint, restore_checkpoint
from contextcanon.harness_bootstrap import bootstrap_bytes
from contextcanon.package import artifact_files
from contextcanon.snapshot_engine import LocalObjectStore
from contextcanon.typed_workspace import TypedWorkspace
from tests.test_typed_workspace import TypedWorkspaceTests


def command(root, *args):
    return subprocess.check_output(args, cwd=root, stderr=subprocess.PIPE)


def paths_with(root, term):
    result = subprocess.run(["git", "grep", "-Ilz", "-F", term], cwd=root, capture_output=True)
    if result.returncode not in (0, 1):
        result.check_returncode()
    tracked = sorted(p.decode() for p in result.stdout.split(b"\0") if p)
    files = [p for p in root.rglob("*") if ".git" not in p.relative_to(root).parts and p.is_file()]
    visible = sorted(p.relative_to(root).as_posix() for p in files if term.encode() in p.read_bytes())
    return {"git": tracked, "traversal": visible}


def stage(root):
    command(root, "git", "init", "-q")
    command(root, "git", "-c", "core.autocrlf=false", "add", "-A")


def codex_discovery(root):
    version = command(root, "codex", "--version").decode().strip()
    entry = root / "reader" / "AGENTS.md"
    bootstrap = bootstrap_bytes("agents", "reader").decode()
    def included():
        messages = json.loads(command(entry.parent, "codex", "debug", "prompt-input"))
        def strings(item):
            if isinstance(item, str):
                yield item
            elif isinstance(item, dict):
                for field in item.values():
                    yield from strings(field)
            elif isinstance(item, list):
                for field in item:
                    yield from strings(field)
        return any(bootstrap.strip() in field for field in strings(messages))
    baseline = included()
    entry.write_bytes(bootstrap.encode())
    matched = included()
    if baseline or not matched:
        raise AssertionError("Codex prompt-input discovery differs from the exact isolated entry")
    return {"client": version, "without_entry": baseline, "with_exact_entry": matched}


def trial(codex=False):
    case = TypedWorkspaceTests()
    case.setUp()
    try:
        workspace = case.activate()
        checkpoint(workspace)
        repo = case.repo
        stage(repo)
        term = "Apply P."
        retained = paths_with(repo, term)
        # A separately constructed source-only fixture tests the reader's minimum
        # contract. This is not a classifier for arbitrary user projects.
        clean = case.base / "source-only"
        clean.mkdir()
        shutil.copytree(repo / DIRECTORY, clean / DIRECTORY)
        for node in case.paths:
            (clean / node).mkdir()
            shutil.copyfile(repo / node / "CONTEXT.node.yaml", clean / node / "CONTEXT.node.yaml")
        for name in ("guide.md", "alpha.md"):
            shutil.copyfile(repo / "ref" / name, clean / "ref" / name)
        stage(clean)
        observed = paths_with(clean, term)
        expected = ["parent/CONTEXT.node.yaml"]
        if observed != {"git": expected, "traversal": expected}:
            raise AssertionError(observed)
        state = restore_checkpoint(clean, case.base / "restored")
        reader = TypedWorkspace(clean, Path(state["control"]), LocalObjectStore(Path(state["store"])),
                                node_paths=case.paths)
        for root, compiled in reader.build().items():
            if artifact_files(compiled) != artifact_files(case.expected[root.name]):
                raise AssertionError("Official Context or accepted package bytes differ")
        objects = clean / DIRECTORY / "objects"
        before = {p: p.read_bytes() for p in objects.rglob("*") if p.is_file()}
        authority = clean / expected[0]
        raw = authority.read_bytes()
        temporary = authority.with_suffix(".tmp")
        temporary.write_bytes(raw.replace(term.encode(), b"Apply revised P."))
        temporary.replace(authority)
        if "Apply revised P." not in reader.build()[clean / "parent"].official_markdown:
            raise AssertionError("Atomic authoring edit did not reach the reader")
        if before != {p: p.read_bytes() for p in objects.rglob("*") if p.is_file()}:
            raise AssertionError("Sealed data changed during authoring")
        result = {"converted_compatibility": retained, "source_only_fixture": observed,
                  "independent_legacy_oracles": len(case.expected), "unchanged_sealed_objects": len(before)}
        if codex:
            result["codex_instruction_discovery"] = codex_discovery(clean)
        return result
    finally:
        case.doCleanups()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codex", action="store_true")
    print(json.dumps(trial(parser.parse_args().codex), indent=2))
