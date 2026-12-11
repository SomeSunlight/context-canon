from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

from .authoring import add_rule, add_topic
from .config import CONFIG_FILENAME, configured_source, config_path, load_project_config, upsert_git_source
from .version import display_version
from .compiler import Compiler, discover_nodes
from .fs_cleanup import prune_context_directories
from .diff import diff_compiled, render_diff, render_diff_technical
from .git_transport import fetch_git_candidate, load_candidate_provenance
from .onboarding import prepare_onboarding_evidence, project_root_from_snapshot
from .onboarding_inventory import prepare_from_inventory, refresh_inventory
from .onboarding_instruction import build_onboarding_instruction
from .onboarding_handoff import (
    HANDOFF_CONTROL_DIR,
    HANDOFF_PLAN_NAME,
    build_semantic_handoff,
    handoff_relative_paths,
    handoff_spec,
    import_semantic_handoff_result,
    semantic_handoff_steps,
)
from .onboarding_placement import load_onboarding_placement_proposal
from .onboarding_placement_audit import render_placement_source_audit
from .onboarding_placement_review import (
    OnboardingPlacementReview,
    ReviewDecisionProgress,
    create_or_load_placement_review,
    load_placement_review,
    validate_step07_imports,
)
from .onboarding_reusable_contexts import load_accepted_reusable_contexts, refresh_reusable_contexts
from .onboarding_placement_publish import (
    build_placement_publication_preview,
    publish_placement_review,
    render_placement_followups,
    render_placement_publication_preview,
)
from .onboarding_placement_instruction import build_onboarding_placement_instruction
from .onboarding_proposal import load_onboarding_proposal
from .onboarding_review import (
    accept_onboarding_review,
    create_or_load_onboarding_review,
    parse_source_locator_arguments,
    render_onboarding_review,
)
from .onboarding_structure import (
    create_or_load_structure_markdown,
    load_onboarding_structure_proposal,
    load_structure_markdown,
)
from .onboarding_structure_instruction import build_onboarding_structure_instruction
from .onboarding_structure_materialize import (
    materialize_structure_skeletons,
    preview_structure_materialization,
    render_structure_materialization_preview,
)
from .onboarding_workspace import open_inventory_workspace, open_onboarding_workspace, remember_run_inputs, update_workspace_checkpoint, write_utf8
from .onboarding_reset import add_reset_parser, handle_reset_args
from .outputs import check_outputs, write_outputs
from .version_history import publish_outputs, render_inventory
from .version_store import accepted_package_path, library_root
from .package import compiled_package, export_digest
from .parser import ContextCanonError, find_repo_root, parse_node
from .resources import (
    collect_resource_records,
    move_resource,
    reconcile_resource,
    register_resources,
    resource_records_json,
    resource_status_json,
    status_resources,
)
from .sources import adopt_source_package, accept_parent_candidate, accept_source_candidate, normalize_source_relationships, preview_parent_candidate_effect, preview_source_candidate_effect, review_parent_candidate, review_source_candidate
from .propagation_evidence import describe_resource_effect, render_resource_evidence
from .versioning import VersionBump, ensure_node_version_advanced, version_reuse_problem


def _node_root(path: Path) -> Path:
    path = path.resolve()
    if path.is_file() and path.name in {"CONTEXT.src.md", "CONTEXT.md"}:
        return path.parent
    return path


def _targets(path: Path, all_nodes: bool) -> tuple[Path, list[Path]]:
    path = _node_root(path)
    if all_nodes:
        repo_root = path if (path / ".git").exists() else find_repo_root(path)
        return repo_root, discover_nodes(repo_root)
    node_root = path
    repo_root = find_repo_root(node_root)
    return repo_root, [node_root]


def _compile_one(path: Path):
    node_root = _node_root(path)
    repo_root = find_repo_root(node_root)
    return Compiler(repo_root).compile(node_root)


def _workspace_path(value: str | None) -> Path | None:
    return Path(value) if value is not None else None


def _snapshot_cli(snapshot: Path) -> str:
    try:
        return snapshot.resolve().relative_to(project_root_from_snapshot(snapshot)).as_posix()
    except ValueError:
        return str(snapshot)


def _catalog_labels(packages) -> tuple[str, ...]:
    return tuple(
        f"{package.metadata.id} · {package.metadata.name} · {package.metadata.version} · {package.package_digest}"
        for package in packages
    )


