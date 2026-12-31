from __future__ import annotations

import base64
import hashlib
import json
import os
import tempfile
import re
import shutil
from pathlib import Path, PurePosixPath
from typing import Callable, Iterable

from .fs_cleanup import remove_empty_directory
from .compiler import Compiler, discover_nodes
from .onboarding_workspace import (
    CHECKLIST_END,
    CHECKLIST_START,
    CHECKPOINT_END,
    CHECKPOINT_START,
    DEFAULT_WORKSPACE_NAME,
    INVENTORY_NAME,
    LEGACY_ARTIFACT_NAMES,
    PLACEMENT_AUDIT_NAME,
    REUSABLE_CONTEXTS_NAME,
    PLACEMENT_FOLLOWUP_NAME,
    PLACEMENT_INSTRUCTION_NAME,
    PLACEMENT_PREVIEW_NAME,
    PLACEMENT_PROPOSAL_NAME,
    PLACEMENT_REVIEW_NAME,
    PLACEMENT_REVIEW_DIR_NAME,
    PLACEMENT_SOURCE_EDIT_DIR_NAME,
    PLAN_MARKER,
    STRUCTURE_INSTRUCTION_NAME,
    STRUCTURE_PREVIEW_NAME,
    STRUCTURE_PROPOSAL_NAME,
    STRUCTURE_REVIEW_NAME,
    WORKSPACE_MARKER,
    open_inventory_workspace,
    open_onboarding_workspace,
    remove_onboarding_gitignore,
    reset_inventory_workspace_plan,
    update_workspace_checkpoint,
    write_utf8,
)
from .onboarding_storage import ACTIVE_MARKER, SCOPE_MARKER, active_location, default_workspace, require_project, run_path, scope_root
from .onboarding import project_root_from_snapshot, resolve_onboarding_scope
from .onboarding_handoff import handoff_relative_paths, semantic_handoff_steps
from .onboarding_proposal import load_evidence_snapshot
from .outputs import expected_outputs
from .parser import ContextCanonError


RESET_JOURNAL_NAME = "onboarding-reset-journal.json"
RESET_JOURNAL_SCHEMA = "contextcanon/onboarding-reset-journal/v1"
INVENTORY_STATE_NAME = "inventory-state.json"
INVENTORY_ACCEPTANCE_NAME = "inventory-acceptance.json"

_ARTIFACT_STEPS = {
    STRUCTURE_INSTRUCTION_NAME: 4,
    STRUCTURE_PROPOSAL_NAME: 4,
    STRUCTURE_REVIEW_NAME: 5,
    STRUCTURE_PREVIEW_NAME: 6,
    REUSABLE_CONTEXTS_NAME: 7,
    PLACEMENT_INSTRUCTION_NAME: 8,
    PLACEMENT_PROPOSAL_NAME: 8,
    PLACEMENT_REVIEW_NAME: 10,
    PLACEMENT_REVIEW_DIR_NAME: 10,
    PLACEMENT_SOURCE_EDIT_DIR_NAME: 10,
    PLACEMENT_AUDIT_NAME: 10,
    PLACEMENT_PREVIEW_NAME: 11,
    PLACEMENT_FOLLOWUP_NAME: 12,
}
_LEGACY_STEPS = {legacy: _ARTIFACT_STEPS[numbered] for legacy, numbered in LEGACY_ARTIFACT_NAMES.items()}
_LEGACY_STEPS.update({"STEP-08-placement": 10, "STEP-08-source-edits": 10})
for _handoff_step in semantic_handoff_steps():
    _handoff_dir, _handoff_zip = handoff_relative_paths(_handoff_step)
    _ARTIFACT_STEPS[_handoff_dir] = _handoff_step
    _ARTIFACT_STEPS[_handoff_zip] = _handoff_step

_SKELETON_RE = re.compile(
    r'^# .+ — Local Context Source\n'
    r'<!-- ctx:node id="[^"]+" name="[^"]+" version="0\.1\.0-draft" -->\n\n'
    r'## Overview\n\n'
    r'(?:This Node skeleton reserves the accepted onboarding landing point before detailed project knowledge is distributed\.|'
    r'This area is intentionally reserved by the project owner; implementation details are not yet decided\.)\n\n'
    r'The later placement pass will add only the Rules, Topics, Sources, or mappings reviewed for this area\.\n?$'
)


def _error(message: str) -> ContextCanonError:
    return ContextCanonError(f"Onboarding reset: {message}")


