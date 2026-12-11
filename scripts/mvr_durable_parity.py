"""Reconstruct all frozen public typed cases from a user-committed Git checkpoint.

Only disposable clones are edited or committed. Independent frozen inputs and
legacy oracle are unchanged; raw clone preserves exact authored Git blob bytes.
The normal autocrlf branch test runs separately on Linux and Windows.
"""
import contextlib
from dataclasses import replace
import io
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

from contextcanon.compiler import discover_nodes
from contextcanon.domain_commands import DomainCommands
from contextcanon.durable_workspace import checkpoint, restore_checkpoint, DIRECTORY
from contextcanon.package import artifact_files
from contextcanon.snapshot_engine import LocalObjectStore, ObjectRef
from contextcanon.typed_nodes import NODE_FILE, NodeAuthority
from contextcanon.typed_workspace import TypedWorkspace
from contextcanon.versioning import minimum_patch_bump
from scripts.mvr_corpus import checkout_raw, git, verify
from scripts.mvr_corpus_ci import REGISTRY


def packages(w):
    return {p.relative_to(w.repo).as_posix(): artifact_files(c) for p, c in w.build().items()}


def prove(corpus, case, root):
    name = case["id"]
    original = corpus / name
    verify(original, case["commit"])
    repo = root / "r"
    checkout_raw(original / "repository.git", repo, case["commit"])
    control, store = root / "c", root / "s"
    control.mkdir()
    store.mkdir()
    paths = [p.relative_to(repo).as_posix() for p in discover_nodes(repo)]
    w = TypedWorkspace(repo, control, LocalObjectStore(store), node_paths=paths)
    w.prepare()
    w.activate()
    before = packages(w)
    if name == "operator-progress-candidate":
        provider, consumer = "nodes/library/development-workflow", "nodes/internal/framework-development"
        raw = (repo / provider / NODE_FILE).read_bytes()
        version = minimum_patch_bump(NodeAuthority.decode(raw).metadata.version)
        api = DomainCommands(w)
        api.set_version(provider, expected=ObjectRef.of(raw), version=version)
        review = api.review(consumer, provider, expected=ObjectRef.of((repo / consumer / NODE_FILE).read_bytes()))
        api.accept(ObjectRef(**review["review"]), actor="Disposable fixture", rationale="Explicit #158 restore test")
        assert any(r.id == "CCW-018" for r in w.build()[repo / consumer].inherited_rules)
        assert before[consumer] != packages(w)[consumer]
    expected = packages(w)
    result = checkpoint(w)
    assert result == checkpoint(w, expected=ObjectRef(**result["revision"]))
    git(repo, "-c", "core.autocrlf=false", "add", "-A")
    # Explicitly include only the selected durable project-owned root; no
    # silent product override of user Git ignore rules.
    git(repo, "-c", "core.autocrlf=false", "add", "-f", DIRECTORY)
    git(repo, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
        "commit", "-qm", "Disposable durable checkpoint")
    commit = git(repo, "rev-parse", "HEAD").decode().strip()
    clone = root / "clone"
    checkout_raw(repo, clone, commit)
    git(clone, "remote", "remove", "origin")
    control.rename(root / "control-offline")
    store.rename(root / "store-offline")
    repo.rename(root / "repo-offline")
    recovered = restore_checkpoint(clone, root / "runtime")
    restored = TypedWorkspace(clone, Path(recovered["control"]), LocalObjectStore(Path(recovered["store"])),
                              node_paths=recovered["node_paths"])
    assert packages(restored) == expected, name
    # Prove the manifest-free public CLI against the same shared observed
    # preview on a real clone, without consulting the original runtime.
    from contextcanon.application_api import ApplicationObservation
    from contextcanon.cli import main as cli_main
    app = ApplicationObservation.load({"project": restored})
    node = app.contexts(app.all_loaded())["nodes"][0]
    expected_preview = app.context_preview_bytes(app.current_context(node["address"]), node["address"])
    output, errors = io.StringIO(), io.StringIO()
    with patch("sys.stdout", output), contextlib.redirect_stderr(errors):
        status = cli_main(["context", "--repo", str(clone), "--node", node["locator"]])
    assert status == 0, errors.getvalue()
    assert output.getvalue().encode("utf-8") == expected_preview, name
    print(f"{name}: manifest-free checkpoint CLI equals shared preview", flush=True)
    assert not git(clone, "status", "--porcelain", "--untracked-files=all")
    from contextcanon.typed_layout import projection_layout
    from contextcanon.typed_retained_layout import retained_layout
    from contextcanon.typed_nodes import TypedNodeError
    if name == "operator-progress-candidate":
        try:
            projection_layout(restored, "on-demand")
        except TypedNodeError as exc:
            assert "Unrecognized projection bytes" in str(exc), str(exc)
        else:
            raise AssertionError("Expected refusal of the unpublished candidate's divergent outputs")
        assert not git(clone, "status", "--porcelain", "--untracked-files=all")
    else:
        def layout(workspace, operation, mode):
            review = operation(workspace, mode)
            operation(workspace, mode, expected=review["revision"])
            assert not operation(workspace, mode)["changes"]
            return len(review["changes"])

        projections = layout(restored, projection_layout, "on-demand")
        carriers = layout(restored, retained_layout, "compact")
        assert packages(restored) == expected, name
        git(clone, "-c", "core.autocrlf=false", "add", "-A")
        git(clone, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "commit", "-qm", "Disposable source-only project")
        clean = root / "clean"
        checkout_raw(clone, clean, git(clone, "rev-parse", "HEAD").decode().strip())
        git(clean, "remote", "remove", "origin")
        compact = restore_checkpoint(clean, root / "clean-runtime")
        reader = TypedWorkspace(clean, Path(compact["control"]), LocalObjectStore(Path(compact["store"])),
                                node_paths=paths)
        assert packages(reader) == expected, name
        layout(reader, retained_layout, "expanded")
        layout(reader, projection_layout, "compatibility")
        reader.rollback_activation()
        from contextcanon.compiler import Compiler
        for path in paths:
            assert artifact_files(Compiler(clean).compile(clean / path)) == expected[path], (name, path)
        print(f"{name}: {projections} generated paths, {carriers} historical package files; "
              "source-only Git restore, expansion and pristine legacy rollback passed", flush=True)
    verify(original, case["commit"])
    print(f"{name}: {len(paths)} Nodes, {result['objects']} exact reachable objects, "
          f"{result['payload_bytes']} raw / {result['envelope_bytes']} encoded bytes; "
          "fresh offline Git restoration and exact package bytes pass", flush=True)


def main():
    corpus = Path(sys.argv[1]).resolve()
    for case in json.loads(REGISTRY.read_text(encoding="utf-8"))["cases"]:
        with tempfile.TemporaryDirectory(prefix="mvr-durable-") as tmp:
            prove(corpus, case, Path(tmp))


if __name__ == "__main__":
    main()
