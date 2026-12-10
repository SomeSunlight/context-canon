"""I1 strict Node authority and legacy semantics through typed inputs."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from contextcanon.compiler import Compiler, discover_nodes
from contextcanon.model import NodeMetadata, Rule
from contextcanon.outputs import write_outputs
from contextcanon.package import artifact_files, compiled_package
from contextcanon.parser import ContextCanonError, parse_node
from contextcanon.snapshot_engine import LocalObjectStore, SnapshotError, restore
from contextcanon.snapshot_packages import PackageBinding, SnapshotPackageResolver, seal_package
from contextcanon.typed_nodes import NodeAuthority, TypedNodeError, convert_legacy
from contextcanon.typed_projection import MARKER, render_legacy_source

from tests.test_walking_skeleton import GATEWAY, FOUNDATION, DEVELOPMENT, CHANGES


def minimal():
    meta = NodeMetadata("node", "Name", "1")
    rule = Rule("R", "Title", "Apply this.", "Because.", "General", "node", "Name")
    return NodeAuthority(meta, (), (rule,), (), (), (), "", "", "", ())


class TypedNodeTests(unittest.TestCase):
    def test_yaml_roundtrip_and_strict_keys_types(self):
        node = minimal()
        encoded = node.encode()
        self.assertEqual(node, NodeAuthority.decode(encoded))
        for bad in (
            encoded + b"unknown: true\n",
            encoded + b"overview: duplicate\n",
            encoded.replace(b"version: '1'", b"version: 1"),
            encoded.replace(b"rules:\n", b"rules: &r\n") + b"extra: *r\n",
            encoded.replace(b"statement: Apply this.", b"statement: false"),
        ):
            self.assertNotEqual(encoded, bad)
            with self.assertRaises(ContextCanonError):
                NodeAuthority.decode(bad)

    def test_duplicate_and_foreign_identity_fail(self):
        node = minimal()
        with self.assertRaisesRegex(TypedNodeError, "Duplicate Rule"):
            replace(node, rules=node.rules * 2).encode()
        with self.assertRaisesRegex(TypedNodeError, "foreign origin"):
            replace(node, rules=(replace(node.rules[0], origin_node_id="wrong"),)).encode()

    def test_reuses_real_legacy_fixture_with_override_remove_and_resources(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            repo = base / "repo"
            repo.mkdir()
            (repo / ".git").mkdir()
            (repo / "docs").mkdir()
            (repo / "docs/authoring.md").write_bytes(b"# Authoring\n[Details](details.md)\n")
            (repo / "docs/details.md").write_bytes(b"# Details\n")
            (repo / "docs/architecture.md").write_bytes(b"# Architecture\n")
            provider = repo / "nodes/library/foundation"
            child = repo / "nodes/internal/development"
            provider.mkdir(parents=True)
            child.mkdir(parents=True)
            (repo / "CONTEXT.src.md").write_text(GATEWAY, encoding="utf-8")
            (provider / "CONTEXT.src.md").write_text(FOUNDATION, encoding="utf-8")
            (child / "CONTEXT.src.md").write_text(DEVELOPMENT + CHANGES, encoding="utf-8")
            roots = discover_nodes(repo)
            compiler = Compiler(repo)
            expected = {p: compiler.compile(p) for p in roots}
            for compiled in expected.values():
                write_outputs(compiled)
            # Retain exact historical parent package using the existing layout.
            from contextcanon.version_store import store_package, library_root
            parent = expected[provider]
            store_package(library_root(provider), compiled_package(parent),
                          artifact_files(parent), action="test fixture", node_root=provider)
            objects = base / "objects"
            objects.mkdir()
            store = LocalObjectStore(objects)
            authorities = {}
            for p in roots:
                result = convert_legacy(p, repo, store)
                self.assertEqual({"CONTEXT.src.md": (p / "CONTEXT.src.md").read_bytes()},
                                 restore(store, result.original))
                authorities[p] = NodeAuthority.decode(result.authority.encode())
            for p in roots:
                (p / "CONTEXT.src.md").unlink()

            with patch("contextcanon.compiler.parse_node", side_effect=AssertionError("legacy parse")):
                compiler = Compiler(repo, node_authorities=authorities)
                for p in roots:
                    self.assertEqual(artifact_files(expected[p]), artifact_files(compiler.compile(p)))
                self.assertEqual(["F-001"], [r.id for r in compiler.compile(child).inherited_rules])
                self.assertEqual("F-002", compiler.compile(child).removed_rules[0].rule_id)
                with self.assertRaisesRegex(ContextCanonError, "No typed Node authority"):
                    Compiler(repo, node_authorities={}).compile(repo)
                # An edit at the provider does not accept a change at the
                # consumer, even though the old generated Child manifest is gone.
                node = authorities[provider]
                authorities[provider] = replace(node, rules=(
                    replace(node.rules[0], statement="Changed provider."),
                    *node.rules[1:],
                ))
                (child / ".context/package.json").unlink()
                fresh = Compiler(repo, node_authorities=authorities)
                self.assertNotEqual(expected[provider].package_digest,
                                    fresh.compile(provider).package_digest)
                self.assertEqual(artifact_files(expected[child]), artifact_files(fresh.compile(child)))

    def test_generated_compatibility_view_and_unrepresentable_edit(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp).resolve()
            node = minimal()
            content = render_legacy_source(node)
            self.assertTrue(content.startswith(MARKER.encode()))
            (repo / "CONTEXT.src.md").write_bytes(content)
            with self.assertRaisesRegex(ContextCanonError, "legacy authoring/build is disabled"):
                parse_node(repo, repo)
            self.assertEqual(node.parsed(repo, repo), parse_node(repo, repo, inspect_projection=True))
            changed = replace(node, rules=(replace(node.rules[0], statement="Line one\nLine two"),))
            with self.assertRaisesRegex(TypedNodeError, "single-line"):
                render_legacy_source(changed)

    def test_snapshot_resolver_scope_and_corruption_fail_closed(self):
        from contextcanon.model import PackageDependency
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            repo = root / "repo"
            repo.mkdir()
            store_path = root / "sealed"
            store_path.mkdir()
            store = LocalObjectStore(store_path)
            authority = minimal()
            compiled = Compiler(repo, node_authorities={repo: authority}).compile(repo)
            package = compiled_package(compiled)
            binding = PackageBinding.of(package)
            dep = PackageDependency(binding.node_id, "Name", binding.version,
                                    binding.normalized_digest, binding.package_digest)
            files = artifact_files(compiled)
            revision = seal_package(store, files, binding)
            resolver = SnapshotPackageResolver(store, {(repo, binding): revision})
            self.assertEqual((package, files), resolver(repo, dep))
            with self.assertRaisesRegex(SnapshotError, "No sealed package revision"):
                resolver(root / "another-consumer", dep)
            with self.assertRaisesRegex(SnapshotError, "No sealed package revision"):
                resolver(repo, replace(dep, version="other"))
            manifest = store_path / "objects" / revision.sha256[:2] / revision.sha256[2:]
            manifest.write_bytes(b"corrupted")
            with self.assertRaises(SnapshotError):
                resolver(repo, dep)

    def test_no_implicit_fallback_even_with_legacy_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp).resolve()
            (repo / "CONTEXT.src.md").write_text(GATEWAY, encoding="utf-8")
            with self.assertRaisesRegex(ContextCanonError, "No typed Node authority"):
                Compiler(repo, node_authorities={}).compile(repo)


if __name__ == "__main__":
    unittest.main()
