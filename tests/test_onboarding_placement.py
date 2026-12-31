from __future__ import annotations

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from contextcanon.cli import main
from contextcanon.compiler import Compiler
from contextcanon.onboarding import prepare_onboarding_evidence
from contextcanon.onboarding_placement import (
    LEGACY_PLACEMENT_PROPOSAL_SCHEMA,
    PLACEMENT_PROPOSAL_SCHEMA,
    _nonblank_line_numbers,
    load_onboarding_placement_proposal,
    render_placement_review,
)
from contextcanon.onboarding_placement_instruction import build_onboarding_placement_instruction
from contextcanon.onboarding_structure import STRUCTURE_PROPOSAL_SCHEMA, create_or_load_structure_markdown, load_structure_markdown, load_onboarding_structure_proposal
from contextcanon.onboarding_workspace import open_onboarding_workspace
from contextcanon.outputs import write_outputs
from contextcanon.package import load_package
from contextcanon.parser import ContextCanonError


class OnboardingPlacementTests(unittest.TestCase):
    def make_case(self, *, initialize=None):
        repo = Path(tempfile.mkdtemp())
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        if initialize is not None:
            initialize(repo)
        (repo / "README.md").write_text(
            "# AI Workstation\n"
            "The repository is the installation specification.\n"
            "Running containers and manually modified hosts are not treated as the source of truth.\n"
            "Goose changes are developed through reviewed pull requests.\n",
            encoding="utf-8",
        )
        (repo / "docs").mkdir()
        (repo / "docs" / "architecture.md").write_text(
            "# Architecture\nThe repository is the installation specification.\n",
            encoding="utf-8",
        )
        prepared = prepare_onboarding_evidence(repo)
        readme = next(item for item in prepared.included if item.path == "README.md")
        architecture = next(item for item in prepared.included if item.path == "docs/architecture.md")
        workspace = open_onboarding_workspace(prepared.snapshot_root, create=True)

        structure_raw = {
            "schema": STRUCTURE_PROPOSAL_SCHEMA,
            "evidence_digest": prepared.evidence_digest,
            "nodes": [
                {
                    "key": "N-001",
                    "name": "AI Workstation",
                    "parent_key": None,
                    "suggested_path": ".",
                    "lifecycle": "current",
                    "purpose": "Root project context.",
                    "rationale": "One project root.",
                    "confidence": "high",
                    "evidence": [{"path": "README.md", "sha256": readme.sha256, "start_line": 1, "end_line": 4}],
                },
                {
                    "key": "N-002",
                    "name": "Goose",
                    "parent_key": "N-001",
                    "suggested_path": "compose/goose",
                    "lifecycle": "current",
                    "purpose": "Goose-specific work.",
                    "rationale": "Goose has its own work area.",
                    "confidence": "high",
                    "evidence": [{"path": "README.md", "sha256": readme.sha256, "start_line": 4, "end_line": 4}],
                },
            ],
            "knowledge_bodies": [],
            "source_reuses": [],
        }
        workspace.structure_proposal_path.write_text(json.dumps(structure_raw, indent=2), encoding="utf-8")
        create_or_load_structure_markdown(prepared.snapshot_root, workspace.structure_proposal_path, workspace.structure_path)

        source_root = repo / "catalog-workflow"
        source_root.mkdir()
        (source_root / "CONTEXT.src.md").write_text(
            "# Development Workflow — Local Context Source\n"
            '<!-- ctx:node id="c4c94726-3cc7-4df6-b779-72bbf9c06f40" name="Development Workflow" version="0.2.0-draft" -->\n\n'
            "## Rules\n\n"
            "### Review\n"
            "- **Review before merge:** Keep coherent changes under human review before merge.\n"
            "  Why: Automation does not decide product acceptance.\n"
            '  <!-- ctx:rule id="CCW-006" -->\n',
            encoding="utf-8",
        )
        write_outputs(Compiler(repo).compile(source_root))
        package = load_package(source_root)
        return repo, prepared, workspace, readme, architecture, source_root, package

    def placement_dict(self, prepared, workspace, readme, architecture, package):
        structure_proposal = load_onboarding_structure_proposal(workspace.structure_proposal_path, prepared.snapshot_root)
        structure = load_structure_markdown(workspace.structure_path, structure_proposal)
        return {
            "schema": LEGACY_PLACEMENT_PROPOSAL_SCHEMA,
            "evidence_digest": prepared.evidence_digest,
            "structure_digest": structure.structure_digest,
            "items": [
                {
                    "id": "P-001",
                    "title": "Repository is the installation specification",
                    "kind": "rule",
                    "action": "promote",
                    "destination_node_key": "N-001",
                    "rationale": "This is durable repository-wide governance and the existing wording is already precise.",
                    "confidence": "high",
                    "evidence": [{"path": "docs/architecture.md", "sha256": architecture.sha256, "start_line": 2, "end_line": 2}],
                    "payload": {
                        "statement": "The repository is the installation specification.",
                        "why": "Running state must not become undocumented authority.",
                        "wording_origin": "exact",
                    },
                },
                {
                    "id": "P-002",
                    "title": "Architecture documentation",
                    "kind": "topic-resource",
                    "action": "reference",
                    "destination_node_key": "N-001",
                    "rationale": "The architecture document is already in a natural documentation location.",
                    "confidence": "high",
                    "evidence": [{"path": "docs/architecture.md", "sha256": architecture.sha256, "start_line": 1, "end_line": 2}],
                    "payload": {
                        "condition": "When changing architecture or installation authority:",
                        "resource_paths": ["docs/architecture.md"],
                    },
                },
            ],
            "source_edits": [
                {
                    "id": "E-001",
                    "path": "docs/architecture.md",
                    "sha256": architecture.sha256,
                    "start_line": 2,
                    "end_line": 2,
                    "linked_item_ids": ["P-001"],
                    "replacement": "Installation authority is maintained in [AI Workstation Context](../CONTEXT.md).",
                    "rationale": "Keep architecture orientation without maintaining the promoted rule twice.",
                    "confidence": "high",
                }
            ],
            "source_reuses": [
                {
                    "id": "S-001",
                    "target_node_key": "N-001",
                    "source_node_id": package.metadata.id,
                    "source_name": package.metadata.name,
                    "source_version": package.metadata.version,
                    "source_normalized_digest": package.normalized_digest,
                    "source_package_digest": package.package_digest,
                    "reason": "The evidence describes reviewed development workflow guidance already covered by this reusable Source.",
                    "confidence": "medium",
                    "evidence": [{"path": "README.md", "sha256": readme.sha256, "start_line": 4, "end_line": 4}],
                }
            ],
        }

    def test_instruction_is_bound_to_human_structure_and_preserves_source_language(self):
        _, prepared, workspace, _, _, source_root, _ = self.make_case()
        instruction = build_onboarding_placement_instruction(
            prepared.snapshot_root,
            workspace.structure_proposal_path,
            workspace.structure_path,
            catalog_package_roots=[source_root],
        )
        self.assertIn("place the books onto the already accepted shelves", instruction.text)
        self.assertIn("where each durable piece of project knowledge should be **maintained in the future**", instruction.text)
        self.assertIn("`README.md` as human/customer first-contact orientation", instruction.text)
        self.assertIn("Overview is a condensation task", instruction.text)
        self.assertIn("one bullet-sized fact", instruction.text)
        self.assertIn("three or more independently maintainable claims", instruction.text)
        self.assertIn("short versionless Overview", instruction.text)
        self.assertIn("Splitting is not permission to drop facts", instruction.text)
        self.assertIn("Zero semantic loss per Source edit", instruction.text)
        self.assertIn("blank Markdown separator lines", instruction.text)
        self.assertIn("last documented", instruction.text)
        self.assertIn("local open question", instruction.text)
        self.assertIn("real plain-language gist", instruction.text)
        self.assertIn("Pointer-only replacements", instruction.text)
        self.assertIn("A reader should learn the gist without following the link", instruction.text)
        self.assertIn("structure-preserving reduction, not generic prose summarization", instruction.text)
        self.assertIn("shorter/simpler table", instruction.text)
        self.assertIn("keep an ordered list", instruction.text)
        self.assertIn("diagram or ASCII structure", instruction.text)
        self.assertIn("representative example", instruction.text)
        self.assertIn("comma/semicolon snake sentence", instruction.text)
        self.assertIn("`CONTRIBUTING.md` should primarily serve humans who want to contribute", instruction.text)
        self.assertIn("Harness-specific files such as `.goosehints`, `AGENTS.md`, `CLAUDE.md`", instruction.text)
        self.assertIn("adapter/projection surfaces, not semantic ownership boundaries", instruction.text)
        self.assertIn("promote harness-independent meaning into canonical Context Nodes", instruction.text)
        self.assertIn("Make such adapters as thin as the harness safely allows", instruction.text)
        self.assertIn("A non-Markdown harness adapter is not rewritten by `source_edits`", instruction.text)
        self.assertIn("source_edits", instruction.text)
        self.assertIn("one shared source edit", instruction.text)
        self.assertIn("do **not** keep `architecture.md` as a Topic/Resource merely because", instruction.text)
        self.assertIn("Use action `reference` only for `topic-resource`", instruction.text)
        self.assertIn("Do not redesign it in this pass", instruction.text)
        self.assertIn("wording_origin", instruction.text)
        self.assertIn("move with minimal wording change", instruction.text)
        self.assertIn("Development Workflow", instruction.text)
        self.assertIn(instruction.structure_digest, instruction.text)

    def test_source_edit_coverage_ignores_only_blank_separator_lines(self):
        self.assertEqual(_nonblank_line_numbers("table\n\nrule\n", 1, 3), {1, 3})

        _, prepared, workspace, readme, architecture, source_root, package = self.make_case()
        raw = self.placement_dict(prepared, workspace, readme, architecture, package)
        raw["source_edits"][0]["start_line"] = 1
        workspace.placement_proposal_path.write_text(json.dumps(raw), encoding="utf-8")
        with self.assertRaisesRegex(ContextCanonError, "missing lines: 1"):
            load_onboarding_placement_proposal(
                workspace.placement_proposal_path,
                prepared.snapshot_root,
                workspace.structure_proposal_path,
                workspace.structure_path,
                catalog_package_roots=[source_root],
            )

    def test_placement_validates_exact_evidence_structure_and_catalog(self):
        _, prepared, workspace, readme, architecture, source_root, package = self.make_case()
        raw = self.placement_dict(prepared, workspace, readme, architecture, package)
        workspace.placement_proposal_path.write_text(json.dumps(raw, indent=2), encoding="utf-8")

        first = load_onboarding_placement_proposal(
            workspace.placement_proposal_path,
            prepared.snapshot_root,
            workspace.structure_proposal_path,
            workspace.structure_path,
            catalog_package_roots=[source_root],
        )
        second = load_onboarding_placement_proposal(
            workspace.placement_proposal_path,
            prepared.snapshot_root,
            workspace.structure_proposal_path,
            workspace.structure_path,
            catalog_package_roots=[source_root],
        )
        self.assertEqual(first.proposal_digest, second.proposal_digest)
        self.assertEqual(first.items[0].payload["wording_origin"], "exact")
        self.assertEqual(first.source_edits[0].linked_item_ids, ("P-001",))
        self.assertEqual(first.source_reuses[0].source_node_id, package.metadata.id)

    def test_placement_rejects_stale_structure_and_unsupplied_source(self):
        _, prepared, workspace, readme, architecture, source_root, package = self.make_case()
        raw = self.placement_dict(prepared, workspace, readme, architecture, package)
        raw["structure_digest"] = "0" * 64
        workspace.placement_proposal_path.write_text(json.dumps(raw), encoding="utf-8")
        with self.assertRaisesRegex(ContextCanonError, "structure_digest does not match"):
            load_onboarding_placement_proposal(
                workspace.placement_proposal_path,
                prepared.snapshot_root,
                workspace.structure_proposal_path,
                workspace.structure_path,
                catalog_package_roots=[source_root],
            )

        raw = self.placement_dict(prepared, workspace, readme, architecture, package)
        workspace.placement_proposal_path.write_text(json.dumps(raw), encoding="utf-8")
        with self.assertRaisesRegex(ContextCanonError, "not supplied in the verified catalog"):
            load_onboarding_placement_proposal(
                workspace.placement_proposal_path,
                prepared.snapshot_root,
                workspace.structure_proposal_path,
                workspace.structure_path,
            )

    def test_review_shows_source_excerpt_destination_action_and_wording_origin(self):
        _, prepared, workspace, readme, architecture, source_root, package = self.make_case()
        workspace.placement_proposal_path.write_text(
            json.dumps(self.placement_dict(prepared, workspace, readme, architecture, package), indent=2),
            encoding="utf-8",
        )
        proposal = load_onboarding_placement_proposal(
            workspace.placement_proposal_path,
            prepared.snapshot_root,
            workspace.structure_proposal_path,
            workspace.structure_path,
            catalog_package_roots=[source_root],
        )
        review = render_placement_review(proposal, prepared.snapshot_root)
        self.assertIn("action: `promote`", review)
        self.assertIn("Destination: AI Workstation (`.`)", review)
        self.assertIn("Wording origin: **exact**", review)
        self.assertIn("The repository is the installation specification.", review)
        self.assertIn("reuse Development Workflow", review)

    def test_overview_is_distinct_from_state_and_rule_reference_is_rejected(self):
        _, prepared, workspace, readme, architecture, source_root, package = self.make_case()
        raw = self.placement_dict(prepared, workspace, readme, architecture, package)
        raw["items"].insert(0, {
            "id": "P-000",
            "title": "Stable root responsibility",
            "kind": "overview",
            "action": "promote",
            "destination_node_key": "N-001",
            "rationale": "This is stable orientation, not temporary project state.",
            "confidence": "high",
            "evidence": [{"path": "README.md", "sha256": readme.sha256, "start_line": 1, "end_line": 1}],
            "payload": {"text": "AI Workstation owns reproducible workstation setup.", "wording_origin": "synthesized"},
        })
        workspace.placement_proposal_path.write_text(json.dumps(raw), encoding="utf-8")
        proposal = load_onboarding_placement_proposal(
            workspace.placement_proposal_path, prepared.snapshot_root, workspace.structure_proposal_path,
            workspace.structure_path, catalog_package_roots=[source_root],
        )
        self.assertEqual(proposal.items[0].kind, "overview")

        raw["items"][1]["action"] = "reference"
        workspace.placement_proposal_path.write_text(json.dumps(raw), encoding="utf-8")
        with self.assertRaisesRegex(ContextCanonError, "kind rule must use action promote"):
            load_onboarding_placement_proposal(
                workspace.placement_proposal_path, prepared.snapshot_root, workspace.structure_proposal_path,
                workspace.structure_path, catalog_package_roots=[source_root],
            )


    def test_unresolved_requires_destination_and_promotes_for_later_investigation(self):
        _, prepared, workspace, readme, architecture, source_root, package = self.make_case()
        raw = self.placement_dict(prepared, workspace, readme, architecture, package)
        raw["items"].append({
            "id": "P-003",
            "title": "Version semantics unclear",
            "kind": "unresolved",
            "action": "keep",
            "destination_node_key": None,
            "rationale": "The question should survive onboarding.",
            "confidence": "medium",
            "evidence": [{"path": "README.md", "sha256": readme.sha256, "start_line": 1, "end_line": 1}],
            "payload": {"question": "Which version surface is canonical?"},
        })
        workspace.placement_proposal_path.write_text(json.dumps(raw), encoding="utf-8")
        with self.assertRaisesRegex(ContextCanonError, "requires destination_node_key"):
            load_onboarding_placement_proposal(
                workspace.placement_proposal_path, prepared.snapshot_root, workspace.structure_proposal_path,
                workspace.structure_path, catalog_package_roots=[source_root],
            )

        raw["items"][-1]["destination_node_key"] = "N-001"
        workspace.placement_proposal_path.write_text(json.dumps(raw), encoding="utf-8")
        with self.assertRaisesRegex(ContextCanonError, "kind unresolved must use action promote"):
            load_onboarding_placement_proposal(
                workspace.placement_proposal_path, prepared.snapshot_root, workspace.structure_proposal_path,
                workspace.structure_path, catalog_package_roots=[source_root],
            )

        raw["items"][-1]["action"] = "promote"
        workspace.placement_proposal_path.write_text(json.dumps(raw), encoding="utf-8")
        proposal = load_onboarding_placement_proposal(
            workspace.placement_proposal_path, prepared.snapshot_root, workspace.structure_proposal_path,
            workspace.structure_path, catalog_package_roots=[source_root],
        )
        self.assertEqual(proposal.items[-1].kind, "unresolved")
        self.assertEqual(proposal.items[-1].destination_node_key, "N-001")

    def test_cli_writes_instruction_validates_and_renders_review_without_redirects(self):
        _, prepared, workspace, readme, architecture, source_root, package = self.make_case()
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            result = main([
                "onboard", "placement-instruction", str(prepared.snapshot_root),
                "--catalog-package", str(source_root),
            ])
        self.assertEqual(result, 0)
        self.assertTrue(workspace.placement_instruction_path.is_file())
        self.assertIn(str(workspace.placement_proposal_path), stdout.getvalue())
        from contextcanon.onboarding import project_root_from_snapshot
        from contextcanon.onboarding_storage import handoff_path
        handoff = handoff_path(project_root_from_snapshot(prepared.snapshot_root), prepared.evidence_digest, 8)
        self.assertTrue(handoff.is_dir())
        self.assertTrue(handoff.with_suffix(".zip").is_file())

        workspace.placement_proposal_path.write_text(
            json.dumps(self.placement_dict(prepared, workspace, readme, architecture, package), indent=2),
            encoding="utf-8",
        )
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            result = main([
                "onboard", "placement-validate", str(prepared.snapshot_root),
                "--catalog-package", str(source_root),
            ])
        self.assertEqual(result, 0)
        self.assertIn("Placement items: 2", stdout.getvalue())
        self.assertIn("Source edits: 1", stdout.getvalue())
        self.assertIn("Source reuses: 1", stdout.getvalue())

        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            result = main([
                "onboard", "placement-review", str(prepared.snapshot_root),
                "--catalog-package", str(source_root),
            ])
        self.assertEqual(result, 0)
        review_output = stdout.getvalue()
        self.assertIn("STEP 10 progress", review_output)
        self.assertIn("P findings", review_output)
        self.assertIn("E edits", review_output)
        self.assertIn("S sources", review_output)
        self.assertIn("decided", review_output)
        self.assertIn("to go", review_output)
        self.assertIn("Status:", review_output)
        self.assertIn(f"Source audit: {workspace.placement_audit_path}\nItems:", review_output)
        self.assertRegex(review_output, r"complete: False\n\nSTEP 10 progress")
        self.assertTrue(workspace.placement_path.is_file())
        index_text = workspace.placement_path.read_text(encoding="utf-8")
        self.assertIn("cc:placement-review-layout: split-v2", index_text)
        self.assertTrue(workspace.placement_source_edit_dir_path.is_dir())
        finding_path = next(workspace.placement_dir_path.glob("P-001-*.md"))
        finding_text = finding_path.read_text(encoding="utf-8")
        self.assertIn("- Wording: `exact`", finding_text)
        self.assertIn("## Into Node N-001 — AI Workstation", finding_text)
        self.assertIn("### Evidence 1", finding_text)
        self.assertNotIn("Source edit decision:", finding_text)
        edit_path = next(workspace.placement_source_edit_dir_path.glob("E-001-*.md"))
        edit_text = edit_path.read_text(encoding="utf-8")
        self.assertIn("## Before — frozen source", edit_text)
        self.assertIn("## After — editable replacement", edit_text)
        self.assertNotIn("```text", edit_text)


if __name__ == "__main__":
    unittest.main()
