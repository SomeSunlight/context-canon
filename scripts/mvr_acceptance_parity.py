"""Exercise a real unpublished #158 adoption, entirely in a disposable copy.

The exact frozen candidate and its expected drift have already been qualified
by the independent legacy oracle. Here we advance only the disposable provider
version, explicitly review one existing consumer, and test exact adoption.
No repository, published package or PR is modified by this scenario.
"""
from dataclasses import replace
import json
from pathlib import Path
import sys
import tempfile

from contextcanon.compiler import discover_nodes
from contextcanon.domain_commands import DomainCommands
from contextcanon.package import artifact_files
from contextcanon.snapshot_engine import LocalObjectStore, ObjectRef
from contextcanon.typed_nodes import NODE_FILE, NodeAuthority
from contextcanon.typed_workspace import TypedWorkspace
from contextcanon.versioning import minimum_patch_bump
from contextcanon.context_graph import context_id, observe_workspace
from contextcanon.application_api import ApplicationObservation
from contextcanon.reconciliation import reconcile
from contextcanon import artifact_tracker as tracker
from contextcanon import import_findings as findings

from scripts.mvr_corpus import checkout_raw, git, verify
from scripts.mvr_corpus_ci import REGISTRY

PROVIDER = "nodes/library/development-workflow"
CONSUMER = "nodes/internal/framework-development"
RULE = "CCW-018"
TOPIC = "CCW-TOPIC-OPERATOR-PROGRESS"
RESOURCE = "RESOURCE-CCW-OPERATOR-PROGRESS"


