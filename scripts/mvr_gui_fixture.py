"""Build a disposable GUI workspace from the pinned public MVR corpus."""
import json
from pathlib import Path
import sys
import time

from contextcanon.compiler import discover_nodes
from contextcanon.snapshot_engine import LocalObjectStore
from contextcanon.typed_workspace import TypedWorkspace
from scripts.mvr_corpus import checkout_raw, verify
from scripts.mvr_corpus_ci import REGISTRY


def prepare(corpus: Path, root: Path):
    root.mkdir()
    workspaces = []
    start = time.monotonic()
    for case in json.loads(REGISTRY.read_text(encoding="utf-8"))["cases"]:
        name = case["id"]
        source = corpus / name
        verify(source, case["commit"])
        folder = root / name
        folder.mkdir()
        checkout = folder / "r"
        checkout_raw(source / "repository.git", checkout, case["commit"])
        control, store = folder / "c", folder / "s"
        control.mkdir()
        store.mkdir()
        paths = sorted(p.relative_to(checkout).as_posix() for p in discover_nodes(checkout))
        if paths != sorted(case["expected_node_paths"]):
            raise AssertionError("Frozen corpus Node paths differ")
        workspace = TypedWorkspace(checkout, control, LocalObjectStore(store), node_paths=paths)
        workspace.prepare()
        workspace.activate()
        if name=="operator-progress-candidate":
            from contextcanon import artifact_tracker
            compiled=workspace.build()
            provider=compiled[checkout/"nodes/library/development-workflow"]
            artifact_tracker.register(workspace,{"id":"CCW018-GIT-TRANSPORT","owner":"nodes/internal/framework-development",
                "source":{"kind":"rule","origin":provider.metadata.id,"rule":"CCW-018"},
                "dependent":"src/contextcanon/git_transport.py","relation":"implements","title":"Git transport progress review"},expected=None)
        if name in ("context-canon","operator-progress-candidate"):
            from contextcanon import work_records, issue_provider
            owner="nodes/internal/framework-development"
            spec={"id":"GH156" if name=="context-canon" else "GH-157","owner":owner,
                  "title":"Self-host ContextCanon design" if name=="context-canon" else "Operator progress review",
                  "goal":"Inspect real fixture","criteria":["Review exact evidence"],"priority":10,
                  "paths":["src/contextcanon"],"prerequisites":[],"links":[]}
            if name=="context-canon":
                a={"kind":"github","host":"github.com","repository":"SomeSunlight/context-canon","number":156}
                v=work_records.apply(workspace,{"op":"link-external","spec":spec,"provider":a},expected=None,actor="Fixture",rationale="Real historical Issue identity")
                from contextcanon.snapshot_engine import ObjectRef
                evidence=(Path(__file__).resolve().parents[1]/"tests/fixtures/issue156-observation.json").read_bytes()
                work_records.apply(workspace,{"op":"observe-external","id":"GH156","observation":issue_provider.normalize(a,evidence)},
                    expected=ObjectRef(**v["ledger_revision"]),actor="Fixture",rationale="Historical public projection",evidence=evidence)
            else:
                work_records.apply(workspace,{"op":"create","spec":spec},expected=None,actor="Fixture",rationale="Group actual CCW-018 review")
        workspaces.append({"scope":name,"repo":name+"/r","control":name+"/c",
                           "store":name+"/s","node_paths":paths})
        print(f"{name}: {len(paths)} real Nodes prepared", flush=True)
    manifest = root / "loaded.json"
    manifest.write_text(json.dumps({"schema":"contextcanon/loaded-workspaces/v1",
        "workspaces":workspaces,"unavailable":[{"scope":"offline-example",
            "availability":"unavailable","reason":"Explicit test coverage boundary; no remote queried"}]},
        indent=2),encoding="utf-8")
    print(f"Prepared {sum(len(w['node_paths']) for w in workspaces)} real Nodes in {time.monotonic()-start:.2f}s",flush=True)
    return manifest


if __name__ == "__main__":
    prepare(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
