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

from contextcanon.compiler import Compiler, discover_nodes
from contextcanon.outputs import expected_outputs, check_outputs
from contextcanon.package import compiled_package, export_digest
from contextcanon.parser import ContextCanonError, parse_node
from contextcanon.snapshot_engine import LocalObjectStore, restore
from contextcanon.snapshot_packages import PackageBinding, SnapshotPackageResolver, seal_package_directory
from contextcanon.version_store import accepted_package_path
from contextcanon.typed_nodes import NODE_FILE, NodeAuthority, convert_legacy
from contextcanon.typed_projection import render_legacy_source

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
    conversions = {}
    for path in roots:
        original = (path / "CONTEXT.src.md").read_bytes()
        converted = convert_legacy(path, checkout, store)
        second = convert_legacy(path, checkout, store)
        if converted != second:
            raise AssertionError("Conversion not deterministic")
        if restore(store, converted.original) != {"CONTEXT.src.md": original}:
            raise AssertionError("Cannot recover exact legacy source")
        authority = path / NODE_FILE
        if authority.exists():
            raise AssertionError("Typed authoring destination already exists")
        with authority.open("xb") as f:
            f.write(converted.authority.encode())
        conversions[path] = converted
        if len(converted.warnings) > 1:
            print(f"{name}/{path.relative_to(checkout)}: {converted.warnings}", flush=True)

    # Seal each exact consumer binding from the verified existing carrier.
    # Unpinned local imports use their explicit recovered acceptance identity;
    # a currently published provider may supply those exact bytes if retained
    # central storage does not yet contain them. No substitution is allowed.
    revisions = {}
    for path, converted in conversions.items():
        authority = converted.authority
        sources = (*authority.parents, *(ref for ref in authority.sources if ref.is_pinned),
                   *authority.accepted_local)
        for dep in sources:
            binding = PackageBinding(dep.id, dep.version, dep.normalized_digest, dep.package_digest)
            carrier = accepted_package_path(path, dep)
            if not carrier.exists():
                ref = next((r for r in authority.sources if r.id == dep.id and not r.is_pinned), None)
                if ref is None:
                    raise AssertionError(f"Missing pinned package {dep.id}")
                carrier = (path / ref.locator).resolve()
                if carrier.name == "CONTEXT.md":
                    carrier = carrier.parent
                if not carrier.is_relative_to(checkout):
                    raise AssertionError("Provider escapes fixture")
            revisions[path, binding] = seal_package_directory(store, carrier, binding)
    resolver = SnapshotPackageResolver(store, revisions)

    # Explicitly activate only inside this disposable test copy. No dual input.
    for path in roots:
        (path / "CONTEXT.src.md").unlink()

    def load():
        return {path: NodeAuthority.decode((path / NODE_FILE).read_bytes())
                for path in roots}

    def build():
        authorities = load()
        compiler = Compiler(checkout, node_authorities=authorities, package_resolver=resolver)
        return {path: compiler.compile(path) for path in roots}

    # The parser must not be called as an implicit typed-mode fallback.
    with (patch("contextcanon.compiler.parse_node", side_effect=AssertionError("legacy input read")),
          patch("contextcanon.compiler.accepted_package_path", side_effect=AssertionError("legacy package resolver read")),
          patch("contextcanon.compiler.load_package", side_effect=AssertionError("legacy compiler package read"))):
        first = build()
        second = build()
        for path in roots:
            rel = path.relative_to(checkout).as_posix()
            compare(comparable(first[path]), oracle["nodes"][rel], name + "/" + rel)
            compare(comparable(second[path]), oracle["nodes"][rel], name + "/" + rel + "/repeat")

        # Direct human YAML edit to a real Rule. The compiler must consume
        # the new wording and preserve identity with all old Markdown absent.
        editable = next(path for path in roots if first[path].local_rules)
        authority_file = editable / NODE_FILE
        baseline = authority_file.read_bytes()
        node = NodeAuthority.decode(baseline)
        rule = node.rules[0]
        changed = replace(rule, statement=rule.statement + " I1 test edit.")
        edited = replace(node, rules=(changed, *node.rules[1:]))
        authority_file.write_bytes(edited.encode())
        new = build()[editable]
        if new.local_rules[0] != changed or new.normalized_digest == first[editable].normalized_digest:
            raise AssertionError("Direct typed edit had no independent compiler effect")
        if new.metadata.id != first[editable].metadata.id:
            raise AssertionError("Direct typed edit changed Node identity")

        # Restore exact pre-edit YAML and verify the complete graph again.
        authority_file.write_bytes(baseline)
        for path, compiled in build().items():
            rel = path.relative_to(checkout).as_posix()
            compare(comparable(compiled), oracle["nodes"][rel], name + "/" + rel + "/rollback")

        # Invalid authority must never fall back to a legacy source.
        authority_file.write_bytes(b"schema: wrong\n")
        try:
            build()
        except ContextCanonError:
            pass
        else:
            raise AssertionError("Invalid typed source did not fail closed")
        authority_file.write_bytes(baseline)

    # Compatibility is a derived read-only view, not a backup template.
    # Check its legacy semantic representation separately, then verify it is
    # ignored by the typed compiler even when present and deliberately invalid.
    for path, converted in conversions.items():
        projection = path / "CONTEXT.src.md"
        projection.write_bytes(render_legacy_source(converted.authority))
        if parse_node(path, checkout) != converted.authority.parsed(path, checkout):
            raise AssertionError(f"Compatibility projection semantic mismatch: {path.relative_to(checkout)}")
        projection.write_bytes(b"deliberately invalid legacy projection\n")
    for path, compiled in build().items():
        rel = path.relative_to(checkout).as_posix()
        compare(comparable(compiled), oracle["nodes"][rel], name + "/" + rel + "/ignored-projection")

    # Restore original source bytes in the disposable checkout only, then
    # remove our created typed files. Verify Git cleanliness and exact tree.
    for path, converted in conversions.items():
        (path / "CONTEXT.src.md").write_bytes(restore(store, converted.original)["CONTEXT.src.md"])
        (path / NODE_FILE).unlink()
    if git(checkout, "status", "--porcelain", "--untracked-files=all"):
        raise AssertionError("Disposable conversion rollback left Git changes")
    for entry in manifest["entries"]:
        if (checkout / entry["path"]).read_bytes() != git(
            source / "repository.git", "cat-file", "blob", entry["oid"]
        ):
            raise AssertionError("Disposable rollback changed committed bytes")
    verify(source, case["commit"])
    print(f"{name}: {len(roots)} typed Nodes, sealed bindings, compatibility projection, exact oracle comparison, direct edit and rollback verified",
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