def prove(corpus, case, root):
    original = corpus / case["id"]
    manifest = verify(original, case["commit"])
    checkout = root / "checkout"
    checkout_raw(original / "repository.git", checkout, case["commit"])
    store, control = root / "sealed", root / "control"
    store.mkdir()
    control.mkdir()
    paths = tuple(p.relative_to(checkout).as_posix() for p in discover_nodes(checkout))

    def open_workspace():
        return TypedWorkspace(checkout, control, LocalObjectStore(store), node_paths=paths)

    w = open_workspace()
    w.prepare()
    w.activate()
    before = w.build()
    provider, consumer = checkout / PROVIDER, checkout / CONSUMER
    assert any(r.id == RULE for r in before[provider].local_rules)
    assert all(r.id != RULE for r in before[consumer].inherited_rules)
    assert any(t.id == TOPIC for t in before[provider].local_topics)
    authority_file = provider / NODE_FILE
    raw = authority_file.read_bytes()
    node = NodeAuthority.decode(raw)
    new_version = minimum_patch_bump(node.metadata.version)
    assert new_version is not None
    api = DomainCommands(w)
    api.set_version(PROVIDER, expected=ObjectRef.of(raw), version=new_version)
    available = w.build()
    observation = reconcile({"candidate-fixture": w})
    finding = next(row for row in observation["imports"] if row["consumer"]["path"] == CONSUMER
                   and row["provider_id"] == available[provider].metadata.id)
    assert finding["state"] == "review-required" and not finding["version_conflict"]
    assert any(change["kind"] == "rule" and change["id"] == RULE for change in finding["changes"])
    assert finding["implementation"] == "not-assessed"
    assert reconcile({"candidate-fixture": w}) == observation
    # Explicitly register actual project files against the consumer's effective
    # Rule. It is not yet accepted, and a candidate is not a requirement.
    tracked = tracker.register(w, {"id":"CCW018-GIT-TRANSPORT", "owner":CONSUMER,
        "source":{"kind":"rule","origin":available[provider].metadata.id,"rule":RULE},
        "dependent":"src/contextcanon/git_transport.py", "relation":"implements",
        "title":"Review progress of potentially slow Git transport"}, expected=None)
    assert tracked["tracks"][0]["status"] == "endpoint-absent"
    recorded = findings.refresh({"candidate-fixture":w},"candidate-fixture",expected=None)
    item = next(i for i in recorded["findings"] if i["id"]==finding["finding_id"])
    current = next(r for r in recorded["current"] if r["finding_id"]==item["id"])
    planned = findings.decide({"candidate-fixture":w},"candidate-fixture",item["id"],
        expected=ObjectRef(**recorded["ledger_revision"]),observation=current["observation"],
        disposition="plan-review",actor="Disposable fixture",rationale="Review candidate and affected implementation separately",group="GH-157")
    assert next(i for i in planned["findings"] if i["id"]==item["id"])["state"]=="pending"
    for p in before:
        if p != provider:
            assert artifact_files(before[p]) == artifact_files(available[p]), "Provider edit silently propagated"

    consumer_raw = (consumer / NODE_FILE).read_bytes()
    review = api.review(CONSUMER, PROVIDER, expected=ObjectRef.of(consumer_raw))
    assert review["status"] == "reviewed-not-accepted"
    assert (consumer / NODE_FILE).read_bytes() == consumer_raw
    assert review["candidate"]["package_digest"] == available[provider].package_digest
    entries = review["effect"]["entries"]
    assert any(e["category"] == "rule" and e["change"] == "added"
               and e["after"]["id"] == RULE for e in entries), entries
    assert any(e["category"] == "topic" and e["change"] == "added"
               and e["after"]["id"] == TOPIC for e in entries), entries
    # Read-only preview and acceptance work from sealed evidence; no publish.
    decision = DomainCommands(open_workspace()).accept(
        ObjectRef(**review["review"]), actor="automated disposable fixture owner",
        rationale="Explicit isolated #158 adoption regression only")
    assert decision["status"] == "accepted"
    fresh = open_workspace()
    after = fresh.build()
    observed_after = reconcile({"candidate-fixture": fresh})
    accepted_row = next(row for row in observed_after["imports"] if row["consumer"]["path"] == CONSUMER
                        and row["provider_id"] == after[provider].metadata.id)
    assert accepted_row["state"] == "exact" and accepted_row["implementation"] == "not-assessed"
    after_findings = findings.refresh({"candidate-fixture":fresh},"candidate-fixture",expected=ObjectRef(**planned["ledger_revision"]))
    history=next(i for i in after_findings["findings"] if i["id"]==item["id"])
    assert history["state"]=="accepted-exact" and history["group"]=="GH-157" and history["implementation"]=="not-assessed"
    assert any(r.id == RULE for r in after[consumer].inherited_rules)
    track = tracker.observe(fresh)
    row = track["tracks"][0]
    assert row["status"] == "not-assessed" and row["confirmed"] is None
    assert row["current"]["dependent"] == tracked["tracks"][0]["current"]["dependent"]
    track = tracker.refresh(fresh, expected=ObjectRef(**track["ledger_revision"]))
    # Record an explicit bounded audit finding for the real frozen code, not a
    # claim of runtime verification. Quiet blocking Git clone is present in
    # this exact file; the user-facing caller/progress contract needs review.
    proof = (checkout / "src/contextcanon/git_transport.py").read_bytes()
    assert b'"clone", "--quiet"' in proof and b'subprocess.run(' in proof
    assessment = tracker.assess(fresh,"CCW018-GIT-TRANSPORT",
        expected=ObjectRef(**track["ledger_revision"]),finding=row["finding"],
        disposition="needs-change",actor="Disposable audit fixture",
        rationale="Blocking quiet clone in the exact transport file; assess/add end-to-end operator progress where required. Not a runtime compliance proof.",
        evidence_path="src/contextcanon/git_transport.py",evidence_revision=ObjectRef.of(proof))
    assert assessment["tracks"][0]["status"] == "needs-change"
    assert assessment["tracks"][0]["confirmed"] is None
    assert tracker.observe(open_workspace()) == assessment
    topic = next(t for t in after[consumer].inherited_topics if t.id == TOPIC)
    target = next(t for t in topic.targets if t.resource_id == RESOURCE)
    expected_resource = (provider / "docs/operator-progress.md").read_bytes()
    assert after[consumer].resources[target.locator] == expected_resource
    for p in after:
        if p != consumer:
            assert artifact_files(after[p]) == artifact_files(available[p]), "Acceptance changed another Node"
    projection = observe_workspace("candidate-fixture", fresh)
    app = ApplicationObservation((projection,))
    current = next(o for o in projection.current
                   if o.object == context_id(after[consumer].metadata.id))
    scope = app.current_context(current.address)
    rows = app.lookup(scope, RULE)["nodes"]
    assert {"inherited", "accepted-parent"} <= {r["role"] for r in rows}
    # All tracked files except the explicitly generated legacy compatibility
    # views still have original Git blob bytes. No generated official output
    # or provider package has been published.
    for entry in manifest["entries"]:
        rel = entry["path"]
        if rel in {str(Path(p) / "CONTEXT.src.md").replace("\\", "/") for p in paths}:
            continue
        assert (checkout / rel).read_bytes() == git(
            original / "repository.git", "cat-file", "blob", entry["oid"]), rel
    verify(original, case["commit"])
    print("#158 isolated adoption: exact review/decision, CCW-018, Topic and Resource bytes, "
          "consumer-only change, fresh reopen and unchanged published artifacts verified", flush=True)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: python -m scripts.mvr_acceptance_parity CORPUS_DIRECTORY")
    corpus = Path(sys.argv[1]).resolve()
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    case = next(c for c in registry["cases"] if c["id"] == "operator-progress-candidate")
    with tempfile.TemporaryDirectory(prefix="mvr-acceptance-") as temp:
        prove(corpus, case, Path(temp))


if __name__ == "__main__":
    main()
