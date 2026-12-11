"""Reviewed retirement of the reproducible copies of one published onboarding run."""

from __future__ import annotations

import io
import json
from pathlib import Path

from . import onboarding_handoff as handoff
from .fs_cleanup import prune_empty_owned_directories, remove_empty_directory
from .onboarding import project_root_from_snapshot
from .onboarding_migration import _receipt_path
from .onboarding_placement import load_onboarding_placement_proposal
from .onboarding_placement_publish import PLACEMENT_ACCEPTANCE_SCHEMA, _followups
from .onboarding_placement_review import load_placement_review
from .onboarding_proposal import load_evidence_snapshot
from .onboarding_storage import (
    HANDOFF_MARKER, binding_from_row, default_workspace, handoff_path, run_path,
)
from .onboarding_workspace import (
    OnboardingWorkspace, PLAN_MARKER, WORKSPACE_MARKER, _checkpoint_block,
    _checkpoint_snapshot, _snapshot_label,
)
from .parser import ContextCanonError, find_repo_root
from .typed_workspace import _canonical, _kind, _read, _remove, _write


def _directory(path):
    path = path.absolute()
    for parent in reversed((path, *path.parents)):
        _kind(parent, directory=True)
    return path.resolve()


def _bytes(path):
    _directory(path.parent)
    data = _read(path)
    if data is None:
        raise ContextCanonError(f"Required retained onboarding file is missing: {path}")
    return data


def _record(path):
    try:
        value = json.loads(_bytes(path))
    except (ValueError, UnicodeError) as exc:
        raise ContextCanonError(f"Invalid onboarding record: {path}") from exc
    if not isinstance(value, dict):
        raise ContextCanonError(f"Expected onboarding object: {path}")
    return value


def _files(root):
    """Inventory regular files without following links, including hidden/untracked files."""
    if not _kind(root, directory=True):
        return set()
    files = set()
    for path in root.iterdir():
        if path.is_dir():
            files.update(_files(path))
        elif _kind(path):
            files.add(path)
    return files


def _catalog(snapshot, project, supplied):
    """Use the run's retained catalog locally. Never visit remembered provider paths."""
    from .package import load_package
    from .version_store import package_key, version_path
    state = snapshot / "reusable-contexts.json"
    if not state.exists():
        return tuple(supplied)
    roots = []
    for row in _record(state).get("catalog_packages", []):
        binding = binding_from_row(row)
        root = version_path(project, binding)
        if not root.exists():
            root = snapshot / "reusable-context-packages" / binding.package_digest
        package = load_package(root)
        if (package_key(package) != package_key(binding) or package.metadata.name != binding.name
                or package.metadata.version != binding.version):
            raise ContextCanonError("Retained package differs from the accepted catalog")
        roots.append(root)
    if supplied and {p.resolve() for p in supplied} != {p.resolve() for p in roots}:
        raise ContextCanonError("A recorded STEP 07 catalog cannot be replaced for closure")
    return tuple(roots)


def _publication(snapshot, evidence, workspace, catalog):
    # These readers validate retained records. Do not call onboarding initializers
    # (some also refresh the human PLAN or freeze an enclosing Parent).
    plan = _bytes(workspace.plan_path).decode("utf-8")
    if (WORKSPACE_MARKER not in _bytes(workspace.readme_path).decode("utf-8")
            or PLAN_MARKER not in plan
            or _checkpoint_snapshot(_checkpoint_block(plan, workspace.plan_path)) != _snapshot_label(snapshot)):
        raise ContextCanonError("Workspace PLAN does not identify the selected run")
    acceptance = _record(snapshot / "placement-acceptance.json")
    proposal = load_onboarding_placement_proposal(
        workspace.placement_proposal_path, snapshot, workspace.structure_proposal_path,
        workspace.structure_path, catalog_package_roots=catalog,
    )
    review = load_placement_review(workspace.placement_path, proposal, snapshot)
    expected = {
        "schema": PLACEMENT_ACCEPTANCE_SCHEMA, "evidence_digest": evidence.evidence_digest,
        "proposal_digest": proposal.proposal_digest, "structure_digest": proposal.structure_digest,
        "review_digest": review.review_digest, "followups": [row.to_dict() for row in _followups(review)],
    }
    nodes = acceptance.get("nodes")
    if (not isinstance(nodes, dict) or set(nodes) != {node.key for node in proposal.structure.nodes}
            or any(not isinstance(nodes[node.key], dict) or nodes[node.key].get("path") != node.path
                   for node in proposal.structure.nodes) or not review.is_complete
            or any(acceptance.get(k) != v for k, v in expected.items())):
        raise ContextCanonError("Publication does not match the completed review and validated results")
    retained = {p.name: handoff._sha256(_bytes(p)) for p in (
        workspace.structure_proposal_path, workspace.placement_proposal_path,
        snapshot / "placement-acceptance.json",
    )}
    return retained


