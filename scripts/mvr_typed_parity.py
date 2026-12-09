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
        if parse_node(path, checkout) != authority.parsed(path, checkout):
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


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: python -m scripts.mvr_typed_parity CORPUS_DIRECTORY")
    corpus = Path(sys.argv[1]).resolve()
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    for case in registry["cases"]:
        with tempfile.TemporaryDirectory(prefix="mvr-typed-") as temp:
            prove_case(corpus, case, Path(temp))


if __name__ == "__main__":
    main()