def _progress_bar(decided: int, total: int, width: int = 12) -> str:
    if total <= 0:
        filled = width
    else:
        filled = min(width, max(0, (decided * width) // total))
    return "[" + "#" * filled + "-" * (width - filled) + "]"


def _progress_tail(progress: ReviewDecisionProgress) -> str:
    return "done" if progress.pending == 0 else f"{progress.pending} to go"


def _placement_review_status(review: OnboardingPlacementReview) -> str:
    progress = review.progress
    if progress.pending == 0:
        return "cleared — every STEP 10 decision is final."
    if progress.decided == 0:
        return "ready — every decision makes the Context sharper."
    if progress.pending <= 5:
        return f"final stretch — only {progress.pending} to go."
    if progress.decided * 2 >= progress.total:
        return f"past halfway — {progress.pending} to go."
    return f"keep going — {progress.pending} to go, and every decision sharpens the Context."


def _print_placement_review_progress(review: OnboardingPlacementReview) -> None:
    progress = review.progress
    overall_tail = "done" if progress.pending == 0 else f"{progress.pending} to go"
    print(
        f"STEP 10 progress {_progress_bar(progress.decided, progress.total)} "
        f"{progress.decided}/{progress.total} decided · {overall_tail}"
    )
    print(
        f"  P findings  {progress.items.decided:>3}/{progress.items.total:<3} · "
        f"{_progress_tail(progress.items)}"
    )
    print(
        f"  E edits     {progress.source_edits.decided:>3}/{progress.source_edits.total:<3} · "
        f"{_progress_tail(progress.source_edits)}"
    )
    if progress.sources.total:
        print(
            f"  S sources   {progress.sources.decided:>3}/{progress.sources.total:<3} · "
            f"{_progress_tail(progress.sources)}"
        )
    print(f"  Status: {_placement_review_status(review)}")


def _owner_specs_for_review(
    review_path: Path, explicit: tuple[str, ...], remembered: tuple[str, ...]
) -> tuple[str, ...]:
    if explicit:
        return explicit
    return remembered if not review_path.exists() else ()


def _add_workspace(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--workspace",
        metavar="PATH",
        help="visible human onboarding workspace (default: owned workspace at the Git root)",
    )


def _add_structure_inputs(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--structure-proposal",
        metavar="PATH",
        help="validated structure proposal (default: <workspace>/STEP-04b-structure-proposal.json)",
    )
    parser.add_argument(
        "--structure",
        metavar="PATH",
        help="human-edited structure Markdown (default: <workspace>/STEP-05-structure.md)",
    )


def _source_identity_rows(node_root: Path):
    repo_root = find_repo_root(node_root)
    parsed = parse_node(node_root, repo_root)
    compiled = Compiler(repo_root).compile(node_root)
    packages = {package.metadata.id: package for package in compiled.source_packages}
    return tuple((source, packages[source.id]) for source in parsed.sources)


def _resolve_source_id(node_root: Path, selector: str) -> str:
    rows = _source_identity_rows(node_root)
    for source, _ in rows:
        if source.id == selector:
            return source.id
    folded = selector.casefold()
    matches = []
    for source, package in rows:
        names = {package.metadata.name.casefold(), source.name.casefold()}
        if folded in names:
            matches.append((source, package))
    ids = {source.id for source, _ in matches}
    if len(ids) == 1:
        return next(iter(ids))
    choices = ", ".join(
        f"{package.metadata.name} ({source.id})"
        for source, package in rows
    ) or "none"
    if matches:
        raise ContextCanonError(f"Source name {selector!r} is ambiguous; available Sources: {choices}")
    raise ContextCanonError(f"No Source named or identified by {selector!r}; available Sources: {choices}")


def _migrate_legacy_source_discovery(node_root: Path, source_id: str) -> Path | None:
    """Record equivalent central discovery after a successful legacy update fetch.

    This changes discovery configuration only. Accepted immutable package state
    remains untouched, and a one-off CLI --ref is never persisted here.
    """

    repo_root = find_repo_root(node_root)
    if configured_source(repo_root, source_id) is not None:
        return None
    parsed = parse_node(node_root, repo_root)
    matches = [source for source in parsed.sources if source.id == source_id]
    if len(matches) != 1:
        raise ContextCanonError(f"Could not resolve exactly one legacy Source {source_id} for discovery migration")
    source = matches[0]
    if source.transport != "git" or not source.transport_ref or source.node_path is None:
        return None

    legacy_ref = source.transport_ref
    discovery_ref = None if len(legacy_ref) == 40 and all(char in "0123456789abcdef" for char in legacy_ref) else legacy_ref
    return upsert_git_source(repo_root, source.id, source.locator, discovery_ref, source.node_path)


def _report_version_bump(bump: VersionBump | None) -> None:
    if bump is None:
        return
    print(f"Auto-bumped Context Node version: {bump.before} -> {bump.after} (package changed).")
    print("  This is the minimum patch bump; consider a higher minor or major version if the change warrants it.")


def _confirm(prompt: str) -> bool:
    try:
        answer = input(f"{prompt} [y/N] ").strip().casefold()
    except EOFError:
        return False
    return answer in {"y", "yes"}


_HUMAN_CHANGE_NOUNS = {
    "parent": ("imported Parent", "imported Parents"),
    "source": ("imported Source", "imported Sources"),
    "change": ("local resolution", "local resolutions"),
    "rule": ("rule", "rules"),
    "topic": ("topic", "topics"),
    "resource": ("resource", "resources"),
}

_HUMAN_CHANGE_SYMBOLS = {"added": "+", "removed": "-", "modified": "~", "moved": "R"}


def _human_change_summary(diff, *, include_categories: set[str] | None = None, exclude_categories: set[str] | None = None) -> str:
    include = include_categories
    exclude = exclude_categories or set()
    counts: dict[tuple[str, str], int] = {}
    for entry in diff.entries:
        if entry.category in exclude or (include is not None and entry.category not in include):
            continue
        key = (entry.category, entry.change)
        counts[key] = counts.get(key, 0) + 1
    action = {"added": "added", "removed": "removed", "modified": "changed", "moved": "moved"}
    parts: list[str] = []
    for category in ("parent", "source", "change", "rule", "topic", "resource"):
        singular, plural = _HUMAN_CHANGE_NOUNS[category]
        for change in ("added", "removed", "modified", "moved"):
            count = counts.get((category, change), 0)
            if count:
                parts.append(f"{count} {singular if count == 1 else plural} {action[change]}")
    return ", ".join(parts) if parts else "no effective Rule, Topic, or Resource changes"


def _human_entry_label(entry) -> str:
    data = entry.after or entry.before or {}
    if entry.category in {"rule", "topic"}:
        stable_id = entry.identity.rsplit("#", 1)[-1]
        title = data.get("title")
        return f"{stable_id} — {title}" if title else stable_id
    if entry.category in {"source", "parent"}:
        return data.get("name") or entry.identity
    return entry.identity


def _print_human_change_details(diff, *, exclude_categories: set[str] | None = None) -> None:
    exclude = exclude_categories or set()
    headings = {
        "parent": "Imported Parent changes",
        "source": "Imported Source changes",
        "change": "Local resolution changes",
        "rule": "Rules",
        "topic": "Topics",
        "resource": "Resources",
    }
    grouped: dict[str, list[object]] = {}
    for entry in diff.entries:
        if entry.category in exclude:
            continue
        grouped.setdefault(entry.category, []).append(entry)
    for category in ("parent", "source", "change", "rule", "topic", "resource"):
        entries = grouped.get(category, [])
        if not entries:
            continue
        print(f"{headings[category]}:")
        for entry in entries:
            detail = ""
            if entry.change == "moved" and entry.before and entry.after:
                detail = f" [{entry.before['path']} -> {entry.after['path']}]"
            elif entry.change == "modified" and entry.changed_fields and entry.category not in {"resource", "source", "parent"}:
                detail = " [" + ", ".join(entry.changed_fields) + "]"
            print(f"  {_HUMAN_CHANGE_SYMBOLS[entry.change]} {_human_entry_label(entry)}{detail}")
            if entry.category in {"source", "parent"} and entry.change == "modified":
                before = entry.before or {}
                after = entry.after or {}
                before_version = before.get("version")
                after_version = after.get("version")
                if before_version and after_version and before_version != after_version:
                    print(f"      version: {before_version} -> {after_version}")
            elif entry.category == "rule":
                before = entry.before or {}
                after = entry.after or {}
                if entry.change == "added" and after.get("statement"):
                    print(f"      {after['statement']}")
                elif entry.change == "removed" and before.get("statement"):
                    print(f"      {before['statement']}")
                elif entry.change == "modified" and before.get("statement") != after.get("statement"):
                    if before.get("statement"):
                        print(f"      before: {before['statement']}")
                    if after.get("statement"):
                        print(f"      after:  {after['statement']}")
            elif entry.category == "topic" and entry.change == "added":
                after = entry.after or {}
                if after.get("condition"):
                    print(f"      When: {after['condition']}")


def _relationship_label(value: str | None) -> str:
    return "Parent" if value in {None, "parent"} else "Reference"


def _print_parent_change_cause(current_parent, live_parent) -> bool:
    """Explain direct import changes in the Parent before listing their downstream effects."""

    before = {source.id: source for source in current_parent.sources}
    after = {
        ref.id: (ref, package)
        for ref, package in zip(live_parent.parsed.sources, live_parent.source_packages)
    }
    changed = False

    for source_id in sorted(set(before) | set(after)):
        old = before.get(source_id)
        new = after.get(source_id)

        if old is not None and new is not None:
            ref, package = new
            old_relationship = _relationship_label(old.relationship)
            new_relationship = _relationship_label(ref.relationship)
            if old_relationship != new_relationship:
                if not changed:
                    print(f'Why Parent "{live_parent.metadata.name}" changed:')
                    changed = True
                print(
                    f"  Relationship changed: {package.metadata.name}: "
                    f"{old_relationship} -> {new_relationship}"
                )
                if old_relationship == "Parent" and new_relationship == "Reference":
                    print(
                        f"  Meaning: {package.metadata.name} remains available inside "
                        f"{live_parent.metadata.name} as informational Reference Context, "
                        "but its Rules, Topics and Resources are no longer part of "
                        f"{live_parent.metadata.name}'s normative export to Children."
                    )
                elif old_relationship == "Reference" and new_relationship == "Parent":
                    print(
                        f"  Meaning: {package.metadata.name} becomes normative inside "
                        f"{live_parent.metadata.name}; its effective Rules, Topics and Resources "
                        f"now join {live_parent.metadata.name}'s normative export to Children."
                    )
                continue

            if old.version != package.metadata.version or old.package_digest != package.package_digest:
                if not changed:
                    print(f'Why Parent "{live_parent.metadata.name}" changed:')
                    changed = True
                print(
                    f"  Direct {new_relationship} import updated: {package.metadata.name} "
                    f"{old.version} -> {package.metadata.version}"
                )
            continue

        if old is not None:
            if not changed:
                print(f'Why Parent "{live_parent.metadata.name}" changed:')
                changed = True
            relationship = _relationship_label(old.relationship)
            print(f"  Direct import removed: {old.name} (was {relationship})")
            if relationship == "Parent":
                print(
                    f"  Meaning: {old.name}'s effective normative Context is no longer "
                    f"exported through {live_parent.metadata.name} to Children."
                )
            continue

        ref, package = new
        relationship = _relationship_label(ref.relationship)
        if not changed:
            print(f'Why Parent "{live_parent.metadata.name}" changed:')
            changed = True
        print(f"  Direct import added: {package.metadata.name} as {relationship}")
        if relationship == "Parent":
            print(
                f"  Meaning: {package.metadata.name}'s effective normative Context now "
                f"joins {live_parent.metadata.name}'s export to Children."
            )

    return changed


def _source_lookup_description(repo_root: Path, current, source_id: str, requested_ref: str | None) -> str:
    configured = configured_source(repo_root, source_id)
    if configured is not None:
        _, repository = configured
        if repository.kind == "git":
            selected = requested_ref or repository.ref or "default branch"
            return f"{repository.location} @ {selected}"
        return f"local repository {repository.location}"
    if current.transport == "git":
        selected = requested_ref or current.transport_ref or "default branch"
        return f"legacy Git discovery {current.locator} @ {selected}"
    return current.locator


def _parent_edges(repo_root: Path, start_root: Path | None = None):
    compiler = Compiler(repo_root)
    roots = [root.resolve() for root in discover_nodes(repo_root)]
    parsed = {root: parse_node(root, repo_root) for root in roots}
    parent_roots: dict[Path, list[tuple[object, Path]]] = {}
    for child_root, node in parsed.items():
        parents = [
            *((parent, False) for parent in node.parents),
            *((source, True) for source in node.sources if source.relationship == "parent"),
        ]
        seen_parent_ids: set[str] = set()
        for parent, import_carrier in parents:
            if parent.id in seen_parent_ids:
                raise ContextCanonError(
                    f"{node.metadata.name}: duplicate semantic Parent {parent.id}; "
                    "run 'contextcanon source normalize' and keep one Context Import"
                )
            seen_parent_ids.add(parent.id)
            try:
                parent_root = compiler._resolve_source_root(child_root, parent.locator).resolve()
            except ContextCanonError:
                if import_carrier:
                    continue
                raise
            if parent_root not in parsed:
                if import_carrier:
                    continue
                raise ContextCanonError(
                    f"{node.metadata.name}: Parent {parent.name} is outside the repository-wide propagation set; update that edge explicitly"
                )
            parent_roots.setdefault(child_root, []).append((parent, parent_root))

    depths: dict[Path, int] = {}
    active: set[Path] = set()

    def depth(root: Path) -> int:
        if root in depths:
            return depths[root]
        if root in active:
            raise ContextCanonError("Semantic Parent cycle prevents top-down propagation")
        active.add(root)
        parents = parent_roots.get(root, [])
        value = 0 if not parents else 1 + max(depth(parent_root) for _, parent_root in parents)
        active.remove(root)
        depths[root] = value
        return value

    edges = [
        (child_root, parent, parent_root)
        for child_root, items in parent_roots.items()
        for parent, parent_root in items
    ]
    edges.sort(
        key=lambda item: (
            depth(item[0]),
            item[0].relative_to(repo_root).as_posix(),
            item[1].id,
        )
    )
    if start_root is None:
        return edges

    start_root = start_root.resolve()
    if start_root not in parsed:
        raise ContextCanonError(f"Propagation start is not a Context Node root: {start_root}")
    reachable = {start_root}
    changed = True
    while changed:
        changed = False
        for child_root, _, parent_root in edges:
            if parent_root in reachable and child_root not in reachable:
                reachable.add(child_root)
                changed = True
    return [edge for edge in edges if edge[2] in reachable]


def _containing_node_root(path: Path, repo_root: Path) -> Path | None:
    cursor = path.resolve()
    if cursor.is_file():
        cursor = cursor.parent
    while True:
        if (cursor / "CONTEXT.src.md").is_file():
            return cursor
        if cursor == repo_root or cursor.parent == cursor:
            return None
        cursor = cursor.parent


def _propagation_scope(path: Path, all_edges: bool):
    resolved = path.resolve()
    repo_root = resolved if (resolved / ".git").exists() else find_repo_root(resolved)
    if all_edges:
        return repo_root, None, _parent_edges(repo_root)
    start_root = _containing_node_root(resolved, repo_root)
    if start_root is None:
        raise ContextCanonError(
            "Propagation without --all must start in a Context Node; run from that Node or use --all for every Parent graph"
        )
    return repo_root, start_root, _parent_edges(repo_root, start_root)


@dataclass(frozen=True)
class _PropagationEdgeStatus:
    child_root: Path
    child_name: str
    parent_id: str
    parent_name: str
    accepted_version: str
    live_version: str
    state: str

    @property
    def pending(self) -> bool:
        return self.state == "pending"


def _accepted_parent_package(compiled, parent_id: str):
    legacy_matches = [
        package
        for ref, package in zip(compiled.parsed.parents, compiled.parent_packages)
        if ref.id == parent_id
    ]
    source_matches = [
        package
        for ref, package in zip(compiled.parsed.sources, compiled.source_packages)
        if ref.relationship == "parent" and ref.id == parent_id
    ]
    matches = [*legacy_matches, *source_matches]
    if len(matches) != 1:
        raise ContextCanonError(
            f"{compiled.metadata.name}: expected exactly one semantic Parent package for {parent_id}"
        )
    return matches[0]


def _collect_propagation_status(repo_root: Path, edges) -> tuple[_PropagationEdgeStatus, ...]:
    """Read-only local Parent/Child freshness check.

    This deliberately compares only accepted local Parent edges. It never bumps
    versions, creates review receipts, or mutates accepted pins.
    """

    rows: list[_PropagationEdgeStatus] = []
    for child_root, parent, parent_root in edges:
        child_compiled = Compiler(repo_root).compile(child_root)
        current_parent = _accepted_parent_package(child_compiled, parent.id)
        live_parent = Compiler(repo_root).compile(parent_root)
        live_package = compiled_package(live_parent)

        if current_parent.package_digest == live_package.package_digest:
            state = "current"
        elif export_digest(current_parent) == export_digest(live_package):
            state = "normative-current"
        else:
            state = "pending"

        rows.append(
            _PropagationEdgeStatus(
                child_root=child_root,
                child_name=child_compiled.metadata.name,
                parent_id=parent.id,
                parent_name=live_parent.metadata.name,
                accepted_version=current_parent.metadata.version,
                live_version=live_parent.metadata.version,
                state=state,
            )
        )
    return tuple(rows)


def _print_pending_propagation(rows, repo_root: Path) -> None:
    for row in rows:
        child_label = row.child_root.relative_to(repo_root).as_posix() or "."
        version_change = f"{row.accepted_version} -> {row.live_version}"
        if row.accepted_version == row.live_version:
            version_change += " (package changed without a new accepted Child snapshot)"
        print(
            f"  - {row.child_name} ({child_label}) <- {row.parent_name}: {version_change}"
        )


def _run_propagation_status(path: Path, *, all_edges: bool) -> int:
    repo_root, start_root, edges = _propagation_scope(path, all_edges)
    if not edges:
        print("Propagation status: no local Parent/Child relationships in the selected scope.")
        return 0

    rows = _collect_propagation_status(repo_root, edges)
    pending = tuple(row for row in rows if row.pending)
    local_only = sum(row.state == "normative-current" for row in rows)

    if all_edges:
        scope = "repository"
        next_command = "contextcanon propagate --all ."
    else:
        start = parse_node(start_root, repo_root)
        scope = f"subtree below {start.metadata.name}"
        next_command = "contextcanon propagate"

    print(f"Propagation status: checked {len(rows)} local Parent/Child relationship(s) in {scope}.")
    if pending:
        print(f"Pending normative Parent updates: {len(pending)}")
        _print_pending_propagation(pending, repo_root)
        if local_only:
            print(
                f"{local_only} additional Parent package change(s) are non-normative "
                "and require no propagation."
            )
        print("Repository is not fully propagated.")
        print(f"Next: {next_command}")
        return 1

    print("All local Parent/Child relationships are normatively current.")
    if local_only:
        print(
            f"{local_only} Parent package change(s) are non-normative and require no propagation."
        )
    return 0


def _confirm_propagation(prompt: str, show_details, show_summary) -> bool:
    """The user may inspect or re-read either view before deciding."""
    while True:
        try:
            answer = input(f"{prompt} [y/N/d=details/s=summary] ").strip().casefold()
        except EOFError:
            return False
        if answer in {"y", "yes"}:
            return True
        if answer in {"n", "no", ""}:
            return False
        if answer in {"d", "details"}:
            print("")
            show_details()
            print("")
            print("Press s to see the short review again, or decide at the prompt below.")
            continue
        if answer in {"s", "summary"}:
            print("")
            show_summary()
            print("")
            continue
        print("Choose y to accept, n (or Enter) to stop, d for details, or s for the short review.")


def _run_propagation(path: Path, *, all_edges: bool, yes: bool, verbose: bool = False) -> int:
    repo_root, start_root, edges = _propagation_scope(path, all_edges)
    if not edges:
        print("No Parent/Child relationships found in the selected propagation scope.")
        return 0

    scope = "in this repository" if all_edges else f"below {parse_node(start_root, repo_root).metadata.name}"
    print(f"Propagation: reviewing {len(edges)} Parent/Child relationship(s) {scope}, top-down.")
    print("Each Child accepts its Parent separately. Use d for details, s to return to the short review.")

    applied_count = 0
    first_seen_resources: dict[tuple[str, str, str, str], int] = {}
    for index, (child_root, parent, parent_root) in enumerate(edges, start=1):
        parent_bump = ensure_node_version_advanced(parent_root, repo_root)
        child = parse_node(child_root, repo_root)
        child_label = child_root.relative_to(repo_root).as_posix() or "."
        child_compiled = Compiler(repo_root).compile(child_root)
        current_parent = _accepted_parent_package(child_compiled, parent.id)
        live_parent = Compiler(repo_root).compile(parent_root)

        print("")
        print(f"[{index}/{len(edges)}] {child.metadata.name} ({child_label})")
        if parent_bump is not None:
            print(
                f"  Parent's local version auto-updated: {parent_bump.before} -> {parent_bump.after} "
                "(the Parent source changed; no Child approval yet)."
            )

        live_parent_package = compiled_package(live_parent)
        if current_parent.package_digest == live_parent_package.package_digest:
            print(f"  Already current: {live_parent.metadata.name} {live_parent.metadata.version}.")
            continue
        if export_digest(current_parent) == export_digest(live_parent_package):
            print(
                f"  No changed normative export from {live_parent.metadata.name}; "
                "informational-only changes do not propagate."
            )
            continue

        result, receipt = review_parent_candidate(child_root, parent.id)
        local_effect = preview_parent_candidate_effect(child_root, parent.id)

        parent_effect_summary = _human_change_summary(result, include_categories={"rule", "topic", "resource"})
        child_effect_summary = _human_change_summary(local_effect, include_categories={"rule", "topic", "resource"})
        document_effect = describe_resource_effect(
            result, local_effect, current_parent, live_parent_package
        )

        evidence_args = (
            result, current_parent, live_parent_package,
            accepted_package_path(child_root, parent),
            live_parent.resources, repo_root, first_seen_resources, index,
        )

        def show_summary() -> None:
            print(f"  Parent: {live_parent.metadata.name} "
                  f"{current_parent.metadata.version} -> {live_parent.metadata.version}")
            print(f"  Changed upstream: {_human_change_summary(result, exclude_categories={'node'})}")
            # Important relationship reclassifications must remain visible.
            relationship_changed = any(
                entry.category == "source"
                and (entry.before or {}).get("relationship") != (entry.after or {}).get("relationship")
                for entry in result.entries
            )
            if relationship_changed:
                _print_parent_change_cause(current_parent, live_parent)
                print("Resulting normative Parent change:")
            evidence = render_resource_evidence(*evidence_args)
            if evidence:
                print(evidence)
            _print_human_change_details(result, exclude_categories={"node", "resource", "parent", "source"})

            if result.is_empty:
                print("  No new Parent package to accept.")
            elif document_effect:
                print(f"  If accepted, this Child will {document_effect}.")
                print("  Its local Rules and Topics are not changed by this acceptance.")
            else:
                print(f"  If accepted, this Child's effective Context would change: {child_effect_summary}.")
                if child_effect_summary != parent_effect_summary:
                    print("  The Child's impact differs from the upstream change; press d for details.")

        show_summary()

        if result.is_empty:
            continue

        def show_details() -> None:
            print("Detailed Parent review")
            print(f"  Child: {child.metadata.name} ({child_label})")
            print(
                f"  Accepted Parent: {current_parent.metadata.name} "
                f"{current_parent.metadata.version}"
            )
            print(
                f"  Candidate Parent: {live_parent.metadata.name} "
                f"{live_parent.metadata.version}"
            )
            print("  This Child's Parent pin stays unchanged until you accept.")
            _print_parent_change_cause(current_parent, live_parent)
            detailed_evidence = render_resource_evidence(*evidence_args, verbose=True)
            if detailed_evidence:
                print(detailed_evidence)
            print("  Complete changed Parent elements:")
            _print_human_change_details(result, exclude_categories={"node"})
            print(f"  Effective Child change: {child_effect_summary}")
            if child_effect_summary != parent_effect_summary:
                _print_human_change_details(local_effect, exclude_categories={"node", "parent", "source"})

            print("  Review guidance:")
            if any(entry.category == "rule" for entry in result.entries):
                print("    - Check changed Rules for applicability; justified Rule Override/Remove is possible.")
            if any(entry.category == "resource" for entry in result.entries):
                print("    - Review changed documents; Rule Override/Remove does not apply to arbitrary Resources.")
            print("    - Check interactions with other Parents and local context; import order is not precedence.")
            print("    - If the upstream change is wrong or incorrectly scoped, correct the Parent itself.")
            print("  Accepted Child package remains unchanged until acceptance and rebuild.")
            print("  Technical details:")
            print(f"    Parent Node ID: {parent.id}")
            print(f"    Child Node ID: {child.metadata.id}")
            print(
                f"    Parent normalized digest: "
                f"{result.before_normalized_digest} -> {result.after_normalized_digest}"
            )
            print(
                f"    Parent package digest: "
                f"{result.before_package_digest} -> {result.after_package_digest}"
            )
            print("    Exact changed identities:")
            for entry in result.entries:
                if entry.category != "node":
                    print(f"      {_HUMAN_CHANGE_SYMBOLS[entry.change]} {entry.category}: {entry.identity}")
            try:
                receipt_label = receipt.relative_to(child_root).as_posix()
            except ValueError:
                receipt_label = str(receipt)
            print(f"    Review receipt: {receipt_label}")

        if verbose:
            print("")
            show_details()

        if not yes and not _confirm_propagation(
            f'Accept the new Parent for "{child.metadata.name}"?', show_details, show_summary
        ):
            print(f'No Parent update applied to Child "{child.metadata.name}".')
            print("Propagation stopped. Earlier approvals, if any, remain; later Children were not reviewed.")
            return 0

        accepted = accept_parent_candidate(child_root, parent.id)
        applied_count += 1
        print(
            f'Applied Parent update to Child "{child.metadata.name}": '
            f"{current_parent.metadata.name} {current_parent.metadata.version} -> {accepted.metadata.name} {accepted.metadata.version}"
        )
        child_bump = ensure_node_version_advanced(child_root, repo_root)
        if child_bump is not None:
            print(f"  Child's local version auto-updated: {child_bump.before} -> {child_bump.after}.")

    print("")
    print(f"Propagation complete: accepted {applied_count} changed Parent/Child update(s).")
    print("Generated CONTEXT.md views update when you rebuild.")
    print("Next: contextcanon build --all .")
    print("      contextcanon check --all .")
    return 0

class _RuntimeVersionAction(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None) -> None:
        parser._print_message(f"{parser.prog} {display_version()}\n", sys.stdout)
        parser.exit()


def _legacy_cli_guard(args) -> None:
    """Keep all legacy command routes out of an activated typed repository.

    Fail before multi-Node or onboarding operations can write any project
    files. The typed manifest routes are separate. Prune generated packages
    and isolated semantic handoff workspaces, which are not live authority.
    """
    import os
    from .parser import require_legacy_authority
    probe = None
    if args.command == "onboard" and getattr(args, "snapshot", None):
        probe = project_root_from_snapshot(Path(args.snapshot))
    else:
        for field in ("project", "node", "path"):
            value = getattr(args, field, None)
            if isinstance(value, (str, Path)) and value:
                probe = Path(value)
                break
    root = find_repo_root((probe or Path.cwd()).resolve())
    if not root.is_dir():
        return  # preserve the existing operation's missing-path diagnostic
    excluded = {".git", ".context", "context", ".contextcanon-handoff"}
    def failed(exc):
        raise ContextCanonError(f"Cannot inspect legacy command scope: {exc}") from exc
    for directory, dirs, files in os.walk(root, followlinks=False, onerror=failed):
        if ".contextcanon-handoff" in dirs:
            dirs[:] = []
            continue
        dirs[:] = [d for d in dirs if d.casefold() not in excluded]
        if "CONTEXT.node.yaml" in files or "CONTEXT.src.md" in files:
            require_legacy_authority(Path(directory))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="contextcanon", description="Deterministic ContextCanon compiler")
    parser.add_argument("--version", action=_RuntimeVersionAction, nargs=0)
    sub = parser.add_subparsers(dest="command", required=True)
    from .consumption_cli import add_consumption_parser, handle_consumption_args
    add_consumption_parser(sub)
    from .graph_cli import add_graph_parser, handle_graph_args
    add_graph_parser(sub)
    from .domain_cli import add_domain_parser, handle_domain_args
    add_domain_parser(sub)
    from .gui_cli import add_gui_parser, handle_gui_args
    add_gui_parser(sub)
    from .library_cli import add_library_parser, handle_library_args
    add_library_parser(sub)
    from .durable_cli import add_durable_parser, handle_durable_args
    add_durable_parser(sub)
    from .reconciliation_cli import add_reconciliation_parser, handle_reconciliation_args
    add_reconciliation_parser(sub)
    from .artifact_cli import add_artifact_parser, handle_artifact_args
    add_artifact_parser(sub)
    from .work_cli import add_work_parser, handle_work_args
    add_work_parser(sub)
    from .knowledge_cli import add_knowledge_parser, handle_knowledge_args
    add_knowledge_parser(sub)
    from .guidance_cli import add_guidance_parser, handle_guidance_args
    add_guidance_parser(sub)
    version_parser = sub.add_parser("version", help="inspect the executable version and optionally check GitHub")
    version_sub = version_parser.add_subparsers(dest="version_command", required=True)
    version_check_parser = version_sub.add_parser("check", help="check installed commit against a GitHub branch (network; read-only)")
    version_check_parser.add_argument("--branch", help="explicit branch to compare (default: installed ref or remote default)")
    for name in ("build", "check"):
        command = sub.add_parser(name)
        command.add_argument("path", nargs="?", default=".", help="Node root, or repository root with --all")
        command.add_argument("--all", action="store_true", help="discover and process every Node in the repository")

    diff_parser = sub.add_parser("diff", help="compare two compiled versions of the same Context Node")
    diff_parser.add_argument("before", help="Node root for the earlier repository snapshot")
    diff_parser.add_argument("after", help="Node root for the later repository snapshot")
    diff_parser.add_argument("--json", action="store_true", help="emit deterministic machine-readable JSON")

    onboard_parser = sub.add_parser("onboard", help="inventory, prepare, review, and accept project onboarding state")
    onboard_sub = onboard_parser.add_subparsers(dest="onboard_command", required=True)

    onboard_init = onboard_sub.add_parser(
        "init",
        help="create the visible onboarding workspace and PLAN before starting STEP 01",
    )
    onboard_init.add_argument("project", nargs="?", default=".", help="project root or repository subtree to onboard (default: current directory)")
    _add_workspace(onboard_init)

    onboard_migrate = onboard_sub.add_parser("migrate", help="preview relocation of one active legacy onboarding run; --apply makes the verified migration")
    onboard_migrate.add_argument("project", nargs="?", default=".", help="selected project/subtree root")
    onboard_migrate.add_argument("--snapshot", help="explicit old Evidence snapshot; required when the active run is ambiguous")
    onboard_migrate.add_argument("--apply", action="store_true", help="copy and verify frozen state, activate short root storage, then retire only verified old files")
    _add_workspace(onboard_migrate)

    close = onboard_sub.add_parser("close", help="preview reviewed closure of a published onboarding run")
    close.add_argument("snapshot", help="selected frozen Evidence snapshot")
    close.add_argument("--step", type=int, choices=(13, 14), required=True)
    _add_workspace(close)
    close.add_argument("--catalog-package", action="append", default=[], help="retained exact legacy catalog package")
    close.add_argument("--apply", action="store_true")
    close.add_argument("--expected", help="exact revision from preview")

    policy = onboard_sub.add_parser("git-policy", help="preview in-place durable onboarding Git policy; no staging")
    policy.add_argument("project", nargs="?", default=".")
    _add_workspace(policy)
    policy.add_argument("--apply", action="store_true")
    policy.add_argument("--expected", help="exact revision from the read-only policy preview")

    onboard_inventory = onboard_sub.add_parser(
        "inventory",
        help="create or refresh the human-reviewed onboarding file inventory CSV",
    )
    onboard_inventory.add_argument("project", nargs="?", default=".", help="project root or repository subtree to onboard (default: current directory)")
    onboard_inventory.add_argument(
        "--directory",
        action="append",
        default=[],
        metavar="PATH",
        help="project-scope-relative directory to inventory; may be repeated (default: whole selected project/subtree)",
    )
    onboard_inventory.add_argument(
        "--rule",
        action="append",
        default=[],
        metavar="GLOB=KIND:HANDLING",
        help="deterministic classification override, for example '*.csv=structured-data:source'; may be repeated",
    )
    _add_workspace(onboard_inventory)

    onboard_prepare = onboard_sub.add_parser(
        "prepare",
        help="freeze reviewed onboarding Evidence; use --inventory for the normal reviewed path",
    )
    onboard_prepare.add_argument("project", nargs="?", default=".", help="project root or repository subtree to onboard (default: current directory)")
    onboard_prepare.add_argument(
        "--inventory",
        metavar="CSV",
        help="reviewed inventory CSV; source/interpret rows become frozen Evidence",
    )
    onboard_prepare.add_argument(
        "--directory",
        action="append",
        default=[],
        metavar="PATH",
        help="inventory scope for externally supplied CSVs; normally remembered from the inventory step",
    )
    _add_workspace(onboard_prepare)
    add_reset_parser(onboard_sub)

    onboard_handoff = onboard_sub.add_parser(
        "handoff",
        help="prepare or refresh one isolated semantic LLM workspace and deterministic ZIP",
    )
    onboard_handoff.add_argument("snapshot", help="root of the prepared content-addressed evidence snapshot")
    onboard_handoff.add_argument("--step", type=int, choices=semantic_handoff_steps(), required=True, help="semantic onboarding step")
    onboard_handoff.add_argument(
        "--refresh",
        action="store_true",
        help="explicitly discard an existing owned handoff (including RESULT.json) and rebuild it",
    )
    _add_workspace(onboard_handoff)

    onboard_handoff_import = onboard_sub.add_parser(
        "handoff-import",
        help="copy one semantic handoff JSON result into the canonical onboarding proposal path",
    )
    onboard_handoff_import.add_argument("snapshot", help="root of the prepared content-addressed evidence snapshot")
    onboard_handoff_import.add_argument("--step", type=int, choices=semantic_handoff_steps(), required=True, help="semantic onboarding step")
    onboard_handoff_import.add_argument(
        "result",
        nargs="?",
        help="external JSON result path; default: <handoff>/.contextcanon-handoff/RESULT.json",
    )
    _add_workspace(onboard_handoff_import)

    onboard_prepare.add_argument(
        "--include",
        action="append",
        default=[],
        metavar="PATH",
        help="legacy explicit Evidence include when --inventory is not used; may be repeated",
    )

    onboard_structure_instruction = onboard_sub.add_parser(
        "structure-instruction",
        help="write the framework-owned coarse structure-discovery instruction for one exact evidence snapshot",
    )
    onboard_structure_instruction.add_argument("snapshot", help="root of the prepared content-addressed evidence snapshot")
    onboard_structure_instruction.add_argument(
        "--catalog-package",
        action="append",
        default=[],
        metavar="PATH",
        help="verified immutable reusable Source package offered to the structure reviewer; may be repeated",
    )
    _add_workspace(onboard_structure_instruction)
    onboard_structure_instruction.add_argument(
        "--stdout",
        action="store_true",
        help="emit the instruction to stdout instead of creating/updating the visible onboarding workspace",
    )

    onboard_structure_validate = onboard_sub.add_parser(
        "structure-validate",
        help="validate a coarse onboarding structure proposal against one exact evidence snapshot",
    )
    onboard_structure_validate.add_argument("snapshot", help="root of the prepared content-addressed evidence snapshot")
    onboard_structure_validate.add_argument(
        "proposal",
        nargs="?",
        help="JSON onboarding structure proposal (default: <workspace>/STEP-04b-structure-proposal.json)",
    )
    _add_workspace(onboard_structure_validate)

    onboard_structure_review = onboard_sub.add_parser(
        "structure-review",
        help="create or validate the human-editable Markdown structure review for one validated structure proposal",
    )
    onboard_structure_review.add_argument("snapshot", help="root of the prepared content-addressed evidence snapshot")
    onboard_structure_review.add_argument(
        "proposal",
        nargs="?",
        help="validated JSON onboarding structure proposal (default: <workspace>/STEP-04b-structure-proposal.json)",
    )
    onboard_structure_review.add_argument(
        "structure",
        nargs="?",
        help="human-editable structure Markdown file (default: <workspace>/STEP-05-structure.md)",
    )
    _add_workspace(onboard_structure_review)

    onboard_structure_preview = onboard_sub.add_parser(
        "structure-preview",
        help="preview existing protected Nodes and missing Node skeletons from the edited structure",
    )
    onboard_structure_preview.add_argument("snapshot", help="root of the prepared content-addressed evidence snapshot")
    _add_workspace(onboard_structure_preview)
    onboard_structure_preview.add_argument("--project", metavar="PATH", help="target Git repository root (default: infer from snapshot)")

    onboard_structure_materialize = onboard_sub.add_parser(
        "structure-materialize",
        help="explicitly create only missing Context Node skeletons from the edited structure",
    )
    onboard_structure_materialize.add_argument("snapshot", help="root of the prepared content-addressed evidence snapshot")
    _add_workspace(onboard_structure_materialize)
    onboard_structure_materialize.add_argument("--project", metavar="PATH", help="target Git repository root (default: infer from snapshot)")

    onboard_reusable_contexts = onboard_sub.add_parser(
        "reusable-contexts",
        help="create or validate the human reusable-Context Catalog and assignment gate",
    )
    onboard_reusable_contexts.add_argument("snapshot", help="root of the prepared content-addressed evidence snapshot")
    _add_workspace(onboard_reusable_contexts)
    _add_structure_inputs(onboard_reusable_contexts)

    onboard_placement_instruction = onboard_sub.add_parser(
        "placement-instruction",
        help="write the framework-owned second-pass content-placement instruction bound to the edited structure",
    )
    onboard_placement_instruction.add_argument("snapshot", help="root of the prepared content-addressed evidence snapshot")
    _add_workspace(onboard_placement_instruction)
    _add_structure_inputs(onboard_placement_instruction)
    onboard_placement_instruction.add_argument(
        "--catalog-package",
        action="append",
        default=[],
        metavar="PATH",
        help="verified immutable reusable Source package offered to the placement reviewer; may be repeated",
    )
    onboard_placement_instruction.add_argument(
        "--stdout",
        action="store_true",
        help="emit the instruction to stdout instead of writing <workspace>/STEP-08a-placement-instruction.md",
    )

    onboard_placement_validate = onboard_sub.add_parser(
        "placement-validate",
        help="validate one content-placement proposal against frozen Evidence, edited structure, and exact Source catalog",
    )
    onboard_placement_validate.add_argument("snapshot", help="root of the prepared content-addressed evidence snapshot")
    onboard_placement_validate.add_argument(
        "proposal",
        nargs="?",
        help="placement proposal JSON (default: <workspace>/STEP-08b-placement-proposal.json)",
    )
    _add_workspace(onboard_placement_validate)
    _add_structure_inputs(onboard_placement_validate)
    onboard_placement_validate.add_argument(
        "--catalog-package",
        action="append",
        default=[],
        metavar="PATH",
        help="same exact immutable Source package catalog shown to the placement reviewer; may be repeated",
    )

    onboard_placement_review = onboard_sub.add_parser(
        "placement-review",
        help="write an evidence-rich Markdown review of a validated content-placement proposal",
    )
    onboard_placement_review.add_argument("snapshot", help="root of the prepared content-addressed evidence snapshot")
    onboard_placement_review.add_argument(
        "proposal",
        nargs="?",
        help="placement proposal JSON (default: <workspace>/STEP-08b-placement-proposal.json)",
    )
    _add_workspace(onboard_placement_review)
    _add_structure_inputs(onboard_placement_review)
    onboard_placement_review.add_argument(
        "--catalog-package",
        action="append",
        default=[],
        metavar="PATH",
        help="same exact immutable Source package catalog shown to the placement reviewer; may be repeated",
    )
    onboard_placement_review.add_argument(
        "--review",
        metavar="PATH",
        help="human-editable placement Markdown (default: <workspace>/STEP-10-placement.md)",
    )
    onboard_placement_review.add_argument(
        "--owner-source",
        action="append",
        default=[],
        metavar="TARGET_NODE_KEY=SOURCE_NODE_ID",
        help="explicitly select one exact catalog Source as owner design input when creating a new review; may be repeated",
    )

    for command_name, command_help in (
        ("placement-preview", "preview exact reviewed placement publication without changing project files"),
        ("placement-publish", "explicitly publish one complete reviewed placement into existing Context Nodes"),
    ):
        command = onboard_sub.add_parser(command_name, help=command_help)
        command.add_argument("snapshot", help="root of the prepared content-addressed evidence snapshot")
        command.add_argument(
            "proposal", nargs="?", help="placement proposal JSON (default: <workspace>/STEP-08b-placement-proposal.json)"
        )
        _add_workspace(command)
        _add_structure_inputs(command)
        command.add_argument(
            "--catalog-package",
            action="append",
            default=[],
            metavar="PATH",
            help="same exact immutable Source catalog used for placement review; may be repeated",
        )
        command.add_argument(
            "--review", metavar="PATH", help="human-edited placement Markdown (default: <workspace>/STEP-10-placement.md)"
        )
        command.add_argument(
            "--project", metavar="PATH", help="target Git repository root (default: infer from snapshot)"
        )
        if command_name == "placement-publish":
            command.add_argument(
                "--acceptance",
                metavar="PATH",
                help="exact machine acceptance record (default: <snapshot>/placement-acceptance.json)",
            )

    onboard_instruction = onboard_sub.add_parser(
        "instruction",
        help="render the legacy framework-owned semantic instruction for one exact evidence snapshot",
    )
    onboard_instruction.add_argument("snapshot", help="root of the prepared content-addressed evidence snapshot")
    onboard_instruction.add_argument(
        "--catalog-package",
        action="append",
        default=[],
        metavar="PATH",
        help="verified immutable reusable Source package offered to the semantic reviewer; may be repeated",
    )

    onboard_validate = onboard_sub.add_parser(
        "validate",
        help="validate a legacy semantic onboarding proposal against one exact evidence snapshot",
    )
    onboard_validate.add_argument("snapshot", help="root of the prepared content-addressed evidence snapshot")
    onboard_validate.add_argument("proposal", help="JSON onboarding proposal to validate")

    onboard_review = onboard_sub.add_parser(
        "review",
        help="create or inspect the human decision file for one validated legacy onboarding proposal",
    )
    onboard_review.add_argument("snapshot", help="root of the prepared content-addressed evidence snapshot")
    onboard_review.add_argument("proposal", help="validated JSON onboarding proposal")
    onboard_review.add_argument("review", help="human-editable onboarding review JSON file")
    onboard_review.add_argument("--node-name", help="canonical Node name; required only when creating a new review file")
    onboard_review.add_argument("--node-id", help="stable Node ID; defaults to a fresh UUID when the review is created")
    onboard_review.add_argument(
        "--node-version",
        default="0.1.0",
        help="initial canonical Node version when creating the review (default: 0.1.0)",
    )

    onboard_accept = onboard_sub.add_parser(
        "accept",
        help="explicitly publish a fully reviewed legacy proposal as the first canonical Context Node",
    )
    onboard_accept.add_argument("snapshot", help="root of the prepared content-addressed evidence snapshot")
    onboard_accept.add_argument("proposal", help="validated JSON onboarding proposal")
    onboard_accept.add_argument("review", help="completed onboarding review JSON file")
    onboard_accept.add_argument("--project", default=".", help="target onboarding project/subtree root (default: current directory)")
    onboard_accept.add_argument(
        "--catalog-package",
        action="append",
        default=[],
        metavar="PATH",
        help="exact immutable Source package for an accepted existing-source finding; may be repeated",
    )
    onboard_accept.add_argument(
        "--source-locator",
        action="append",
        default=[],
        metavar="ITEM_ID=LOCATOR",
        help="visible Source provenance/update locator for an accepted existing-source finding; may be repeated",
    )

    author_parser = sub.add_parser("author", help="write ordinary Rule/Topic authoring with stable IDs allocated by ContextCanon")
    author_sub = author_parser.add_subparsers(dest="author_command", required=True)
    author_rule = author_sub.add_parser("rule", help="add one Rule to CONTEXT.src.md and allocate its stable ID")
    author_rule.add_argument("path", nargs="?", default=".", help="Context Node root (default: current directory)")
    author_rule.add_argument("--group", default="General", help="Rule group heading (default: General)")
    author_rule.add_argument("--title", required=True, help="short human-facing Rule title")
    author_rule.add_argument("--statement", required=True, help="Rule statement")
    author_rule.add_argument("--why", required=True, help="Rule rationale")

    author_topic = author_sub.add_parser("topic", help="add one Topic to CONTEXT.src.md and allocate its stable ID")
    author_topic.add_argument("path", nargs="?", default=".", help="Context Node root (default: current directory)")
    author_topic.add_argument("--title", required=True, help="short human-facing Topic title")
    author_topic.add_argument("--condition", required=True, help="when this deeper context applies")
    author_topic.add_argument("--required-resource", action="append", default=[], metavar="PATH", help="required Resource target; may be repeated")
    author_topic.add_argument("--optional-resource", action="append", default=[], metavar="PATH", help="optional Resource target; may be repeated")
    author_topic.add_argument("--required-node", action="append", default=[], metavar="PATH", help="required Context Node navigation target; may be repeated")
    author_topic.add_argument("--optional-node", action="append", default=[], metavar="PATH", help="optional Context Node navigation target; may be repeated")

    propagate_parser = sub.add_parser(
        "propagate",
        help="review downstream Parent updates top-down; each changed edge remains an explicit acceptance",
    )
    propagate_parser.add_argument(
        "path", nargs="?", default=".",
        help="starting Context Node; with --all any path inside the repository (default: current directory)",
    )
    propagate_parser.add_argument(
        "--all", action="store_true",
        help="broaden review scope to every semantic Parent edge in the repository",
    )
    propagate_parser.add_argument(
        "--verbose", action="store_true",
        help="show technical identities, package fingerprints and full review guidance by default",
    )
    propagate_mode = propagate_parser.add_mutually_exclusive_group()
    propagate_mode.add_argument(
        "--yes", action="store_true",
        help="accept each displayed changed Parent edge without interactive confirmation (controlled automation)",
    )
    propagate_mode.add_argument(
        "--status", action="store_true",
        help="read-only check for pending normative Parent propagation; exit 1 when updates are pending",
    )

    versions_parser = sub.add_parser("versions", help="inspect retained Node versions or migrate legacy package stores")
    versions_sub = versions_parser.add_subparsers(dest="versions_command", required=True)
    versions_list = versions_sub.add_parser("list", help="show retained versions and their current consumers")
    versions_list.add_argument("path", nargs="?", default=".")
    versions_migrate = versions_sub.add_parser("migrate", help="preview legacy package relocation (explicit --apply performs it)")
    versions_migrate.add_argument("path", nargs="?", default=".")
    versions_migrate.add_argument("--apply", action="store_true", help="verify, share and relocate legacy accepted packages")

    repair = versions_sub.add_parser("recover-file", help="verify a retained package with one explicit donor")
    repair.add_argument("path", type=Path, help="retained version directory")
    repair.add_argument("artifact", help="exact manifest-relative artifact path")
    repair.add_argument("--donor", required=True, type=Path)
    repair.add_argument("--apply", action="store_true")
    repair.add_argument("--expected", help="exact revision from preview")

    parent_parser = sub.add_parser("parent", help="review and explicitly accept a newer semantic Parent snapshot")
    parent_sub = parent_parser.add_subparsers(dest="parent_command", required=True)
    parent_review = parent_sub.add_parser("review", help="compile one live Parent explicitly and review its immutable candidate snapshot")
    parent_review.add_argument("parent_id", nargs="?", help="Parent Node ID; optional when the Child has exactly one Parent")
    parent_review.add_argument("--node", default=".", help="child Context Node root (default: current directory)")
    parent_accept = parent_sub.add_parser("accept", help="accept exactly the reviewed snapshot for one Parent")
    parent_accept.add_argument("parent_id", nargs="?", help="Parent Node ID; optional when the Child has exactly one Parent")
    parent_accept.add_argument("--node", default=".", help="child Context Node root (default: current directory)")
    parent_propagate = parent_sub.add_parser("propagate", help="explicit Parent-oriented form of guided downstream propagation")
    parent_propagate.add_argument("path", nargs="?", default=".", help="starting Context Node; with --all any path inside the repository")
    parent_propagate.add_argument("--all", action="store_true", help="broaden review scope to every semantic Parent edge in the repository")
    parent_propagate.add_argument(
        "--verbose", action="store_true",
        help="show technical review details by default (equivalent to propagate --verbose)",
    )
    parent_propagate_mode = parent_propagate.add_mutually_exclusive_group()
    parent_propagate_mode.add_argument("--yes", action="store_true", help="accept each displayed changed Parent edge without interactive confirmation (controlled automation)")
    parent_propagate_mode.add_argument("--status", action="store_true", help="read-only check for pending normative Parent propagation; exit 1 when updates are pending")

    resource_parser = sub.add_parser(
        "resource",
        help="inspect, register, move, and reconcile stable Topic Resources",
    )
    resource_sub = resource_parser.add_subparsers(dest="resource_command", required=True)

    resource_list = resource_sub.add_parser(
        "list",
        help="list direct Topic Resources with stable IDs, paths, owning Nodes, and Topic uses",
    )
    resource_list.add_argument("path", nargs="?", default=".", help="path inside the Git repository")
    resource_list.add_argument("--json", action="store_true", help="emit deterministic machine-readable JSON")

    resource_register = resource_sub.add_parser(
        "register",
        help="explicitly add stable IDs to path-only Topic Resources in the repository",
    )
    resource_register.add_argument("path", nargs="?", default=".", help="path inside the Git repository")

    resource_status = resource_sub.add_parser(
        "status",
        help="show Resource changes and exact-hash rename candidates without mutating anything",
    )
    resource_status.add_argument("path", nargs="?", default=".", help="path inside the Git repository")
    resource_status.add_argument("--json", action="store_true", help="emit deterministic machine-readable JSON")
    resource_status.add_argument("--all", action="store_true", help="include clean Resources in human output")

    for move_name in ("move", "mv"):
        resource_move = resource_sub.add_parser(
            move_name,
            help="move one existing Resource and update every affected ContextCanon locator atomically",
        )
        resource_move.add_argument("old", help="current Resource path, relative to the current directory or absolute")
        resource_move.add_argument("new", help="new Resource path, relative to the current directory or absolute")

    resource_reconcile = resource_sub.add_parser(
        "reconcile",
        help="interactively reconcile externally moved Resources using exact previous bytes",
    )
    resource_reconcile.add_argument("path", nargs="?", default=".", help="path inside the Git repository")
    resource_reconcile.add_argument(
        "--yes",
        action="store_true",
        help="accept every unambiguous exact-hash move without interactive confirmation",
    )

    source_parser = sub.add_parser("source", help="discover, review, and explicitly accept immutable Source packages")
    source_sub = source_parser.add_subparsers(dest="source_command", required=True)
    source_list = source_sub.add_parser("list", help="list Context imports by Parent/Reference relationship, stable ID and discovery configuration")
    source_list.add_argument("--node", default=".", help="consumer Context Node root (default: current directory)")
    source_normalize = source_sub.add_parser(
        "normalize",
        help="make legacy implicit Source-to-Parent relationships explicit without changing semantics",
    )
    source_normalize.add_argument("path", nargs="?", default=".", help="Context Node or repository root (default: current directory)")
    source_normalize.add_argument("--all", action="store_true", help="normalize every Context Node in the repository")
    source_adopt = source_sub.add_parser("adopt", help="adopt one exact local package and register its local repository centrally")
    source_adopt.add_argument("package", help="local root of the exact published Source package Node")
    source_adopt.add_argument("--node", default=".", help="consumer Context Node root (default: current directory)")
    source_fetch = source_sub.add_parser("fetch", help="fetch a Source candidate from central configuration or legacy inline transport")
    source_fetch.add_argument("source", help="Source name or stable Node ID")
    source_fetch.add_argument("--node", default=".", help="consumer Context Node root (default: current directory)")
    source_fetch.add_argument("--ref", help="one-off Git discovery ref/branch/commit; does not rewrite accepted or central configuration")
    source_update = source_sub.add_parser("update", help="fetch, review and optionally accept one Source in a single human-scale flow")
    source_update.add_argument("source", help="Source name or stable Node ID")
    source_update.add_argument("--node", default=".", help="consumer Context Node root (default: current directory)")
    source_update.add_argument("--ref", help="one-off Git discovery ref/branch/commit")
    source_update.add_argument("--yes", action="store_true", help="accept the displayed Source diff without interactive confirmation")
    source_review = source_sub.add_parser("review", help="diff and structurally validate a Source candidate")
    source_review.add_argument("source", help="Source name or stable Node ID")
    source_review.add_argument("candidate", help="local root of the candidate immutable package")
    source_review.add_argument("--node", default=".", help="consumer Context Node root (default: current directory)")
    source_accept = source_sub.add_parser("accept", help="accept exactly a previously reviewed Source candidate")
    source_accept.add_argument("source", help="Source name or stable Node ID")
    source_accept.add_argument("candidate", help="local root of the reviewed immutable package")
    source_accept.add_argument("--node", default=".", help="consumer Context Node root (default: current directory)")

    config_parser = sub.add_parser("config", help=f"inspect the central {CONFIG_FILENAME} operational configuration")
    config_sub = config_parser.add_subparsers(dest="config_command", required=True)
    config_show = config_sub.add_parser("show", help="validate and print the central project configuration")
    config_show.add_argument("path", nargs="?", default=".", help="repository root or path inside it")

    args = parser.parse_args(argv)

    try:
        if args.command == "guidance":
            return handle_guidance_args(args)
        if args.command == "knowledge":
            return handle_knowledge_args(args)
        if args.command == "work":
            return handle_work_args(args)
        if args.command == "artifact":
            return handle_artifact_args(args)
        if args.command == "reconcile":
            return handle_reconciliation_args(args)
        if args.command == "durable":
            return handle_durable_args(args)
        if args.command == "library":
            return handle_library_args(args)
        if args.command == "gui":
            return handle_gui_args(args)
        if args.command == "context":
            return handle_consumption_args(args)
        if args.command == "graph":
            return handle_graph_args(args)
        if args.command == "typed":
            return handle_domain_args(args)
        if args.command == "version":
            from .version_check import check_remote_version
            result = check_remote_version(branch=args.branch)
            print(result.render(), end="")
            return result.exit_code

        if args.command not in {"diff"}:
            _legacy_cli_guard(args)

        if args.command == "diff":
            before = _compile_one(Path(args.before))
            after = _compile_one(Path(args.after))
            result = diff_compiled(before, after)
            print(result.to_json() if args.json else render_diff(result), end="")
            return 1 if not result.is_empty else 0

        if args.command == "onboard":
            snapshot = Path(args.snapshot) if getattr(args, "snapshot", None) else None

            if args.onboard_command == "migrate":
                import json
                from .onboarding_migration import migrate_onboarding
                result = migrate_onboarding(Path(args.project), snapshot=Path(args.snapshot) if args.snapshot else None,
                                            workspace=_workspace_path(args.workspace), apply=args.apply)
                print(json.dumps(result, ensure_ascii=False, indent=2))
                if not args.apply:
                    print("Preview only. Rerun with --apply to migrate these verified inputs.")
                elif result.get("workspace"):
                    print(f"Continue with {result['workspace']}/PLAN.md; reviews and frozen inputs are unchanged.")
                return 0

            if args.onboard_command == "close":
                import json
                from .onboarding_closure import provisional_close
                from .onboarding_full_closure import full_close
                close_run = provisional_close if args.step == 13 else full_close
                result = close_run(snapshot, workspace=_workspace_path(args.workspace),
                                           catalog=tuple(Path(p) for p in args.catalog_package),
                                           apply=args.apply, expected=args.expected)
                print(json.dumps(result, ensure_ascii=False, indent=2))
                return 0

            if args.onboard_command == "git-policy":
                import json
                from .onboarding_git_policy import update_policy
                from .onboarding_storage import default_workspace
                project = Path(args.project).resolve()
                result = update_policy(project, _workspace_path(args.workspace) or default_workspace(project),
                                       apply=args.apply, expected=args.expected)
                print(json.dumps(result, ensure_ascii=False, indent=2))
                return 0

            if args.onboard_command == "init":
                project = Path(args.project).resolve()
                workspace = open_inventory_workspace(project, _workspace_path(args.workspace))
                print(f"ContextCanon onboarding workspace ready: {workspace.root}")
                print("Git policy: active onboarding Evidence and human records are Git-visible; only reproducible handoff/candidate scratch is ignored. Review and commit explicitly.")
                print(f"Open {workspace.plan_path} and continue from STEP 01.")
                return 0

            if args.onboard_command == "inventory":
                project = Path(args.project).resolve()
                workspace = open_inventory_workspace(project, _workspace_path(args.workspace))
                refreshed = refresh_inventory(
                    project,
                    workspace.inventory_path,
                    directories=args.directory,
                    rule_specs=args.rule,
                )
                counts = refreshed.counts
                print(f"wrote onboarding inventory {refreshed.csv_path}")
                print(f"Inventory scope: {', '.join(refreshed.directories)}")
                print(f"Files listed for review: {len(refreshed.rows)}")
                if refreshed.omitted_source_code:
                    print(f"Source-code files omitted by default: {refreshed.omitted_source_code}")
                print(
                    "File status: "
                    + ", ".join(f"{name}={counts.get(name, 0)}" for name in ("new", "changed", "missing", "unchanged"))
                )
                print(f"Next: open {workspace.plan_path} and continue STEP 02 there.")
                return 0

            if args.onboard_command == "prepare":
                if args.inventory is not None and args.include:
                    raise ContextCanonError("--inventory cannot be combined with legacy --include")
                if args.inventory is not None:
                    prepared, selection = prepare_from_inventory(
                        Path(args.project),
                        Path(args.inventory),
                        directories=args.directory,
                    )
                    workspace = open_inventory_workspace(prepared.project_root, _workspace_path(args.workspace))
                    if selection.csv_path != workspace.inventory_path.resolve():
                        workspace.inventory_path.write_bytes(selection.csv_path.read_bytes())
                    snapshot_workspace = open_onboarding_workspace(
                        prepared.snapshot_root,
                        workspace.root,
                        create=True,
                    )
                    update_workspace_checkpoint(
                        snapshot_workspace,
                        prepared.snapshot_root,
                        stage="evidence prepared",
                        next_action=(
                            f"Run `contextcanon onboard structure-instruction "
                            f"{prepared.snapshot_root.relative_to(prepared.project_root).as_posix()}` "
                            "to begin STEP 04."
                        ),
                    )
                    inventory_counts: dict[str, int] = {}
                    for row in selection.rows:
                        inventory_counts[row.handling] = inventory_counts.get(row.handling, 0) + 1
                else:
                    prepared = prepare_onboarding_evidence(Path(args.project), explicit_paths=args.include)
                    from .onboarding_git_policy import ensure_policy
                    from .onboarding_storage import default_workspace
                    ensure_policy(prepared.project_root, _workspace_path(args.workspace) or default_workspace(prepared.project_root))
                    inventory_counts = {}
                label = str(prepared.snapshot_root)
                print(f"prepared onboarding evidence {prepared.evidence_digest}")
                print(f"Evidence snapshot: {label}")
                print(f"Included files: {len(prepared.included)}")
                print(f"Excluded candidates: {len(prepared.excluded)}")
                if inventory_counts:
                    print(
                        "Inventory handling: "
                        + ", ".join(f"{name}={inventory_counts[name]}" for name in sorted(inventory_counts))
                    )
                    print("Durable inventory restore state (keep in Git):")
                    from .onboarding_storage import scope_root
                    print(f"  {scope_root(prepared.project_root) / 'inventory-state.json'}")
                    print(f"  {scope_root(prepared.project_root) / 'inventory-acceptance.json'}")
                return 0

            if args.onboard_command == "reset":
                result = handle_reset_args(args)
                print(f"reset onboarding from STEP {result['from_step']}")
                print(f"Journal records reversed: {result['journal_records_reversed']}")
                print(f"Project files restored/removed: {len(result['project_files_restored_or_removed'])}")
                print(f"Workspace files removed: {len(result['workspace_files_removed'])}")
                print(f"Frozen Evidence: {'preserved' if result['evidence_preserved'] else 'discarded'}")
                machine_removed = result.get("machine_state_removed", [])
                if machine_removed:
                    print(f"Onboarding machine-state entries removed: {len(machine_removed)}")
                if result.get("gitignore_block_removed"):
                    print("Managed onboarding .gitignore block: removed")
                print(result["next_action"])
                return 0

            if args.onboard_command == "handoff":
                workspace = open_onboarding_workspace(snapshot, _workspace_path(args.workspace), create=False)
                handoff = build_semantic_handoff(
                    snapshot,
                    workspace.root,
                    step=args.step,
                    refresh=args.refresh,
                )
                verb = "created" if handoff.created else "verified"
                print(f"{verb} semantic handoff STEP {args.step:02d}: {handoff.root}")
                print(f"LLM PLAN: {handoff.root / HANDOFF_CONTROL_DIR / HANDOFF_PLAN_NAME}")
                print(f"ZIP: {handoff.zip_path}")
                print(f"Handoff digest: {handoff.handoff_digest}")
                print(
                    f"Next: open the handoff directory as its own project or upload the ZIP, "
                    f"then tell the model to follow {HANDOFF_CONTROL_DIR}/{HANDOFF_PLAN_NAME}."
                )
                return 0

            if args.onboard_command == "handoff-import":
                workspace = open_onboarding_workspace(snapshot, _workspace_path(args.workspace), create=False)
                handoff = import_semantic_handoff_result(
                    snapshot,
                    workspace.root,
                    step=args.step,
                    result_path=Path(args.result) if args.result is not None else None,
                )
                print(f"imported semantic handoff STEP {args.step:02d} result")
                print(f"Canonical proposal: {handoff.canonical_result_path}")
                next_command = handoff_spec(args.step).validator_command
                print(f"Next: contextcanon onboard {next_command} {_snapshot_cli(snapshot)}")
                return 0

            if args.onboard_command == "structure-instruction":
                instruction = build_onboarding_structure_instruction(
                    snapshot,
                    catalog_package_roots=(Path(path) for path in args.catalog_package),
                )
                if args.stdout:
                    if args.workspace is not None:
                        raise ContextCanonError("--workspace cannot be combined with --stdout")
                    print(instruction.text, end="")
                    print(f"contextcanon onboarding structure instruction digest: {instruction.instruction_digest}", file=sys.stderr)
                    return 0
                workspace = open_onboarding_workspace(snapshot, _workspace_path(args.workspace), create=True)
                from .onboarding_git_policy import ensure_policy
                from .onboarding import project_root_from_snapshot
                ensure_policy(project_root_from_snapshot(snapshot), workspace.root)
                write_utf8(workspace.structure_instruction_path, instruction.text)
                handoff = build_semantic_handoff(
                    snapshot,
                    workspace.root,
                    step=4,
                    instruction_path=workspace.structure_instruction_path,
                )
                print(f"wrote onboarding structure instruction {workspace.structure_instruction_path}")
                print(f"Instruction digest: {instruction.instruction_digest}")
                print(f"Evidence snapshot: {instruction.evidence_digest}")
                print(f"Semantic handoff workspace: {handoff.root}")
                print(f"Semantic handoff ZIP: {handoff.zip_path}")
                print(f"Expected LLM output: {handoff.result_path}")
                print(f"Canonical proposal after import: {workspace.structure_proposal_path}")
                update_workspace_checkpoint(
                    workspace, snapshot,
                    stage="structure instruction ready",
                    source_catalog=_catalog_labels(instruction.catalog_packages),
                    source_catalog_inputs=tuple(args.catalog_package),
                    next_action=(
                        f"Open `{handoff.root}` as a separate agent project (or upload `{handoff.zip_path}`) and tell the model "
                        f"to follow `{HANDOFF_CONTROL_DIR}/{HANDOFF_PLAN_NAME}`. Then run "
                        f"`contextcanon onboard handoff-import {_snapshot_cli(snapshot)} --step 4` followed by "
                        f"`contextcanon onboard structure-validate {_snapshot_cli(snapshot)}`."
                    ),
                )
                return 0

            if args.onboard_command == "structure-validate":
                if args.proposal is None:
                    workspace = open_onboarding_workspace(snapshot, _workspace_path(args.workspace), create=False)
                    proposal_path = workspace.structure_proposal_path
                else:
                    proposal_path = Path(args.proposal)
                proposal = load_onboarding_structure_proposal(proposal_path, snapshot)
                print(f"validated onboarding structure proposal {proposal.proposal_digest}")
                print(f"Proposal file: {proposal_path}")
                print(f"Evidence snapshot: {proposal.evidence_digest}")
                print(f"Proposed Nodes: {len(proposal.nodes)}")
                print(f"Knowledge bodies: {len(proposal.knowledge_bodies)}")
                print(f"Source reuses: {len(proposal.source_reuses)}")
                if args.proposal is None:
                    update_workspace_checkpoint(
                        workspace, snapshot,
                        stage="structure proposal validated",
                        next_action=f"Run `contextcanon onboard structure-review {_snapshot_cli(snapshot)}` and edit `STEP-05-structure.md`.",
                    )
                return 0

            if args.onboard_command == "structure-review":
                workspace = None
                if args.proposal is None or args.structure is None:
                    workspace = open_onboarding_workspace(snapshot, _workspace_path(args.workspace), create=False)
                proposal_path = Path(args.proposal) if args.proposal is not None else workspace.structure_proposal_path
                structure_path = Path(args.structure) if args.structure is not None else workspace.structure_path
                plan, proposal, _, created = create_or_load_structure_markdown(snapshot, proposal_path, structure_path)
                verb = "created" if created else "loaded"
                print(f"{verb} onboarding structure {plan.structure_digest}")
                print(f"Structure file: {structure_path}")
                print(f"Structure proposal: {proposal.proposal_digest}")
                print(f"Nodes in edited tree: {len(plan.nodes)}")
                if workspace is not None:
                    update_workspace_checkpoint(
                        workspace, snapshot,
                        stage="human structure validated",
                        structure_digest=plan.structure_digest,
                        next_action=f"Run `contextcanon onboard structure-preview {_snapshot_cli(snapshot)}`.",
                    )
                return 0

            if args.onboard_command in {"structure-preview", "structure-materialize"}:
                workspace = open_onboarding_workspace(snapshot, _workspace_path(args.workspace), create=False)
                project = Path(args.project) if args.project is not None else None
                preview = preview_structure_materialization(
                    snapshot,
                    workspace.structure_proposal_path,
                    workspace.structure_path,
                    project_root=project,
                )
                text = render_structure_materialization_preview(preview)
                write_utf8(workspace.structure_preview_path, text)
                print(f"wrote structure materialization preview {workspace.structure_preview_path}")
                existing = sum(item.status == "existing" for item in preview.items)
                recovering = sum(item.status == "recover" for item in preview.items)
                missing = sum(item.status == "create" for item in preview.items)
                print(f"Structure digest: {preview.structure_digest}")
                print(f"Existing protected Nodes: {existing}")
                print(f"Root authoring recoveries: {recovering}")
                print(f"Missing Node skeletons: {missing}")
                if args.onboard_command == "structure-preview":
                    next_action = (
                        f"Run `contextcanon onboard structure-materialize {_snapshot_cli(snapshot)}` after reviewing `STEP-06-structure-preview.md`."
                        if missing or recovering else
                        f"Run `contextcanon onboard reusable-contexts {_snapshot_cli(snapshot)}`."
                    )
                    update_workspace_checkpoint(
                        workspace, snapshot, stage="structure previewed",
                        structure_digest=preview.structure_digest, next_action=next_action,
                    )
                    return 0
                created = materialize_structure_skeletons(preview)
                print(f"Materialized Node skeletons: {len(created)}")
                for path in created:
                    print(f"  - {path}")
                update_workspace_checkpoint(
                    workspace, snapshot, stage="structure materialized",
                    structure_digest=preview.structure_digest,
                    next_action=f"Run `contextcanon onboard reusable-contexts {_snapshot_cli(snapshot)}`.",
                )
                return 0

            if args.onboard_command == "reusable-contexts":
                workspace = open_onboarding_workspace(snapshot, _workspace_path(args.workspace), create=False)
                structure_proposal_path = (
                    Path(args.structure_proposal) if args.structure_proposal is not None else workspace.structure_proposal_path
                )
                structure_path = Path(args.structure) if args.structure is not None else workspace.structure_path
                structure_proposal = load_onboarding_structure_proposal(structure_proposal_path, snapshot)
                structure = load_structure_markdown(structure_path, structure_proposal)
                plan, created = refresh_reusable_contexts(
                    workspace.reusable_contexts_path,
                    snapshot,
                    structure_proposal.evidence_digest,
                    structure,
                )
                verb = "created" if created else "validated"
                print(f"{verb} reusable Context setup {plan.review_digest}")
                print(f"Review file: {workspace.reusable_contexts_path}")
                print(f"Catalog Nodes: {len(plan.catalog_packages)} · assignments: {len(plan.assignments)} · complete: {plan.is_complete}")
                # Keep the old machine run-input cache populated for scripting/backward compatibility,
                # but the human PLAN never asks the operator to reconstruct these values.
                remember_run_inputs(
                    snapshot,
                    catalog_inputs=plan.catalog_package_inputs,
                    owner_source_specs=plan.owner_source_specs,
                )
                stage = "reusable contexts accepted" if plan.is_complete else "reusable contexts review"
                next_action = (
                    f"Run `contextcanon onboard placement-instruction {_snapshot_cli(snapshot)}`."
                    if plan.is_complete else
                    f"Edit `{workspace.reusable_contexts_path.name}` (Catalog locations / sparse Assignments / Why), then rerun `contextcanon onboard reusable-contexts {_snapshot_cli(snapshot)}`."
                )
                update_workspace_checkpoint(
                    workspace, snapshot,
                    stage=stage,
                    structure_digest=structure.structure_digest,
                    next_action=next_action,
                )
                return 0

            if args.onboard_command in {
                "placement-instruction",
                "placement-validate",
                "placement-review",
                "placement-preview",
                "placement-publish",
            }:
                workspace = open_onboarding_workspace(snapshot, _workspace_path(args.workspace), create=False)
                structure_proposal_path = (
                    Path(args.structure_proposal) if args.structure_proposal is not None else workspace.structure_proposal_path
                )
                structure_path = Path(args.structure) if args.structure is not None else workspace.structure_path
                catalog = tuple(Path(path) for path in args.catalog_package)
                catalog_inputs = tuple(args.catalog_package)
                explicit_owner = tuple(args.owner_source) if hasattr(args, "owner_source") else ()
                owner_source_whys: dict[str, str] = {}
                owner_source_relationships = {}
                preaccepted_owner_sources = False
                accepted_reusable_assignments = ()

                structure_proposal = load_onboarding_structure_proposal(structure_proposal_path, snapshot)
                structure = load_structure_markdown(structure_path, structure_proposal)
                remembered_catalog, remembered_owner = remember_run_inputs(
                    snapshot,
                    catalog_inputs=catalog_inputs,
                    owner_source_specs=explicit_owner,
                )
                if workspace.reusable_contexts_path.is_file():
                    if catalog_inputs or explicit_owner:
                        raise ContextCanonError(
                            "STEP 07 owns reusable Context Imports for this run; "
                            "do not override them with --catalog-package or --owner-source. "
                            "Reset from STEP 07 to change the accepted choices."
                        )
                    reusable = load_accepted_reusable_contexts(
                        workspace.reusable_contexts_path,
                        snapshot,
                        structure_proposal.evidence_digest,
                        structure,
                    )
                    catalog_inputs = reusable.catalog_package_inputs
                    catalog = tuple(Path(path) for path in catalog_inputs)
                    remembered_owner = reusable.owner_source_specs
                    owner_source_whys = reusable.owner_source_whys
                    owner_source_relationships = reusable.owner_source_relationships
                    accepted_reusable_assignments = reusable.assignments
                    preaccepted_owner_sources = True
                elif not catalog_inputs and remembered_catalog:
                    # Legacy/scripting compatibility for an onboarding started before STEP 07 existed.
                    catalog_inputs = remembered_catalog
                    catalog = tuple(Path(path) for path in catalog_inputs)

                if args.onboard_command == "placement-instruction":
                    instruction = build_onboarding_placement_instruction(
                        snapshot,
                        structure_proposal_path,
                        structure_path,
                        catalog_package_roots=catalog,
                        accepted_reusable_assignments=accepted_reusable_assignments,
                    )
                    if args.stdout:
                        if args.workspace is not None:
                            raise ContextCanonError("--workspace cannot be combined with --stdout")
                        print(instruction.text, end="")
                        print(f"contextcanon onboarding placement instruction digest: {instruction.instruction_digest}", file=sys.stderr)
                        return 0
                    write_utf8(workspace.placement_instruction_path, instruction.text)
                    handoff = build_semantic_handoff(
                        snapshot,
                        workspace.root,
                        step=8,
                        instruction_path=workspace.placement_instruction_path,
                    )
                    print(f"wrote onboarding placement instruction {workspace.placement_instruction_path}")
                    print(f"Instruction digest: {instruction.instruction_digest}")
                    print(f"Evidence snapshot: {instruction.evidence_digest}")
                    print(f"Structure digest: {instruction.structure_digest}")
                    print(f"Semantic handoff workspace: {handoff.root}")
                    print(f"Semantic handoff ZIP: {handoff.zip_path}")
                    print(f"Expected LLM output: {handoff.result_path}")
                    print(f"Canonical proposal after import: {workspace.placement_proposal_path}")
                    update_workspace_checkpoint(
                        workspace, snapshot, stage="placement instruction ready",
                        structure_digest=instruction.structure_digest,
                        source_catalog=_catalog_labels(instruction.catalog_packages),
                        source_catalog_inputs=catalog_inputs,
                        next_action=(
                            f"Open `{handoff.root}` as a separate agent project (or upload `{handoff.zip_path}`) and tell the model "
                            f"to follow `{HANDOFF_CONTROL_DIR}/{HANDOFF_PLAN_NAME}`. Then run "
                            f"`contextcanon onboard handoff-import {_snapshot_cli(snapshot)} --step 8` followed by "
                            f"`contextcanon onboard placement-validate {_snapshot_cli(snapshot)}`."
                        ),
                    )
                    return 0

                proposal_path = Path(args.proposal) if args.proposal is not None else workspace.placement_proposal_path
                proposal = load_onboarding_placement_proposal(
                    proposal_path,
                    snapshot,
                    structure_proposal_path,
                    structure_path,
                    catalog_package_roots=catalog,
                )
                if args.onboard_command == "placement-validate":
                    print(f"validated onboarding placement proposal {proposal.proposal_digest}")
                    print(f"Proposal file: {proposal_path}")
                    print(f"Evidence snapshot: {proposal.evidence_digest}")
                    print(f"Structure digest: {proposal.structure_digest}")
                    print(f"Placement items: {len(proposal.items)}")
                    print(f"Source edits: {len(proposal.source_edits)}")
                    print(f"Source reuses: {len(proposal.source_reuses)}")
                    update_workspace_checkpoint(
                        workspace, snapshot, stage="placement proposal validated",
                        structure_digest=proposal.structure_digest,
                        placement_proposal_digest=proposal.proposal_digest,
                        source_catalog=_catalog_labels(proposal.catalog_packages),
                        source_catalog_inputs=catalog_inputs,
                        next_action=(
                            f"Run `contextcanon onboard placement-review {_snapshot_cli(snapshot)}`. "
                            "Reusable Context relationships were already accepted in STEP 07; no Source IDs need to be typed here."
                        ),
                    )
                    return 0

                review_path = Path(args.review) if args.review is not None else workspace.placement_path
                if args.onboard_command == "placement-review":
                    owner_for_review = _owner_specs_for_review(review_path, explicit_owner, remembered_owner)
                    review, created = create_or_load_placement_review(
                        review_path,
                        proposal,
                        snapshot,
                        owner_source_specs=owner_for_review,
                        owner_source_whys=owner_source_whys,
                        owner_source_relationships=owner_source_relationships,
                        preaccepted_owner_sources=preaccepted_owner_sources,
                    )
                    if preaccepted_owner_sources:
                        validate_step07_imports(review, accepted_reusable_assignments)
                    verb = "created" if created else "loaded"
                    write_utf8(
                        workspace.placement_audit_path,
                        render_placement_source_audit(proposal, review, snapshot, review_filename=review_path.name),
                    )
                    print(f"{verb} onboarding placement review {review.review_digest}")
                    print(f"Review file: {review_path}")
                    print(f"Source audit: {workspace.placement_audit_path}")
                    print(f"Items: {len(review.items)} · Source edits: {len(review.source_edits)} · Context Imports: {len(review.sources)} · complete: {review.is_complete}")
                    print()
                    _print_placement_review_progress(review)
                    next_action = (
                        f"Review `{workspace.placement_audit_path.name}` for source-by-source semantic loss, then run `contextcanon onboard placement-preview {_snapshot_cli(snapshot)}` after checking the exact command in PLAN.md."
                        if review.is_complete else
                        f"Inspect `{workspace.placement_audit_path.name}` source-by-source, then use `{workspace.placement_path.name}` as the index and edit its linked finding files under `{workspace.placement_dir_path.name}/`. "
                        f"Set every item/Source-edit/Context-Import Decision to `accept` or `reject`, then rerun `contextcanon onboard placement-review {_snapshot_cli(snapshot)}`; it validates the split human gate, refreshes the index, and regenerates the audit."
                    )
                    update_workspace_checkpoint(
                        workspace, snapshot, stage="human placement review",
                        structure_digest=proposal.structure_digest,
                        placement_proposal_digest=proposal.proposal_digest,
                        placement_review_digest=review.review_digest,
                        placement_review_complete=review.is_complete,
                        source_catalog=_catalog_labels(proposal.catalog_packages),
                        source_catalog_inputs=catalog_inputs,
                        owner_source_specs=explicit_owner or remembered_owner,
                        next_action=next_action,
                    )
                    return 0

                review = load_placement_review(review_path, proposal, snapshot)
                if preaccepted_owner_sources:
                    validate_step07_imports(review, accepted_reusable_assignments)
                project = Path(args.project) if args.project is not None else None
                preview = build_placement_publication_preview(
                    proposal,
                    review,
                    snapshot,
                    catalog_package_roots=catalog,
                    project_root=project,
                )
                write_utf8(workspace.placement_preview_path, render_placement_publication_preview(preview))
                print(f"wrote placement publication preview {workspace.placement_preview_path}")
                print(f"Review: {preview.review_digest} · complete: {preview.review_complete}")
                print(f"Touched Context Nodes: {len(preview.nodes)} · follow-ups: {len(preview.followups)}")
                if args.onboard_command == "placement-preview":
                    next_action = (
                        f"Review `STEP-11-placement-preview.md`, then run `contextcanon onboard placement-publish {_snapshot_cli(snapshot)}`."
                        if preview.review_complete else
                        "Return to the `STEP-10-placement.md` index and its linked finding files, resolve all pending decisions, and preview again."
                    )
                    update_workspace_checkpoint(
                        workspace, snapshot, stage="placement publication previewed",
                        structure_digest=preview.structure_digest,
                        placement_proposal_digest=preview.proposal_digest,
                        placement_review_digest=preview.review_digest,
                        placement_review_complete=preview.review_complete,
                        source_catalog=_catalog_labels(proposal.catalog_packages),
                        source_catalog_inputs=catalog_inputs,
                        next_action=next_action,
                    )
                    return 0

                acceptance_path = (
                    Path(args.acceptance) if args.acceptance is not None else snapshot / "placement-acceptance.json"
                )
                result = publish_placement_review(
                    preview,
                    review,
                    snapshot_root=snapshot,
                    catalog_package_roots=catalog,
                    acceptance_path=acceptance_path,
                )
                write_utf8(workspace.placement_followup_path, render_placement_followups(preview))
                print(f"published reviewed placement {result.review_digest}")
                print(f"Acceptance record: {result.acceptance_path}")
                print(f"Acceptance digest: {result.acceptance_digest}")
                print(f"Changed Context sources: {len(result.changed_sources)}")
                print(f"Follow-up: {workspace.placement_followup_path}")
                update_workspace_checkpoint(
                    workspace, snapshot, stage="placement published",
                    structure_digest=preview.structure_digest,
                    placement_proposal_digest=preview.proposal_digest,
                    placement_review_digest=preview.review_digest,
                    placement_review_complete=True,
                    acceptance_digest=result.acceptance_digest,
                    source_catalog=_catalog_labels(proposal.catalog_packages),
                    source_catalog_inputs=catalog_inputs,
                    next_action=(
                        "Review `STEP-12-placement-followup.md`. Accepted mutable-Markdown Source After transformations were published transactionally with canonical Context; "
                        "ordinary ContextCanon-native project growth now happens by editing the relevant Node sources directly, not by rerunning migration onboarding."
                    ),
                )
                return 0

            if args.onboard_command == "instruction":
                instruction = build_onboarding_instruction(
                    snapshot,
                    catalog_package_roots=(Path(path) for path in args.catalog_package),
                )
                print(instruction.text, end="")
                print(f"contextcanon onboarding instruction digest: {instruction.instruction_digest}", file=sys.stderr)
                return 0

            if args.onboard_command == "validate":
                proposal = load_onboarding_proposal(Path(args.proposal), snapshot)
                print(f"validated onboarding proposal {proposal.proposal_digest}")
                print(f"Evidence snapshot: {proposal.evidence_digest}")
                print(f"Proposal items: {len(proposal.items)}")
                return 0

            if args.onboard_command == "review":
                review, proposal, evidence_snapshot, created = create_or_load_onboarding_review(
                    snapshot,
                    Path(args.proposal),
                    Path(args.review),
                    node_name=args.node_name,
                    node_id=args.node_id,
                    node_version=args.node_version,
                )
                verb = "created" if created else "loaded"
                print(f"{verb} onboarding review {review.review_digest}")
                print(f"Review file: {Path(args.review)}")
                print(render_onboarding_review(review, proposal, evidence_snapshot), end="")
                return 0

            acceptance = accept_onboarding_review(
                snapshot,
                Path(args.proposal),
                Path(args.review),
                Path(args.project),
                catalog_package_roots=(Path(path) for path in args.catalog_package),
                source_locators=parse_source_locator_arguments(args.source_locator),
            )
            print(f"accepted onboarding review {acceptance.acceptance_path.parent.name}")
            print(f"Canonical source: {acceptance.source_path}")
            print(f"Normalized digest: {acceptance.normalized_digest}")
            print(f"Package digest: {acceptance.package_digest}")
            print(f"Acceptance record: {acceptance.acceptance_path}")
            return 0

        if args.command == "resource":
            if args.resource_command in {"move", "mv"}:
                cwd = Path.cwd().resolve()
                repo_root = find_repo_root(cwd)
                old_path = Path(args.old)
                new_path = Path(args.new)
                if not old_path.is_absolute():
                    old_path = cwd / old_path
                if not new_path.is_absolute():
                    new_path = cwd / new_path
                result = move_resource(repo_root, old_path, new_path)
                print(
                    f"moved Resource {result.old_path.relative_to(repo_root).as_posix()} -> "
                    f"{result.new_path.relative_to(repo_root).as_posix()}"
                )
                print("Stable Resource IDs: " + ", ".join(result.resource_ids))
                print(f"Updated Context Nodes: {len(result.updated_nodes)}")
                print("ContextCanon Resource locators were updated atomically; arbitrary project Markdown links were not rewritten.")
                if result.inbound_markdown_links:
                    print("Warning: project Markdown still links to the old Resource path:")
                    for link in result.inbound_markdown_links:
                        print(f"  - {link}")
                    print("Review those links manually; ContextCanon does not rewrite project-owned prose.")
                print("Next: contextcanon build --all .")
                print("Then: contextcanon check --all .")
                return 0

            probe = Path(args.path).resolve()
            repo_root = probe if (probe / ".git").exists() else find_repo_root(probe)
            node_roots = discover_nodes(repo_root)

            if args.resource_command == "list":
                records = collect_resource_records(repo_root, node_roots)
                if args.json:
                    print(resource_records_json(repo_root, records), end="")
                    return 0
                if not records:
                    print("No direct Topic Resources are defined in this repository.")
                    return 0
                print("Each row reads: Context Node -> Resource path; the last column shows the Topics in that Node that depend on it.")
                print("")
                print("| Resource ID | Context Node using Resource | Resource path | Topic dependency |")
                print("| --- | --- | --- | --- |")
                for record in records:
                    resource_id = record.resource_id or "<unregistered>"
                    path = record.path.relative_to(repo_root).as_posix()
                    topic_dependency_items: list[str] = []
                    for use in record.uses:
                        title_cell = use.topic_title.replace("|", "\\|")
                        topic_dependency_items.append(
                            f"Topic `{use.topic_id}` — {title_cell} ({use.intent})"
                        )
                    topic_dependencies = "; ".join(topic_dependency_items)
                    resource_cell = f"`{resource_id}`" if record.resource_id else "<unregistered>"
                    node_cell = record.node_name.replace("|", "\\|")
                    print(
                        f"| {resource_cell} | {node_cell} | `{path}` | {topic_dependencies} |"
                    )
                if any(record.resource_id is None for record in records):
                    print("")
                    print("Unregistered Resources remain path-identified. Migrate explicitly with:")
                    print("  contextcanon resource register")
                return 0

            if args.resource_command == "register":
                total = 0
                for node_root in node_roots:
                    result = register_resources(node_root)
                    if result.added:
                        label = node_root.relative_to(repo_root).as_posix() or "."
                        print(f"registered {result.added} Resource(s) in {label}")
                        for resource_id in result.resource_ids:
                            print(f"  + {resource_id}")
                        total += result.added
                if total == 0:
                    print("All direct Topic Resources already have stable IDs.")
                else:
                    print(f"Registered {total} Resource identity/identities.")
                    print("Next: contextcanon build --all .")
                    print("Then: contextcanon check --all .")
                return 0

            statuses = status_resources(repo_root, node_roots)
            if args.resource_command == "status":
                if args.json:
                    print(resource_status_json(repo_root, statuses), end="")
                    return 0
                if not statuses:
                    print("No direct Topic Resources are defined in this repository.")
                    return 0
                symbols = {
                    "clean": " ",
                    "unregistered": "U",
                    "unbuilt": "A",
                    "missing-unbuilt": "!",
                    "modified": "M",
                    "moved": "R",
                    "moved-modified": "RM",
                    "candidate": "R?",
                    "candidate-closure-changed": "!",
                    "ambiguous": "?",
                    "missing": "D",
                }
                visible_statuses = statuses if args.all else tuple(status for status in statuses if status.state != "clean")
                if not visible_statuses:
                    registered = sum(status.record.resource_id is not None for status in statuses)
                    print(f"Resources clean ({registered} registered Resource(s)).")
                    return 0
                for status in visible_statuses:
                    resource_id = status.record.resource_id or "<unregistered>"
                    symbol = symbols.get(status.state, "?")
                    if status.state == "candidate" and status.candidates:
                        candidate = status.candidates[0]
                        metrics = f"sha256={candidate.sha256[:12]} bytes={candidate.size}"
                        if candidate.lines is not None:
                            metrics += f" lines={candidate.lines}"
                        print(
                            f"{symbol:>2} {resource_id} | {status.repo_path} -> {candidate.repo_path} "
                            f"| exact 100% | {metrics}"
                        )
                    elif status.state == "ambiguous":
                        print(
                            f"{symbol:>2} {resource_id} | {status.repo_path} | "
                            f"{len(status.candidates)} exact candidates (human choice required)"
                        )
                        for candidate in status.candidates:
                            print(f"     - {candidate.repo_path}")
                    elif status.state == "candidate-closure-changed" and status.candidates:
                        print(
                            f"{symbol:>2} {resource_id} | {status.repo_path} -> {status.candidates[0].repo_path} "
                            "| exact bytes but relative Markdown closure changed"
                        )
                    elif status.state in {"moved", "moved-modified"}:
                        print(
                            f"{symbol:>2} {resource_id} | {status.baseline_repo_path} -> {status.repo_path} "
                            f"| {status.state}"
                        )
                    else:
                        print(f"{symbol:>2} {resource_id} | {status.repo_path} | {status.state}")
                if any(status.state == "candidate" for status in statuses):
                    print("")
                    print("Resolve unambiguous external renames interactively with:")
                    print("  contextcanon resource reconcile")
                if any(status.state == "unregistered" for status in statuses):
                    print("")
                    print("Register stable IDs before using move/reconcile:")
                    print("  contextcanon resource register")
                return 0

            # resource reconcile
            grouped: dict[Path, list[object]] = {}
            for status in statuses:
                if status.state in {"candidate", "ambiguous"} and status.candidates:
                    grouped.setdefault(status.record.path.resolve(), []).append(status)

            reconciled = 0
            attempted_old_paths: set[Path] = set()
            for old_path, group in sorted(grouped.items(), key=lambda item: item[0].as_posix()):
                attempted_old_paths.add(old_path)
                candidate_sets = [
                    {candidate.path.resolve() for candidate in status.candidates}
                    for status in group
                ]
                common_candidates = set.intersection(*candidate_sets) if candidate_sets else set()
                if not common_candidates:
                    print(
                        f"skip {old_path.relative_to(repo_root).as_posix()}: semantic owners disagree on exact candidates"
                    )
                    continue

                choices = sorted(common_candidates, key=lambda item: item.as_posix())
                new_path: Path | None = None
                if len(choices) == 1:
                    new_path = choices[0]
                elif args.yes:
                    print(
                        f"skip {old_path.relative_to(repo_root).as_posix()}: "
                        f"{len(choices)} exact candidates require a human choice"
                    )
                    continue
                else:
                    print("")
                    print(
                        f"Ambiguous external Resource rename: "
                        f"{old_path.relative_to(repo_root).as_posix()}"
                    )
                    print("Exact byte-identical candidates:")
                    for index, candidate_path in enumerate(choices, start=1):
                        print(f"  {index}. {candidate_path.relative_to(repo_root).as_posix()}")
                    while True:
                        answer = input("Choose candidate number, or press Enter to skip: ").strip()
                        if not answer:
                            print("Skipped.")
                            break
                        try:
                            selected = int(answer)
                        except ValueError:
                            print("Enter one of the shown numbers, or press Enter to skip.")
                            continue
                        if 1 <= selected <= len(choices):
                            new_path = choices[selected - 1]
                            break
                        print("Enter one of the shown numbers, or press Enter to skip.")
                    if new_path is None:
                        continue

                resource_ids = sorted(
                    {
                        status.record.resource_id
                        for status in group
                        if status.record.resource_id is not None
                    }
                )
                print("")
                print(
                    f"External Resource rename candidate: "
                    f"{old_path.relative_to(repo_root).as_posix()} -> "
                    f"{new_path.relative_to(repo_root).as_posix()}"
                )
                print("Stable Resource IDs: " + ", ".join(resource_ids))
                print("Match: exact SHA-256 / 100% byte identity")
                selected_candidate = next(
                    candidate
                    for candidate in group[0].candidates
                    if candidate.path.resolve() == new_path
                )
                metrics = f"Bytes: {selected_candidate.size}"
                if selected_candidate.lines is not None:
                    metrics += f" | Lines: {selected_candidate.lines}"
                print(metrics)
                if not args.yes and not _confirm("Preserve these Resource identities and update all ContextCanon locators?"):
                    print("Skipped.")
                    continue
                result = reconcile_resource(repo_root, old_path, new_path)
                print(f"Reconciled {len(result.resource_ids)} Resource identity/identities across {len(result.updated_nodes)} Context Node(s).")
                if result.inbound_markdown_links:
                    print("Warning: project Markdown still links to the old Resource path:")
                    for link in result.inbound_markdown_links:
                        print(f"  - {link}")
                    print("Review those links manually; ContextCanon does not rewrite project-owned prose.")
                reconciled += 1

            blocked = [
                status
                for status in statuses
                if status.record.path.resolve() not in attempted_old_paths
                and status.state in {"ambiguous", "candidate-closure-changed", "missing"}
            ]
            if blocked:
                print("")
                print("Unresolved Resource paths:")
                for status in blocked:
                    print(f"  - {status.record.resource_id}: {status.repo_path} ({status.state})")
                print("No identity was transferred for unresolved paths.")

            if reconciled:
                print("")
                print("Next: contextcanon build --all .")
                print("Then: contextcanon check --all .")
            elif not blocked and not grouped:
                print("No external Resource renames require reconciliation.")
            return 0

        if args.command == "config":
            root = find_repo_root(_node_root(Path(args.path)))
            load_project_config(root)
            path = config_path(root)
            if not path.is_file():
                print(f"No {CONFIG_FILENAME} exists at {path}")
            else:
                print(path.read_text(encoding="utf-8"), end="")
            return 0

        if args.command == "author":
            node_root = _node_root(Path(args.path))
            if args.author_command == "rule":
                result = add_rule(
                    node_root,
                    group=args.group,
                    title=args.title,
                    statement=args.statement,
                    why=args.why,
                )
                print(f"added Rule {result.element_id} to {result.source_path}")
            else:
                result = add_topic(
                    node_root,
                    title=args.title,
                    condition=args.condition,
                    required_resources=tuple(args.required_resource),
                    optional_resources=tuple(args.optional_resource),
                    required_nodes=tuple(args.required_node),
                    optional_nodes=tuple(args.optional_node),
                )
                print(f"added Topic {result.element_id} to {result.source_path}")
            print(f"Next: contextcanon build {node_root}")
            print(f"Then: contextcanon check {node_root}")
            return 0

        if args.command == "propagate":
            if args.status:
                return _run_propagation_status(Path(args.path), all_edges=args.all)
            return _run_propagation(Path(args.path), all_edges=args.all, yes=args.yes, verbose=args.verbose)

        if args.command == "parent":
            if args.parent_command == "propagate":
                if args.status:
                    return _run_propagation_status(Path(args.path), all_edges=args.all)
                return _run_propagation(Path(args.path), all_edges=args.all, yes=args.yes, verbose=args.verbose)

            node_root = _node_root(Path(args.node))
            if args.parent_command == "review":
                result, receipt = review_parent_candidate(node_root, args.parent_id)
                print(render_diff(result), end="")
                try:
                    label = receipt.relative_to(node_root).as_posix()
                except ValueError:
                    label = str(receipt)
                print(f"Parent review receipt: {label}")
                print("Accepted Parent pin is unchanged until 'contextcanon parent accept'.")
                return 0
            accepted = accept_parent_candidate(node_root, args.parent_id)
            print(f"accepted Parent {accepted.metadata.name} {accepted.metadata.version} ({accepted.package_digest})")
            _report_version_bump(ensure_node_version_advanced(node_root))
            print(f"Next: contextcanon build {node_root}")
            print(f"Then: contextcanon check {node_root}")
            return 0

        if args.command == "source":
            if args.source_command == "normalize":
                repo_root, node_roots = _targets(Path(args.path), args.all)
                changed = 0
                for target in node_roots:
                    label = target.relative_to(repo_root).as_posix() or "."
                    if normalize_source_relationships(target):
                        changed += 1
                        print(f"normalized Parent/Reference relationships: {label}")
                    else:
                        print(f"already explicit: {label}")
                print(f"Relationship normalization complete: {changed} Node(s) changed.")
                return 0

            node_root = _node_root(Path(args.node))
            repo_root = find_repo_root(node_root)
            if args.source_command == "list":
                parsed = parse_node(node_root, repo_root)
                if not parsed.sources:
                    print(f"{parsed.metadata.name}: no Context imports")
                    return 0
                for source, package in _source_identity_rows(node_root):
                    configured = configured_source(repo_root, source.id)
                    if configured is None:
                        discovery = (
                            f"legacy git {source.locator} ({source.transport_ref or 'default'})"
                            if source.transport == "git"
                            else "no central discovery configuration"
                        )
                    else:
                        source_config, repository = configured
                        if repository.kind == "git":
                            discovery = f"git {repository.location} @ {repository.ref or 'default'} :: {source_config.node_path}"
                        else:
                            discovery = f"local {repository.location} :: {source_config.node_path}"
                    relation = "Parent" if source.relationship == "parent" else "Reference"
                    print(f"{relation} | {package.metadata.name} | {source.id} | using {source.version} | {discovery}")
                    if source.name != package.metadata.name:
                        print(f"  warning: consumer display label is {source.name!r}; accepted package name is {package.metadata.name!r}")
                return 0

            if args.source_command == "adopt":
                adopted, changed = adopt_source_package(node_root, Path(args.package))
                verb = "adopted" if changed else "already adopted"
                print(f"{verb} Source {adopted.metadata.name} {adopted.metadata.version} ({adopted.package_digest})")
                if changed:
                    _report_version_bump(ensure_node_version_advanced(node_root, repo_root))
                print(f"Discovery configuration: {config_path(repo_root)}")
                print(f"Next: contextcanon build {node_root}")
                print(f"Then: contextcanon check {node_root}")
                return 0

            source_id = _resolve_source_id(node_root, args.source)
            if args.source_command in {"fetch", "update"}:
                parsed = parse_node(node_root, repo_root)
                current = next(source for source in parsed.sources if source.id == source_id)
                lookup = _source_lookup_description(repo_root, current, source_id, args.ref)
                candidate, location = fetch_git_candidate(node_root, source_id, discovery_ref=args.ref)
                try:
                    cache_label = location.relative_to(node_root).as_posix()
                except ValueError:
                    cache_label = str(location)
                provenance = load_candidate_provenance(node_root, candidate.package_digest, source_id)

                migrated = None
                if args.source_command == "update":
                    migrated = _migrate_legacy_source_discovery(node_root, source_id)

                if current.package_digest == candidate.package_digest:
                    if args.source_command == "update":
                        print(f"Context import update for Node: {parsed.metadata.name}")
                        print(f"Relationship: {current.relationship.title()}")
                        print(f"Current local package: {candidate.metadata.name} {candidate.metadata.version}")
                        print(f"Looked up from: {lookup}")
                        print("Result: this local Node already uses this exact Source package; no update is needed.")
                    else:
                        print(f"Fetched candidate: {candidate.metadata.name} {candidate.metadata.version}")
                        print("Current Source is already this exact package.")
                    return 0

                if args.source_command == "fetch":
                    print(f"Fetched candidate: {candidate.metadata.name} {candidate.metadata.version}")
                    print(f"Looked up from: {lookup}")
                    print("The Source version currently used by this Node is unchanged until explicit review and apply.")
                    print("Technical details:")
                    print(f"  Candidate package digest: {candidate.package_digest}")
                    if provenance is not None and provenance.get("candidate_ref"):
                        print(f"  Git commit: {provenance['candidate_ref']}")
                    print(f"  Cached package: {cache_label}")
                    return 0

                result, receipt = review_source_candidate(node_root, source_id, location)
                local_effect = preview_source_candidate_effect(node_root, source_id, location)

                print(f"Context import update for Node: {parsed.metadata.name}")
                print(f"Relationship: {current.relationship.title()}")
                print("")
                print("Current Source:")
                print(f"  {parsed.metadata.name} uses {current.name} {current.version}.")
                print("Candidate found:")
                print(f"  {candidate.metadata.name} {candidate.metadata.version}")
                print(f"  Found at: {lookup}")
                print(
                    f"Review the changes below, then choose whether {parsed.metadata.name} "
                    "should use this newer Source version."
                )

                if migrated is not None:
                    print("")
                    print("Discovery setup note:")
                    print(f"  Legacy Source lookup settings were moved to {migrated}.")
                    print("  That only changes where future candidates are found; it does not apply this Source update.")

                print("")
                print(f'What changed in Source "{candidate.metadata.name}" since the version used here:')
                print(f"  Version: {current.version} -> {candidate.metadata.version}")
                print(f"  Summary: {_human_change_summary(result, exclude_categories={'node'})}")
                _print_human_change_details(result, exclude_categories={"node"})

                print("")
                print(f'What Y would change in Node "{parsed.metadata.name}":')
                print(
                    f"  Source used by {parsed.metadata.name}: {current.name} {current.version} -> "
                    f"{candidate.metadata.name} {candidate.metadata.version}"
                )
                if current.relationship == "reference":
                    print("  Effective normative Rules/Topics: unchanged by definition for a Reference.")
                    print("  Informational Reference Topics/Resources remain local to this Node; see the package diff above.")
                else:
                    print(
                        "  Effective Context: "
                        + _human_change_summary(local_effect, include_categories={"rule", "topic", "resource"})
                    )
                    print("  This preview already includes local Overrides/Removes and other imported Contexts.")
                print("  This Node's own version will be checked and may receive the automatic minimum patch bump.")
                print("  Its generated CONTEXT.md will keep showing the previous Context until you rebuild later.")

                downstream = _parent_edges(repo_root, node_root) if current.relationship == "parent" else []
                if current.relationship == "reference":
                    print("")
                    print("If you choose Y:")
                    print("  This Reference update changes only this Node's informational Context.")
                    print("  Reference relationships are not inherited, so no Child propagation review follows.")
                elif downstream:
                    print("")
                    print("If you choose Y, review these Child Nodes next:")
                    print("  The Y below changes this Node only; its Children keep their current Parent Context until reviewed.")
                    print(
                        f"  {len({child_root for child_root, _, _ in downstream})} Child Node(s) are reachable through the Parent/Child chain."
                    )
                    print("  Parent/Child path to review:")
                    for child_root, parent, parent_root in downstream:
                        child = parse_node(child_root, repo_root)
                        parent_node = parse_node(parent_root, repo_root)
                        child_label = child_root.relative_to(repo_root).as_posix() or "."
                        print(f"    - {parent_node.metadata.name} -> {child.metadata.name} ({child_label})")
                    start_label = node_root.relative_to(repo_root).as_posix() or "."
                    propagate_command = "contextcanon propagate" if start_label == "." else f"contextcanon propagate {start_label}"
                    print("  Review that path top-down in one guided run:")
                    print(f"    {propagate_command}")
                    print("    There you will be asked separately before each changed Child starts using its newer Parent Context.")
                else:
                    print("")
                    print("If you choose Y:")
                    print("  No Child Nodes use this Node as a semantic Parent, so no propagation review follows.")

                print("")
                print("Before choosing Y, check:")
                print(f"  1. Do these changes make sense for {parsed.metadata.name}?")
                if current.relationship == "parent":
                    print("  2. Are they compatible with this Node's other normative Parent Contexts, or is an explicit local resolution needed?")
                else:
                    print("  2. Is this still useful and correctly scoped as informational Reference Context?")
                print(f"  3. Are the changes in {candidate.metadata.name} themselves correct, complete, and well-scoped? If not, fix the Source upstream.")

                print("")
                print("Technical details:")
                print(f"  Source Node ID: {source_id}")
                print(f"  Source normalized digest: {result.before_normalized_digest} -> {result.after_normalized_digest}")
                print(f"  Source package digest: {result.before_package_digest} -> {result.after_package_digest}")
                print("  Exact changed identities:")
                for entry in result.entries:
                    if entry.category == "node":
                        continue
                    print(f"    {_HUMAN_CHANGE_SYMBOLS[entry.change]} {entry.category}: {entry.identity}")
                print("  Candidate discovery:")
                if provenance is not None and provenance.get("candidate_ref"):
                    print(f"    Git commit: {provenance['candidate_ref']}")
                elif provenance is not None and provenance.get("kind") == "local":
                    print(f"    Local repository: {provenance['location']}")
                print(f"    Cached package: {cache_label}")

                if not args.yes and not _confirm(f'Apply this Source update to Node "{parsed.metadata.name}"?'):
                    print("No local Source update applied.")
                    print(f"Technical review receipt kept at: {receipt}")
                    return 0

                accepted = accept_source_candidate(node_root, source_id, location)
                print(f'Node "{parsed.metadata.name}" now uses {accepted.metadata.name} {accepted.metadata.version} (was {current.name} {current.version}).')
                _report_version_bump(ensure_node_version_advanced(node_root, repo_root))
                if current.relationship == "reference":
                    print("The generated CONTEXT.md still shows the previous informational Reference Context.")
                    print("Rebuild and verify from the repository root:")
                    print("  contextcanon build --all .")
                    print("  contextcanon check --all .")
                elif downstream:
                    start_label = node_root.relative_to(repo_root).as_posix() or "."
                    propagate_command = "contextcanon propagate" if start_label == "." else f"contextcanon propagate {start_label}"
                    print("The generated CONTEXT.md still shows the previous Context; rebuild after the downstream reviews.")
                    print("Next: review the downstream Parent/Child updates in one guided run:")
                    print(f"  {propagate_command}")
                    print("  There you will be asked separately before each changed Child starts using its newer Parent Context.")
                    print("After those reviews, rebuild and verify from the repository root:")
                    print("  contextcanon build --all .")
                    print("  contextcanon check --all .")
                else:
                    print("The generated CONTEXT.md still shows the previous Context.")
                    print("Rebuild and verify from the repository root:")
                    print("  contextcanon build --all .")
                    print("  contextcanon check --all .")
                return 0

            candidate = Path(args.candidate).resolve()
            if args.source_command == "review":
                result, receipt = review_source_candidate(node_root, source_id, candidate)
                print(render_diff(result), end="")
                try:
                    label = receipt.relative_to(node_root).as_posix()
                except ValueError:
                    label = str(receipt)
                print(f"Review receipt: {label}")
                return 0

            accepted = accept_source_candidate(node_root, source_id, candidate)
            print(f"accepted {accepted.metadata.name} {accepted.metadata.version} ({accepted.package_digest})")
            _report_version_bump(ensure_node_version_advanced(node_root, repo_root))
            return 0

        if args.command == "versions":
            if args.versions_command == "recover-file":
                import json
                from .package_recovery import recover_file
                print(json.dumps(recover_file(args.path, args.artifact, args.donor,
                                              apply=args.apply, expected=args.expected), indent=2))
                return 0
            repo = find_repo_root(Path(args.path).resolve())
            if args.versions_command == "list":
                print(render_inventory(repo))
            else:
                from .storage_migration import migrate_versions
                print(migrate_versions(repo, apply=args.apply))
            return 0

        repo_root, node_roots = _targets(Path(args.path), args.all)
        if not node_roots:
            raise ContextCanonError(f"No Context Nodes found under {repo_root}")
        compiler = Compiler(repo_root)
        if args.command == "build":
            from .source_authoring import migrate_sources
            migrated = migrate_sources(repo_root, node_roots)
            for root in migrated:
                print(f"migrated {(root / 'CONTEXT.src.md').relative_to(repo_root).as_posix()} (authoring help/layout/IDs)")
            prune_context_directories(repo_root, discover_nodes(repo_root))
        failed = False
        for node_root in node_roots:
            label = node_root.relative_to(repo_root).as_posix() or "."
            try:
                if args.command == "build":
                    library_root(node_root).mkdir(parents=True, exist_ok=True)
                    _report_version_bump(ensure_node_version_advanced(node_root, repo_root))
                    compiled = Compiler(repo_root).compile(node_root)
                    changed = publish_outputs(compiled)
                    suffix = f" ({', '.join(changed)})" if changed else " (no changes)"
                    print(f"built {label}{suffix}")
                else:
                    compiled = compiler.compile(node_root)
                    drift = check_outputs(compiled)
                    version_problem = version_reuse_problem(compiled)
                    if version_problem is not None:
                        drift = [version_problem, *drift]
                    if drift:
                        failed = True
                        print(f"drift {label}:")
                        for item in drift:
                            print(f"  - {item}")
                    else:
                        print(f"ok {label}")
            except ContextCanonError as exc:
                if not args.all:
                    raise
                raise ContextCanonError(
                    f"{exc}\n"
                    f"Scan root: {repo_root}\n"
                    "--all recursively checks every ContextCanon Node below this scan root. "
                    "If the failing file is unrelated, rerun from the intended repository/project root."
                ) from exc

        if args.all and args.command in {"build", "check"}:
            # A build publishes the current accepted view; it must not report
            # full graph success while an unreviewed local Parent is pending.
            propagation_rows = _collect_propagation_status(repo_root, _parent_edges(repo_root))
            pending = tuple(row for row in propagation_rows if row.pending)
            if pending:
                failed = True
                print("pending propagation:")
                _print_pending_propagation(pending, repo_root)
                print("  - local Parent/Child graph is not fully propagated")
                print("  - Next: contextcanon propagate --all .")
            elif args.command == "check":
                print(
                    "ok propagation: "
                    f"all {len(propagation_rows)} local Parent/Child relationship(s) are normatively current"
                )

        return 1 if failed else 0
    except ContextCanonError as exc:
        print(f"contextcanon: error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