def _selection(root, spec):
    manifest = _record(root / handoff.HANDOFF_CONTROL_DIR / handoff.HANDOFF_MANIFEST_NAME)
    rows = manifest.get("evidence")
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ContextCanonError(f"Invalid STEP {spec.step} handoff Evidence list")
    return {"evidence": [row.get("path") for row in rows],
            "result": _kind(root / handoff.HANDOFF_CONTROL_DIR / handoff.HANDOFF_RESULT_NAME),
            "zip": _kind(root.with_suffix(".zip"))}


def _task_files(root, spec, evidence, workspace, selection):
    instruction = _bytes(workspace.root / spec.instruction_name)
    entries = handoff._selected_evidence(evidence, selection["evidence"])
    # The normal helper may create the initial freeze. Closure only reads one.
    _bytes(evidence.root / "enclosing-parent.json")
    parent = handoff._enclosing_parent_context(evidence.root)
    manifest = handoff._manifest(spec, evidence, entries, instruction, parent)
    raw = (json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()
    files = handoff._expected_inputs(root, spec, evidence, entries, instruction, raw, parent)
    if selection["zip"]:
        archive = io.BytesIO()
        handoff._encode_zip(archive, root, files, spec.directory_name)
        files[root.with_suffix(".zip")] = archive.getvalue()
    if selection["result"]:
        files[root / handoff.HANDOFF_CONTROL_DIR / handoff.HANDOFF_RESULT_NAME] = _bytes(
            workspace.root / spec.proposal_name)
    return files


def _tasks(repository, project, evidence, workspace, prior):
    choices = {}
    files = {}
    roots = []
    for step in handoff.semantic_handoff_steps():
        spec = handoff.handoff_spec(step)
        central = handoff_path(project, evidence.evidence_digest, step)
        legacy = workspace.root / handoff.handoff_relative_paths(step)[0]
        for root in (central, legacy):
            _directory(root)
            key = root.relative_to(repository).as_posix()
            marker = root / HANDOFF_MARKER
            # Keep central locator ownership until the whole directory is empty.
            present = _files(root)
            if root == central:
                present.discard(marker)
            archive = root.with_suffix(".zip")
            if _kind(archive):
                present.add(archive)
            if prior is None and not present:
                continue
            if prior is not None and key not in prior:
                if present:
                    raise ContextCanonError(f"Unreviewed handoff appeared: {root}")
                continue
            selection = _selection(root, spec) if prior is None else prior[key]
            if (not isinstance(selection, dict) or set(selection) not in ({"evidence", "zip", "result"}, {"evidence", "zip", "result", "compact"})
                    or ("compact" in selection and selection["compact"] is not True)
                    or not isinstance(selection["evidence"], list)
                    or type(selection["zip"]) is not bool or type(selection["result"]) is not bool):
                raise ContextCanonError("Invalid handoff selection in closure receipt")
            wanted = _task_files(root, spec, evidence, workspace, selection)
            manifest = root / handoff.HANDOFF_CONTROL_DIR / handoff.HANDOFF_MANIFEST_NAME
            compact = {manifest}
            if selection["result"]:
                compact.add(root / handoff.HANDOFF_CONTROL_DIR / handoff.HANDOFF_RESULT_NAME)
            if (prior is None and not selection["zip"] and present == compact
                    and handoff._committed_manifest(project, manifest, wanted[manifest])):
                selection["compact"] = True
            if selection.get("compact"):
                wanted = {p: wanted[p] for p in compact}
            if present - wanted.keys() or (prior is None and present != wanted.keys()):
                raise ContextCanonError(f"Unexpected or missing files in reviewed handoff: {root}")
            for path in present:
                if _bytes(path) != wanted[path]:
                    raise ContextCanonError(f"Handoff bytes differ from retained inputs or validated result: {path}")
            choices[key] = selection
            files.update(wanted)
            roots.append((root, marker if root == central else None))
    if prior is not None and choices != prior:
        raise ContextCanonError("Handoff ownership no longer matches the reviewed locations")
    return choices, files, roots


def reset_closure_records(snapshot, project, workspace):
    """Preflight the selected run before reset; finish exact cleanup after journal reversal."""
    from .onboarding_handoff import _sha256

    repo = find_repo_root(project)
    locator = snapshot.relative_to(repo).as_posix()
    base = _directory(repo / ".context" / "closed")
    from .onboarding_full_closure import _closure_slot
    _, full, _ = _closure_slot(repo, locator)
    if full and full["phase"] != "complete":
        raise ContextCanonError("Finish the pending full closure before resetting onboarding")
    receipt = snapshot / "closure-13.json"
    old = _read(receipt)
    if old is None:
        return None
    record = _record(receipt)
    plan = record.get("plan")
    if (record.get("phase") != "complete" or not isinstance(plan, dict)
            or plan.get("schema") != "contextcanon/onboarding-closure/v1" or plan.get("step") != 13
            or plan.get("project") != project.relative_to(repo).as_posix()
            or plan.get("workspace") != workspace.relative_to(repo).as_posix()
            or plan.get("evidence") != load_evidence_snapshot(snapshot).evidence_digest
            or record.get("revision") != _sha256(_canonical(plan))):
        raise ContextCanonError("Finish or recover provisional closure before resetting onboarding")
    archive = _directory(base / "superseded") / (record["revision"] + ".json")
    archived = _read(archive)
    if archived not in (None, old):
        raise ContextCanonError("Conflicting superseded closure receipt")
    copies = {}
    for step in handoff.semantic_handoff_steps():
        path = snapshot / f"validated-step-{step:02d}.json"
        data = _read(path)
        if data is None and archived == old:
            continue
        if data is None or _sha256(data) != plan["retained"].get(handoff.handoff_spec(step).proposal_name):
            raise ContextCanonError(f"Changed validated result before reset: {path}")
        copies[path] = data

    def finish():
        archive.parent.mkdir(parents=True, exist_ok=True)
        _write(archive, archived, old)
        for path, data in copies.items():
            _remove(path, data)
        _remove(receipt, old)
    return finish


def provisional_close(snapshot, *, workspace=None, catalog=(), apply=False, expected=None):
    snapshot = _directory(Path(snapshot))
    project = project_root_from_snapshot(snapshot)
    repository = find_repo_root(project)
    evidence = load_evidence_snapshot(snapshot)
    if run_path(project, evidence.evidence_digest, create=False) != snapshot:
        raise ContextCanonError("Snapshot is not the selected project's owned onboarding run")
    migration = _receipt_path(project)
    if migration.exists() and _record(migration).get("phase") != "complete":
        raise ContextCanonError("Finish the pending onboarding migration before closure")
    work = OnboardingWorkspace(_directory(Path(workspace) if workspace else default_workspace(project)))
    if not work.root.is_relative_to(repository):
        raise ContextCanonError("Closure requires a Git-restorable workspace inside the selected repository")
    catalog = _catalog(snapshot, project, catalog)
    retained = _publication(snapshot, evidence, work, catalog)
    results = {snapshot / f"validated-step-{step:02d}.json": _bytes(work.root / handoff.handoff_spec(step).proposal_name)
               for step in handoff.semantic_handoff_steps()}
    for path, data in results.items():
        if _read(path) not in (None, data):
            raise ContextCanonError(f"Conflicting retained validated proposal: {path}")
    receipt = snapshot / "closure-13.json"
    old = _read(receipt)
    prior = _record(receipt) if old is not None else None
    if prior is not None and (prior.get("phase") not in {"pending", "complete"}
                              or not isinstance(prior.get("plan"), dict)
                              or not isinstance(prior["plan"].get("tasks"), dict)):
        raise ContextCanonError(f"Invalid provisional closure receipt: {receipt}")
    choices, files, roots = _tasks(repository, project, evidence, work,
                                   prior["plan"]["tasks"] if prior else None)
    plan = {"schema": "contextcanon/onboarding-closure/v1", "step": 13,
            "project": project.relative_to(repository).as_posix(), "evidence": evidence.evidence_digest,
            "workspace": work.root.relative_to(repository).as_posix(), "retained": retained,
            "tasks": choices, "delete": {p.relative_to(repository).as_posix(): handoff._sha256(data)
                                         for p, data in sorted(files.items())}}
    revision = handoff._sha256(_canonical(plan))
    if prior and (prior["plan"] != plan or prior.get("revision") != revision):
        raise ContextCanonError("Closure receipt differs from retained publication or exact deletion plan")
    phase = prior["phase"] if prior else "preview"
    present = [p for p in files if _kind(p)]
    if phase == "complete" and any(_read(p) != data for p, data in results.items()):
        raise ContextCanonError("Missing retained validated proposal after closure")
    if phase == "complete" and present:
        raise ContextCanonError("Handoff files were recreated after provisional closure")
    result = {"plan": plan, "revision": revision, "phase": phase,
              "remaining": len(present), "receipt": receipt.relative_to(repository).as_posix()}
    if not apply:
        return result
    if expected != revision:
        raise ContextCanonError("Closure apply requires the exact revision from preview")
    if phase == "complete":
        return result
    def record(phase):
        return _canonical({"plan": plan, "revision": revision, "phase": phase})
    pending = record("pending")
    _write(receipt, old, pending)
    for path, data in results.items():
        if _read(path) != data:
            _write(path, None, data)
    for path in present:
        _directory(path.parent)
        _remove(path, files[path])
    for root, marker in roots:
        prune_empty_owned_directories(root)
        if marker is not None and _files(root) == {marker}:
            # handoff_path revalidates the owning project, run, step and token.
            step = _record(marker).get("step")
            if handoff_path(project, evidence.evidence_digest, step) != root:
                raise ContextCanonError("Handoff owner changed during closure")
            marker.unlink()
        if _files(root):
            raise ContextCanonError(f"New files appeared during handoff closure: {root}")
        remove_empty_directory(root)
    if any(_kind(path) for path in files):
        raise ContextCanonError("Reviewed handoff files reappeared during closure")
    _write(receipt, pending, record("complete"))
    return dict(result, phase="complete", remaining=0)
