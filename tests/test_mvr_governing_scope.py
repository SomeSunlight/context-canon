"""#131 characterization and a read-only example of an explicit code scope."""

from pathlib import Path
import tempfile
import unittest

from contextcanon.compiler import Compiler
from contextcanon.package import load_package
from contextcanon.version_store import install_version


class GoverningScopeTests(unittest.TestCase):
    def test_framework_governs_a_selected_compiler_scope_via_explicit_parent(self):
        repo = Path(__file__).resolve().parents[1]
        actual = Compiler(repo)
        gateway = actual.compile(repo)
        framework = actual.compile(repo / "nodes/internal/framework-development")
        self.assertEqual(gateway.semantic_parent_packages, [])
        self.assertTrue(any("Framework Development" in topic.title or "framework development" in topic.title.lower()
                            for topic in gateway.local_topics))
        self.assertEqual({p.metadata.name for p in framework.semantic_parent_packages},
                         {"ContextCanon Foundation", "Development Workflow"})
        # Disposable repository only. This compares rule sets; it does
        # not change the Gateway, move a Node, or install new project governance.
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        fixture = Path(temp.name).resolve()
        (fixture / ".git").mkdir()
        code = fixture / "src/contextcanon"
        code.mkdir(parents=True)
        install_version(code, framework.parsed.root, load_package(framework.parsed.root))
        source = (
            '# Compiler scope fixture — Local Context Source\n'
            '<!-- ctx:node id="mvr-131-compiler" name="Compiler scope fixture" version="1" -->\n'
            '\n## Context Imports\n\n'
            f'- [{framework.metadata.name}](../../nodes/internal/framework-development) — '
            f'`{framework.metadata.version}` — `relationship=parent`\n'
            f'  <!-- ctx:source id="{framework.metadata.id}" version="{framework.metadata.version}" '
            f'normalized-digest="{framework.normalized_digest}" package-digest="{framework.package_digest}" -->\n'
        )
        (code / "CONTEXT.src.md").write_text(source, encoding="utf-8")
        child = Compiler(fixture).compile(code)
        self.assertEqual({(r.origin_node_id, r.id) for r in child.inherited_rules},
                         {(r.origin_node_id, r.id) for r in framework.inherited_rules + framework.local_rules})
        self.assertEqual({r.id for r in child.inherited_rules} & {"CC-001", "CCW-001", "CCI-001"},
                         {"CC-001", "CCW-001", "CCI-001"})
