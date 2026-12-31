"""I1 real-project typed authoring and compilation regression.

Independent oracle is installed and run first by CI. No oracle JSON is used
as authoring input. Conversion reads the actual pinned source/package bytes;
the compiler then runs with every live legacy source removed from the copy.
"""
from dataclasses import asdict, replace
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

from contextcanon.compiler import discover_nodes
from contextcanon.context_graph import observe_workspace, context_id
from contextcanon.application_api import ApplicationObservation
from contextcanon.dependency_core import ObjectId, OccurrenceId, Availability, Coverage
from contextcanon.outputs import expected_outputs, check_outputs
from contextcanon.package import compiled_package, export_digest
from contextcanon.parser import ContextCanonError, parse_node
from contextcanon.snapshot_engine import LocalObjectStore, ObjectRef, restore
from contextcanon.typed_nodes import NODE_FILE, NodeAuthority
from contextcanon.typed_workspace import TypedWorkspace

from scripts.mvr_corpus import canonical_bytes, checkout_raw, git, verify
from scripts.mvr_corpus_ci import REGISTRY


def sha(content):
    return hashlib.sha256(content).hexdigest()


def comparable(node):
    authored = asdict(node.parsed)
    del authored["root"]
    del authored["repo_root"]
    package = compiled_package(node)
    return {
        "authored": authored,
        "effective": asdict(package),
        "export_digest": export_digest(package),
        "outputs": {name: sha(content)
                    for name, content in sorted(expected_outputs(node).items())},
        "published_output_drift": sorted(check_outputs(node)),
    }


def compare(actual, expected, label):
    if canonical_bytes(actual) != canonical_bytes(expected):
        for key in sorted(set(actual) | set(expected)):
            if canonical_bytes(actual.get(key)) != canonical_bytes(expected.get(key)):
                if isinstance(actual.get(key), dict) and isinstance(expected.get(key), dict):
                    a, b = actual[key], expected[key]
                    differences = [field for field in sorted(set(a) | set(b))
                                   if canonical_bytes(a.get(field)) != canonical_bytes(b.get(field))]
                    print(f"{label}: different {key}: {differences}", flush=True)
                else:
                    print(f"{label}: different {key}", flush=True)
        raise AssertionError(f"{label}: typed compilation differs from independent oracle")