def _sha(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _b64(content: bytes | None) -> str | None:
    return None if content is None else base64.b64encode(content).decode("ascii")


def _unb64(content: str | None) -> bytes | None:
    return None if content is None else base64.b64decode(content.encode("ascii"))


def _journal_path(snapshot_root: Path) -> Path:
    return snapshot_root.resolve() / RESET_JOURNAL_NAME


def _load_journal(snapshot_root: Path) -> list[dict[str, object]]:
    path = _journal_path(snapshot_root)
    if not path.exists():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise _error(f"reset journal is unreadable: {path}") from exc
    if not isinstance(raw, dict) or raw.get("schema") != RESET_JOURNAL_SCHEMA or not isinstance(raw.get("records"), list):
        raise _error(f"unsupported reset journal: {path}")
    return list(raw["records"])


def _write_journal(snapshot_root: Path, records: list[dict[str, object]]) -> None:
    path = _journal_path(snapshot_root)
    if not records:
        path.unlink(missing_ok=True)
        return
    payload = {"schema": RESET_JOURNAL_SCHEMA, "records": records}
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".journal-", delete=False) as handle:
        temporary = Path(handle.name)
        handle.write((json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _managed_state(project_root: Path, extra_paths: Iterable[str] = (), snapshot: Path | None = None) -> dict[str, bytes | None]:
    project = project_root.resolve()
    repository = resolve_onboarding_scope(project).repository_root
    result: dict[str, bytes | None] = {}
    compiler = Compiler(repository)
    for node_root in discover_nodes(project):
        source = node_root / "CONTEXT.src.md"
        result[source.relative_to(project).as_posix()] = source.read_bytes() if source.is_file() else None
        compiled = compiler.compile(node_root)
        for rel in expected_outputs(compiled):
            path = node_root / rel
            project_rel = path.relative_to(project).as_posix()
            result[project_rel] = path.read_bytes() if path.is_file() else None
        # Before publication, the actual generated tree may still use the old
        # Resource layout. Snapshot its bytes too: the new compiler's expected
        # paths alone cannot describe files that write_outputs will retire.
        context = node_root / "CONTEXT"
        if context.is_dir():
            for path in context.rglob("*"):
                if path.is_symlink():
                    raise _error(f"unsafe generated Context path in reset snapshot: {path}")
                if path.is_file():
                    result[path.relative_to(project).as_posix()] = path.read_bytes()
        source_store = node_root / ".context" / "sources"
        if source_store.is_dir():
            for path in source_store.rglob("*"):
                if path.is_file():
                    result[path.relative_to(project).as_posix()] = path.read_bytes()
    for rel in extra_paths:
        path = _change_path(project, {"path": rel}, snapshot)
        result[rel] = path.read_bytes() if path.is_file() else None
    return result


def _changed_record(before: dict[str, bytes | None], after: dict[str, bytes | None]) -> list[dict[str, object]]:
    changes: list[dict[str, object]] = []
    for rel in sorted(set(before) | set(after)):
        old = before.get(rel)
        new = after.get(rel)
        if old == new:
            continue
        changes.append({
            "path": rel,
            "before": _b64(old),
            "after_exists": new is not None,
            "after_sha256": None if new is None else _sha(new),
        })
    return changes


def record_transition(
    snapshot_root: Path,
    project_root: Path,
    *,
    step: int,
    command: list[str],
    before: dict[str, bytes | None],
    after: dict[str, bytes | None],
) -> None:
    changes = _changed_record(before, after)
    if not changes:
        return
    records = _load_journal(snapshot_root)
    records.append({"step": step, "command": command, "changes": changes})
    _write_journal(snapshot_root, records)


def run_journaled(argv: list[str], delegate: Callable[[list[str]], int]) -> int:
    if len(argv) < 3 or argv[0] != "onboard" or argv[1] not in {"structure-materialize", "placement-publish"}:
        return delegate(argv)
    snapshot = Path(argv[2]).resolve()
    project_arg = None
    if "--project" in argv:
        index = argv.index("--project")
        if index + 1 >= len(argv):
            return delegate(argv)
        project_arg = Path(argv[index + 1])
    project = (project_arg or project_root_from_snapshot(snapshot)).resolve()
    require_project(snapshot, project)
    extra_paths: tuple[str, ...] = ()
    if argv[1] == "placement-publish":
        extras = [
            entry.path for entry in load_evidence_snapshot(snapshot).entries if entry.path.lower().endswith(".md")
        ]
        acceptance = snapshot / "placement-acceptance.json"
        if "--acceptance" in argv:
            index = argv.index("--acceptance")
            if index + 1 < len(argv):
                acceptance = Path(argv[index + 1]).resolve()
        try:
            extras.append(acceptance.resolve().relative_to(project).as_posix())
        except ValueError:
            if acceptance.resolve() == snapshot / "placement-acceptance.json":
                extras.append("@run/placement-acceptance.json")
            # Explicitly external acceptance paths remain outside reset scope.
        extra_paths = tuple(extras)
    before = _managed_state(project, extra_paths, snapshot)
    result = delegate(argv)
    if result != 0:
        return result
    after = _managed_state(project, extra_paths, snapshot)
    step = 6 if argv[1] == "structure-materialize" else 12
    record_transition(snapshot, project, step=step, command=list(argv), before=before, after=after)
    return result


def _change_path(project: Path, change: dict[str, object], snapshot: Path | None = None) -> Path:
    rel = change.get("path")
    if not isinstance(rel, str) or not rel or "\\" in rel or ":" in rel or PurePosixPath(rel).is_absolute() or any(part in {"", ".", ".."} for part in rel.split("/")):
        raise _error("unsafe reset journal path")
    if rel.startswith("@run/"):
        if rel != "@run/placement-acceptance.json" or snapshot is None or project_root_from_snapshot(snapshot) != project:
            raise _error("reset journal points outside its owned run")
        path = snapshot / "placement-acceptance.json"
    else:
        path = project / rel
    if path.is_symlink() or any(parent.is_symlink() for parent in path.parents):
        raise _error(f"unsafe reset journal path: {rel}")
    return path


def _verify_after(project: Path, change: dict[str, object], snapshot: Path | None = None, *, resuming: bool = False) -> None:
    path = _change_path(project, change, snapshot)
    current = path.read_bytes() if path.is_file() else None
    if resuming and current == _unb64(change.get("before")):
        return
    if not bool(change["after_exists"]):
        if path.exists():
            raise _error(f"refusing reset because a recorded absent path now exists: {change['path']}")
    elif current is None or _sha(current) != str(change["after_sha256"]):
        raise _error(f"refusing reset because managed file changed after ContextCanon recorded it: {change['path']}")


def _restore_change(project: Path, change: dict[str, object], snapshot: Path | None = None) -> None:
    path = _change_path(project, change, snapshot)
    before = _unb64(change.get("before"))
    if before is None:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".restore-", delete=False) as handle:
        temporary = Path(handle.name)
        handle.write(before)
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _prune_empty(project: Path, paths: Iterable[Path]) -> None:
    candidates: set[Path] = set()
    for path in paths:
        parent = path.parent
        while parent != project and project in parent.parents:
            candidates.add(parent)
            parent = parent.parent
    for directory in sorted(candidates, key=lambda value: len(value.parts), reverse=True):
        remove_empty_directory(directory)


def _restore_journal(snapshot_root: Path, project: Path, from_step: int) -> tuple[list[int], list[str]]:
    records = _load_journal(snapshot_root)
    selected = [record for record in records if int(record.get("step", 999)) >= from_step]
    if not selected:
        return [], []
    restored: list[str] = []
    for record in reversed(selected):
        changes = list(record.get("changes", []))
        resuming = record.get("reset_in_progress") is True
        for change in changes:
            _verify_after(project, change, snapshot_root, resuming=resuming)
        if not resuming:
            record["reset_in_progress"] = True
            _write_journal(snapshot_root, records)
        for change in reversed(changes):
            _restore_change(project, change, snapshot_root)
            restored.append(str(change["path"]))
        _prune_empty(project, [_change_path(project, change, snapshot_root) for change in changes])
        records.remove(record)
        _write_journal(snapshot_root, records)
    return [int(record["step"]) for record in selected], restored


def _remove_legacy_skeletons(project: Path) -> list[str]:
    removed: list[str] = []
    compiler = Compiler(project, legacy_carriers=True)
    candidates = sorted(
        (path for path in project.rglob("CONTEXT.src.md") if path.parent != project),
        key=lambda value: len(value.parts), reverse=True,
    )
    for source in candidates:
        try:
            text = source.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if _SKELETON_RE.fullmatch(text) is None:
            continue
        node_root = source.parent
        try:
            compiled = compiler.compile(node_root)
        except ContextCanonError:
            continue
        outputs = expected_outputs(compiled)
        output_paths: list[Path] = []
        safe = True
        for rel, expected in outputs.items():
            path = node_root / rel
            output_paths.append(path)
            if not path.is_file() or path.read_bytes() != expected:
                safe = False
                break
        if not safe:
            continue
        source.unlink()
        removed.append(source.relative_to(project).as_posix())
        for path in output_paths:
            if path.is_file():
                path.unlink()
                removed.append(path.relative_to(project).as_posix())
        _prune_empty(project, [source, *output_paths])
    return removed


def _workspace_root(snapshot_root: Path, workspace: Path | None) -> Path:
    return workspace.resolve() if workspace is not None else default_workspace(project_root_from_snapshot(snapshot_root))


def _reset_workspace(workspace_root: Path, from_step: int) -> list[str]:
    if not workspace_root.exists():
        return []
    readme = workspace_root / "README.md"
    try:
        owned = WORKSPACE_MARKER in readme.read_text(encoding="utf-8")
    except (FileNotFoundError, UnicodeDecodeError):
        owned = False
    if not owned:
        raise _error(f"refusing to reset unowned workspace: {workspace_root}")
    removed: list[str] = []
    for name, step in {**_ARTIFACT_STEPS, **_LEGACY_STEPS}.items():
        if step < from_step:
            continue
        path = workspace_root / name
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
            removed.append(name.rstrip("/") + "/")
        elif path.is_file() or path.is_symlink():
            path.unlink()
            removed.append(name)
    return sorted(set(removed))


def _rewrite_plan_after_reset(workspace_root: Path, snapshot_root: Path, from_step: int) -> None:
    # update_workspace_checkpoint already regenerates the integrated step/command surface
    # from the reset stage. Keep this compatibility hook intentionally empty.
    return None

def _machine_root(project: Path) -> Path:
    return scope_root(project)


def _snapshot_from_acceptance(project: Path) -> Path | None:
    acceptance = _machine_root(project) / INVENTORY_ACCEPTANCE_NAME
    if not acceptance.is_file():
        return None
    try:
        payload = json.loads(acceptance.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise _error(f"inventory acceptance is unreadable: {acceptance}") from exc
    digest = payload.get("evidence_digest") if isinstance(payload, dict) else None
    if not isinstance(digest, str) or not digest:
        raise _error(f"inventory acceptance has no evidence_digest: {acceptance}")
    candidate = run_path(project, digest)
    return candidate if candidate.is_dir() else None


def _discover_snapshot(project: Path) -> Path | None:
    accepted = _snapshot_from_acceptance(project)
    if accepted is not None:
        return accepted
    root = _machine_root(project)
    if not root.is_dir():
        return None
    candidates = sorted(
        path for path in root.iterdir()
        if path.is_dir() and (path / "manifest.json").is_file()
    )
    if len(candidates) == 1:
        return candidates[0]
    return None


def _resolve_reset_target(
    target: Path,
    *,
    from_step: int,
    project_root: Path | None,
) -> tuple[Path, Path | None]:
    resolved = target.resolve()
    explicit_snapshot = resolved if (resolved / "manifest.json").is_file() else None
    if project_root is not None:
        project = resolve_onboarding_scope(project_root).project_root
    elif explicit_snapshot is not None:
        project = project_root_from_snapshot(explicit_snapshot)
    else:
        project = resolve_onboarding_scope(resolved).project_root
    snapshot = explicit_snapshot or _discover_snapshot(project)
    if snapshot is not None:
        require_project(snapshot, project)
    if from_step >= 4 and snapshot is None:
        raise _error(
            "could not determine the frozen Evidence snapshot for this project; "
            "pass the snapshot path explicitly or reset from STEP 01-03"
        )
    return project, snapshot


def _reset_semantic(
    snapshot: Path,
    project: Path,
    *,
    from_step: int,
    workspace_root: Path | None,
    refresh_plan: bool = True,
) -> tuple[list[int], list[str], list[str]]:
    from .onboarding_closure import reset_closure_records
    finish_closure = reset_closure_records(snapshot.resolve(), project.resolve(), _workspace_root(snapshot, workspace_root))
    workspace_state = open_onboarding_workspace(snapshot, workspace_root, create=True)
    workspace = workspace_state.root

    selected_steps, project_files = _restore_journal(snapshot, project, from_step)
    if finish_closure is not None:
        finish_closure()
    legacy_files: list[str] = []
    if from_step <= 4 and 4 not in selected_steps:
        legacy_files = _remove_legacy_skeletons(project)
    workspace_files = _reset_workspace(workspace, from_step)
    from .onboarding_storage import handoff_path
    digest = load_evidence_snapshot(snapshot).evidence_digest
    for step in semantic_handoff_steps():
        if step < from_step:
            continue
        handoff = handoff_path(project, digest, step)
        if handoff.exists():
            # handoff_path authenticates project/Evidence/step before reset.
            shutil.rmtree(handoff)
            handoff.with_suffix(".zip").unlink(missing_ok=True)
            workspace_files.append(str(handoff))
            workspace_files.append(str(handoff.with_suffix(".zip")))
    if from_step <= 7:
        (snapshot / "reusable-contexts.json").unlink(missing_ok=True)
        frozen_catalog = snapshot / "reusable-context-packages"
        if frozen_catalog.is_dir():
            shutil.rmtree(frozen_catalog)
        provenance = snapshot / "catalog-provenance"
        if provenance.is_dir():
            shutil.rmtree(provenance)

    if 10 in selected_steps:
        acceptance = snapshot / "placement-acceptance.json"
        try:
            acceptance_rel = acceptance.relative_to(project).as_posix()
        except ValueError:
            acceptance_rel = None
        if acceptance_rel is None or acceptance_rel not in project_files:
            acceptance.unlink(missing_ok=True)

    if refresh_plan:
        update_workspace_checkpoint(
            workspace_state,
            snapshot,
            stage=f"reset before step {from_step}",
            next_action=f"Restart at numbered step {from_step} using the exact command in this PLAN.",
        )
        _rewrite_plan_after_reset(workspace, snapshot, from_step)
    return selected_steps, sorted(set(project_files + legacy_files)), workspace_files


def _remove_owned_workspace(workspace: Path) -> list[str]:
    if not workspace.exists():
        return []
    if workspace.is_symlink() or not workspace.is_dir():
        raise _error(f"refusing to remove non-directory onboarding workspace: {workspace}")
    readme = workspace / "README.md"
    try:
        owned = WORKSPACE_MARKER in readme.read_text(encoding="utf-8")
    except (FileNotFoundError, UnicodeDecodeError):
        owned = False
    if not owned:
        raise _error(f"refusing to remove unowned workspace: {workspace}")
    removed = [workspace.name + "/"]
    shutil.rmtree(workspace)
    return removed


def _owned_machine_entries(project: Path, root: Path) -> list[Path]:
    if not root.exists():
        return []
    owned = []
    for path in root.iterdir():
        if path.name in {INVENTORY_STATE_NAME, INVENTORY_ACCEPTANCE_NAME, SCOPE_MARKER, ACTIVE_MARKER}:
            if path.is_symlink() or not path.is_file():
                raise _error(f"unsafe onboarding state: {path}")
            owned.append(path)
            if path.name == ACTIVE_MARKER:
                active_location(project, root)
        elif path.is_dir() and (path / SCOPE_MARKER).is_file():
            # A legacy root-level run may coexist with new project scopes.
            # Reset only its old files; the other scopes are never descendants
            # of this run's ownership even though they share the root directory.
            continue
        elif path.is_dir() and (path / "manifest.json").is_file():
            evidence = load_evidence_snapshot(path)
            if project_root_from_snapshot(path) != project or not evidence.evidence_digest.startswith(path.name):
                raise _error(f"onboarding run belongs to another project: {path}")
            owned.append(path)
        else:
            raise _error(f"refusing to discard unrecognized onboarding state: {path}")
    return owned


def _clear_machine_state(project: Path, *, keep_inventory_state: bool) -> list[str]:
    root = _machine_root(project)
    if not root.exists():
        return []
    owned = _owned_machine_entries(project, root)
    removed = []
    for path in owned:
        if path.name in {ACTIVE_MARKER, SCOPE_MARKER} and (root / ACTIVE_MARKER).is_file():
            # Routing is not a semantic acceptance. Historical local runs may
            # still exist; resetting this run must not reactivate those runs.
            continue
        if keep_inventory_state and path.name in {INVENTORY_STATE_NAME, SCOPE_MARKER, ACTIVE_MARKER}:
            continue
        if path.is_dir():
            shutil.rmtree(path)
            removed.append(path.name + "/")
        else:
            path.unlink()
            removed.append(path.name)
    if not keep_inventory_state:
        for directory in (root, root.parent):
            remove_empty_directory(directory)
    return sorted(removed)


def _reset_preflight(
    project: Path,
    snapshot: Path | None,
    *,
    from_step: int,
    workspace_root: Path | None,
) -> dict[str, object]:
    _owned_machine_entries(project, _machine_root(project))
    workspace = workspace_root.resolve() if workspace_root is not None else default_workspace(project)
    selected_steps: list[int] = []
    project_files: list[str] = []
    workspace_files: list[str] = []

    if snapshot is not None:
        selected_steps, project_files, semantic_workspace = _reset_semantic(
            snapshot,
            project,
            from_step=4,
            workspace_root=workspace,
            refresh_plan=False,
        )
        workspace_files.extend(semantic_workspace)

    if from_step == 1:
        workspace_files.extend(_remove_owned_workspace(workspace))
        machine_removed = _clear_machine_state(project, keep_inventory_state=False)
        gitignore_removed = remove_onboarding_gitignore(project)
        return {
            "from_step": 1,
            "journal_records_reversed": len(selected_steps),
            "project_files_restored_or_removed": project_files,
            "workspace_files_removed": sorted(set(workspace_files)),
            "machine_state_removed": machine_removed,
            "evidence_preserved": False,
            "gitignore_block_removed": gitignore_removed,
            "next_action": "Run 'contextcanon onboard init .' to start again from STEP 01.",
        }

    workspace_state = open_inventory_workspace(project, workspace)
    if from_step == 2:
        csv = workspace_state.inventory_path
        if csv.is_file() or csv.is_symlink():
            csv.unlink()
            workspace_files.append(INVENTORY_NAME)
        machine_removed = _clear_machine_state(project, keep_inventory_state=False)
        reset_inventory_workspace_plan(project, workspace, completed_steps=(1,))
        next_action = "Restart at STEP 02 with 'contextcanon onboard inventory .'."
    else:
        if not workspace_state.inventory_path.is_file():
            raise _error(
                f"cannot reset to STEP 03 because the reviewed inventory is missing: {workspace_state.inventory_path}; "
                "use '--from 2' instead"
            )
        machine_removed = _clear_machine_state(project, keep_inventory_state=True)
        reset_inventory_workspace_plan(project, workspace, completed_steps=(1, 2))
        next_action = (
            "Restart at STEP 03 with 'contextcanon onboard prepare . --inventory "
            f"{DEFAULT_WORKSPACE_NAME}/{INVENTORY_NAME}'."
        )

    return {
        "from_step": from_step,
        "journal_records_reversed": len(selected_steps),
        "project_files_restored_or_removed": project_files,
        "workspace_files_removed": sorted(set(workspace_files)),
        "machine_state_removed": machine_removed,
        "evidence_preserved": False,
        "gitignore_block_removed": False,
        "next_action": next_action,
    }


def reset_onboarding(
    target: Path,
    *,
    from_step: int,
    workspace_root: Path | None = None,
    project_root: Path | None = None,
) -> dict[str, object]:
    if from_step < 1 or from_step > 12:
        raise _error("--from must be an onboarding step from 1 through 12")
    project, snapshot = _resolve_reset_target(
        target,
        from_step=from_step,
        project_root=project_root,
    )
    if from_step <= 3:
        return _reset_preflight(
            project,
            snapshot,
            from_step=from_step,
            workspace_root=workspace_root,
        )

    assert snapshot is not None
    selected_steps, project_files, workspace_files = _reset_semantic(
        snapshot,
        project,
        from_step=from_step,
        workspace_root=workspace_root,
    )
    return {
        "from_step": from_step,
        "journal_records_reversed": len(selected_steps),
        "project_files_restored_or_removed": project_files,
        "workspace_files_removed": workspace_files,
        "machine_state_removed": [],
        "evidence_preserved": True,
        "gitignore_block_removed": False,
        "next_action": f"Restart at numbered STEP {from_step} using the exact command in the generated PLAN.",
    }

def add_reset_parser(onboard_sub) -> None:
    command = onboard_sub.add_parser(
        "reset",
        help="reset ContextCanon onboarding artifacts/project mutations from one numbered step onward",
    )
    command.add_argument(
        "target",
        nargs="?",
        default=".",
        help="onboarding project/subtree root (recommended) or an explicit prepared Evidence snapshot",
    )
    command.add_argument("--from", dest="from_step", type=int, required=True, choices=range(1, 13), metavar="STEP")
    command.add_argument("--workspace", metavar="PATH")
    command.add_argument("--project", metavar="PATH")


def handle_reset_args(args) -> dict[str, object]:
    return reset_onboarding(
        Path(args.target),
        from_step=args.from_step,
        workspace_root=Path(args.workspace) if args.workspace else None,
        project_root=Path(args.project) if args.project else None,
    )