def prove_case(corpus, case, root):
    name = case["id"]
    source = corpus / name
    manifest = verify(source, case["commit"])
    report_bytes = (corpus / (name + ".oracle.json")).read_bytes()
    if sha(report_bytes) != case["expected_oracle_report_sha256"]:
        raise AssertionError("Independent oracle identity mismatch")
    oracle = json.loads(report_bytes)
    checkout = root / "checkout"
    checkout_raw(source / "repository.git", checkout, case["commit"])
    store_root = root / "sealed"
    store_root.mkdir()
    store = LocalObjectStore(store_root)
    roots = discover_nodes(checkout)
    actual_roots = [p.relative_to(checkout).as_posix() for p in roots]
    if sorted(actual_roots) != sorted(oracle["nodes"]):
        raise AssertionError("Legacy discovery differs from frozen oracle")
    control = root / "control"
    control.mkdir()
    paths = tuple(actual_roots)

    def open_workspace():
        return TypedWorkspace(checkout, control, LocalObjectStore(store_root),
                              node_paths=paths)

    workspace = open_workspace()
    receipt = workspace.prepare()
    # Preparation must not alter the checkout. Conversion receipts, including
    # all exact accepted binding registrations, survive a fresh workspace object.
    if git(checkout, "status", "--porcelain", "--untracked-files=all"):
        raise AssertionError("Preparation mutated original checkout")
    for entry in receipt.nodes:
        original = (checkout / entry.path / "CONTEXT.src.md").read_bytes()
        if restore(store, entry.original) != {"CONTEXT.src.md": original}:
            raise AssertionError("Cannot recover exact legacy source")
        if len(entry.warnings) > 1:
            print(f"{name}/{entry.path}: {entry.warnings}", flush=True)
    workspace = open_workspace()
    workspace.activate()

    # Verify compatibility source independently before removing it. It is a
    # projection, not a second authority.
    for entry in receipt.nodes:
        path = checkout / entry.path
        authority = NodeAuthority.decode((path / NODE_FILE).read_bytes())
        if parse_node(path, checkout, inspect_projection=True) != authority.parsed(path, checkout):
            raise AssertionError(f"Compatibility projection semantic mismatch: {entry.path}")
        (path / "CONTEXT.src.md").unlink()

    def build():
        return open_workspace().build()

    with (patch("contextcanon.compiler.parse_node", side_effect=AssertionError("legacy input read")),
          patch("contextcanon.compiler.accepted_package_path", side_effect=AssertionError("legacy package resolver read")),
          patch("contextcanon.compiler.load_package", side_effect=AssertionError("legacy compiler package read"))):
        first = build()
        second = build()
        for path in roots:
            rel = path.relative_to(checkout).as_posix()
            compare(comparable(first[path]), oracle["nodes"][rel], name + "/" + rel)
            compare(comparable(second[path]), oracle["nodes"][rel], name + "/" + rel + "/repeat")

        projection = observe_workspace(name, open_workspace())
        repeated = observe_workspace(name, open_workspace())
        app = ApplicationObservation((projection,))
        all_loaded = app.all_loaded()
        if (projection.coverage != repeated.coverage
                or app.nodes(all_loaded) != ApplicationObservation((repeated,)).nodes(all_loaded)):
            raise AssertionError("Context graph projection is not deterministic")
        if len(app.contexts(all_loaded)["nodes"]) != len(first):
            raise AssertionError("Loaded current Context scope differs from compiler scope")
        for path, node in first.items():
            current = next(o for o in projection.current if o.object == context_id(node.metadata.id))
            scope = app.current_context(current.address)
            rows = app.nodes(scope)["nodes"]
            def ids(role, kind):
                return {r["object"] for r in rows if r["role"] == role and r["kind"] == kind}
            def expected(kind, elements):
                return {ObjectId(kind, e.origin_node_id, e.id).address for e in elements}
            for role, kind, elements in (
                ("local", "rule", node.local_rules), ("local", "topic", node.local_topics),
                ("inherited", "rule", node.inherited_rules), ("inherited", "topic", node.inherited_topics)
            ):
                if ids(role, kind) != expected(kind, elements):
                    raise AssertionError(f"Graph lost {role} {kind} identities: {node.metadata.id}")
            if any(r["owner_occurrence"] != current.address for r in rows
                   if r["address"] != current.address):
                raise AssertionError("Current Context contains a foreign occurrence")
            # On-demand consumption is a separate projection, not a second
            # compiler. Compare complete resolved payloads to actual compiler
            # results, including modifications and informational References.
            effective = app.effective_context(scope,current.address)["effective"]
            def compare_elements(rows, elements, label):
                actual = sorted((r["detail"] for r in rows),
                                key=lambda d: (d["origin_node_id"], d["id"]))
                expected_rows = sorted((asdict(e) for e in elements),
                                       key=lambda d: (d["origin_node_id"], d["id"]))
                if canonical_bytes(actual) != canonical_bytes(expected_rows):
                    raise AssertionError(f"Effective {label} differs from compiler: {node.metadata.id}")
            compare_elements(effective["rules"], (*node.inherited_rules,*node.local_rules),"Rules")
            compare_elements(effective["topics"], (*node.inherited_topics,*node.local_topics),"Topics")
            refs = {r["package"]["node"]["id"]: r for r in effective["references"]}
            expected_refs = {p.metadata.id:p for ref,p in zip(node.parsed.sources,node.source_packages)
                             if ref.relationship=="reference"}
            if refs.keys() != expected_refs.keys():
                raise AssertionError("Effective view lost or added informational References")
            for key, package in expected_refs.items():
                compare_elements(refs[key]["topics"], package.topics,"Reference Topics")
            for topic in (*effective["topics"], *(t for ref in effective["references"] for t in ref["topics"])):
                declarations = [{k:v for k,v in link["declaration"].items() if k!="index"}
                                for link in topic["targets"]]
                if canonical_bytes(declarations) != canonical_bytes(topic["detail"]["targets"]):
                    raise AssertionError("Effective Topic target order or declaration differs")
            if app.document_bytes(scope,current.address) != node.official_markdown.encode("utf-8"):
                raise AssertionError("Exact on-demand legacy export differs from compiler bytes")
            actual = app.edges(scope, kinds=frozenset(("parent", "reference")))["edges"]
            if len(actual) != len(node.parent_packages) + len(node.source_packages):
                raise AssertionError("Graph lost exact direct import edges")
            for e in actual:
                target = app.detail(scope, e["target"])["detail"]
                if e["binding"]["target_revision"] != OccurrenceId.parse(e["target"]).revision:
                    raise AssertionError("Graph edge lost exact accepted binding")
                matching = [p for p in (*node.parent_packages, *node.source_packages)
                            if p.metadata.id == target["node"]["id"]]
                if len(matching) != 1 or matching[0].package_digest != target["package_digest"]:
                    raise AssertionError("Accepted graph occurrence differs from compiled package")
        print(f"{name}: {len(projection.vertices)} graph occurrences, {len(projection.edges)} edges, exact scoped identity, effective on-demand knowledge, Topic order and binding coverage verified", flush=True)

        editable = next(path for path in roots if first[path].local_rules)
        rel = editable.relative_to(checkout).as_posix()
        authority_file = editable / NODE_FILE
        baseline = authority_file.read_bytes()
        before = ObjectRef.of(baseline)
        node = NodeAuthority.decode(baseline)
        rule = node.rules[0]
        changed = replace(rule, statement=rule.statement + " I1 test edit.")
        edited = replace(node, rules=(changed, *node.rules[1:]))
        edit = open_workspace().edit(rel, expected=before, content=edited.encode())
        new = build()[editable]
        if new.local_rules[0] != changed or new.normalized_digest == first[editable].normalized_digest:
            raise AssertionError("Revision-checked edit had no independent compiler effect")
        if new.metadata.id != first[editable].metadata.id:
            raise AssertionError("Edit changed Node identity")
        try:
            open_workspace().edit(rel, expected=before, content=baseline)
        except ContextCanonError:
            pass
        else:
            raise AssertionError("Stale revision did not fail closed")

        # Ordinary direct YAML edits enter through the same fresh load.
        direct_rule = replace(changed, statement=changed.statement + " Direct file edit.")
        direct = replace(edited, rules=(direct_rule, *edited.rules[1:])).encode()
        authority_file.write_bytes(direct)
        if build()[editable].local_rules[0] != direct_rule:
            raise AssertionError("Direct edit did not converge")
        open_workspace().restore_edit(rel, expected=ObjectRef.of(direct), revision=edit.previous)
        if authority_file.read_bytes() != baseline:
            raise AssertionError("Typed edit rollback is not byte-exact")
        for path, compiled in build().items():
            rel = path.relative_to(checkout).as_posix()
            compare(comparable(compiled), oracle["nodes"][rel], name + "/" + rel + "/rollback")

        authority_file.write_bytes(b"schema: wrong\n")
        try:
            build()
        except ContextCanonError:
            pass
        else:
            raise AssertionError("Invalid typed source did not fail closed")
        authority_file.write_bytes(baseline)

    for entry in receipt.nodes:
        (checkout / entry.path / "CONTEXT.src.md").write_bytes(b"deliberately invalid legacy projection\n")
    for path, compiled in build().items():
        rel = path.relative_to(checkout).as_posix()
        compare(comparable(compiled), oracle["nodes"][rel], name + "/" + rel + "/ignored-projection")

    # Recovery refuses unknown projection edits. Restore the exact projection
    # explicitly before rolling back the activation using the durable receipt.
    try:
        open_workspace().rollback_activation()
    except ContextCanonError:
        pass
    else:
        raise AssertionError("Rollback overwrote unknown projection bytes")
    for entry in receipt.nodes:
        (checkout / entry.path / "CONTEXT.src.md").write_bytes(store.read(entry.projection))
    open_workspace().rollback_activation()
    if git(checkout, "status", "--porcelain", "--untracked-files=all"):
        raise AssertionError("Disposable conversion rollback left Git changes")
    for entry in manifest["entries"]:
        if (checkout / entry["path"]).read_bytes() != git(
            source / "repository.git", "cat-file", "blob", entry["oid"]
        ):
            raise AssertionError("Disposable rollback changed committed bytes")
    verify(source, case["commit"])
    print(f"{name}: {len(roots)} typed Nodes, durable receipt/reopen, sealed bindings, exact oracle comparison, revision-checked/direct edits and rollback verified",
          flush=True)
    return projection


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: python -m scripts.mvr_typed_parity CORPUS_DIRECTORY")
    corpus = Path(sys.argv[1]).resolve()
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    projections = []
    for case in registry["cases"]:
        with tempfile.TemporaryDirectory(prefix="mvr-typed-") as temp:
            projections.append(prove_case(corpus, case, Path(temp)))
    app = ApplicationObservation(projections, unavailable=(Coverage("unavailable-sample", Availability.UNKNOWN, reason="deliberately not loaded"),))
    scope = app.all_loaded()
    if len(app.contexts(scope)["nodes"]) != 25:
        raise AssertionError("All loaded Context scope lost real Nodes")
    for current in projections[0].current:
        matches = app.lookup(scope, current.object.address)
        if matches["status"] != "ambiguous":
            raise AssertionError("Real baseline/candidate identity occurrence was collapsed")
        if len(app.contexts(app.current_context(current.address))["nodes"]) != 1:
            raise AssertionError("Exact Current Context failed across real scopes")
    print("All loaded: 25 real current Contexts, independent baseline/candidate occurrences and explicit unknown coverage verified", flush=True)


if __name__ == "__main__":
    main()
