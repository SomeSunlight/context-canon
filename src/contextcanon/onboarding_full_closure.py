"""STEP 14. Keep a project-owned receipt and findings outside the retired run."""

from __future__ import annotations

import subprocess
from pathlib import Path

from .compiler import Compiler
from .fs_cleanup import prune_empty_owned_directories, remove_empty_directory
from .onboarding import project_root_from_snapshot
from .onboarding_closure import _catalog, _publication, _bytes, _directory, _files, _record, provisional_close
from .onboarding_handoff import _sha256
from .onboarding_migration import RUN_FILES, _path, _receipt_path, _validate_receipt
from .onboarding_placement import load_onboarding_placement_proposal
from .onboarding_placement_review import load_placement_review
from .onboarding_placement_split_review import SPLIT_LAYOUT_MARKER, placement_finding_path, placement_source_edit_path
from .onboarding_proposal import load_evidence_snapshot
from .onboarding_reset import _ARTIFACT_STEPS
from .onboarding_storage import RUN_MARKER, default_workspace
from .onboarding_workspace import (
    INVENTORY_GUIDE_NAME, INVENTORY_NAME, PLAN_NAME, README_NAME, OnboardingWorkspace,
)
from .outputs import check_outputs
from .parser import ContextCanonError, find_repo_root
from .typed_workspace import _canonical, _kind, _read, _remove, _write
from .version_store import package_key
from .onboarding_storage import binding_from_row


def _inventory(root):
    _directory(root)
    return {p.relative_to(root).as_posix(): _sha256(_bytes(p)) for p in sorted(_files(root))}


def _maintenance(repo, project, nodes):
    compiler = Compiler(repo)
    current = {}
    for key, row in sorted(nodes.items()):
        node = project if row["path"] == "." else _path(project, row["path"])
        compiled = compiler.compile(node)
        drift = check_outputs(compiled)
        if compiled.metadata.id != row["node_id"] or drift:
            raise ContextCanonError(f"Accepted Node identity or generated outputs differ at {node}: {drift}")
        current[key] = {"node_id": compiled.metadata.id, "path": row["path"],
                        "normalized_digest": compiled.normalized_digest, "package_digest": compiled.package_digest}
    return current


def _git_state(repo, paths):
    # Explicit literals, read-only index and NUL-delimited output support unusual filenames.
    command = ["git", "--no-optional-locks", "--literal-pathspecs", "-C", str(repo), "status",
               "--porcelain=v1", "-z", "--untracked-files=all", "--ignored", "--no-renames",
               "--", *(p.relative_to(repo).as_posix() for p in paths)]
    result = subprocess.run(command, check=True, capture_output=True)
    return [row.decode("utf-8", "backslashreplace") for row in result.stdout.split(b"\0") if row]


def _preview(repo, snapshot, workspace, catalog, *, detached_work=None):
    project = project_root_from_snapshot(snapshot)
    catalog = _catalog(snapshot, project, catalog)
    original = _directory(workspace or default_workspace(project))
    work = OnboardingWorkspace(detached_work or original)
    evidence = load_evidence_snapshot(snapshot)
    if detached_work is None:
        closed = provisional_close(snapshot, workspace=original, catalog=catalog)
    else:
        closed = _record(snapshot / "closure-13.json")
        retained = _publication(snapshot, evidence, work, catalog)
        if (closed["plan"]["retained"] != retained
                or closed["plan"]["workspace"] != original.relative_to(repo).as_posix()
                or closed["revision"] != _sha256(_canonical(closed["plan"]))):
            raise ContextCanonError("Detached workspace differs from the validated provisional closure")
    if closed["phase"] != "complete":
        raise ContextCanonError("Complete reviewed STEP 13 before full closure")
    acceptance = _record(snapshot / "placement-acceptance.json")
    proposal = load_onboarding_placement_proposal(work.placement_proposal_path, snapshot,
                                                 work.structure_proposal_path, work.structure_path,
                                                 catalog_package_roots=catalog)
    review = load_placement_review(work.placement_path, proposal, snapshot)
    work_paths = {work.root / name for name in (*_ARTIFACT_STEPS, PLAN_NAME, README_NAME,
                                                INVENTORY_GUIDE_NAME, INVENTORY_NAME)}
    split = SPLIT_LAYOUT_MARKER in _bytes(work.placement_path).decode("utf-8")
    if split:
        work_paths.update(placement_finding_path(work.placement_path, item) for item in proposal.items)
        work_paths.update(placement_source_edit_path(work.placement_path, edit) for edit in review.source_edits)
    run_paths = {snapshot / name for name in (*RUN_FILES, RUN_MARKER, "closure-13.json",
                                               "validated-step-04.json", "validated-step-08.json")}
    run_paths.update(snapshot / "evidence" / row.path for row in evidence.entries)
    reusable = snapshot / "reusable-contexts.json"
    if reusable.exists():
        for row in _record(reusable).get("catalog_packages", []):
            binding = binding_from_row(row)
            run_paths.add(snapshot / "catalog-provenance" / (package_key(binding) + ".json"))
            # Only retire legacy catalog copies authenticated against an independently retained version.
            from .onboarding_migration import PROVENANCE, _package
            from .version_store import version_path
            old = snapshot / "reusable-context-packages" / binding.package_digest
            if old.exists():
                _, frozen = _package(old, binding, provenance=True)
                _, durable = _package(version_path(project, binding), binding)
                if durable != frozen:
                    raise ContextCanonError("Historical Catalog needs an independent exact retained package")
                run_paths.update(old / rel for rel in frozen)
                run_paths.add(old / PROVENANCE)
    for root, owned in ((snapshot, run_paths), (work.root, work_paths)):
        unknown = sorted(_files(root) - owned)
        if unknown:
            raise ContextCanonError(f"Unrecognized files in selected onboarding state: {unknown}")
    if (original == repo or original.is_relative_to(repo / ".context")
            or project.is_relative_to(original) or snapshot.is_relative_to(original)):
        raise ContextCanonError("Workspace overlaps project authority or shared storage")
    nodes = _maintenance(repo, project, acceptance["nodes"])
    items = {item.id: item for item in proposal.items}
    followups = [{"finding": row, "evidence": [ref.to_dict() for ref in items[row["proposal_id"]].evidence]}
                 for row in acceptance["followups"]]
    extra = {}
    inventory = snapshot.parent / "inventory-acceptance.json"
    if inventory.exists() and _record(inventory).get("evidence_digest") == evidence.evidence_digest:
        extra["inventory"] = _sha256(_bytes(inventory))
    migration = _receipt_path(project)
    if migration.exists():
        value = _record(migration)
        if value.get("phase") != "complete":
            raise ContextCanonError("Finish the pending migration before full closure")
        if _validate_receipt(project, repo, value)[1] == snapshot:
            extra["migration"] = _sha256(_bytes(migration))
    return {"schema": "contextcanon/onboarding-full-closure/v1", "step": 14,
            "project": project.relative_to(repo).as_posix(), "snapshot": snapshot.relative_to(repo).as_posix(),
            "workspace": original.relative_to(repo).as_posix(), "evidence": evidence.evidence_digest,
            "provisional_revision": closed["revision"], "publication": closed["plan"]["retained"]["placement-acceptance.json"],
            "nodes": nodes, "followups": followups, "work_files": _inventory(work.root),
            "run_files": _inventory(snapshot), "other_records": extra}


def _verify_tree(root, expected, *, partial=False):
    actual = _inventory(root)
    if (not partial and actual != expected) or any(expected.get(p) != sha for p, sha in actual.items()):
        raise ContextCanonError(f"Retirement inventory changed at {root}. Restore the reviewed bytes and retry.")
    return actual


def _closure_slot(repo, locator):
    """Follow completed runs at a reused Evidence locator without changing old receipts."""
    key = _sha256(locator.encode())
    previous = None
    while True:
        directory = _directory(repo / ".context/closed" / key[:20])
        receipt = directory / "closure.json"
        if not _kind(receipt):
            return directory, None, previous
        record = _record(receipt)
        plan = record.get("plan")
        if (not isinstance(plan, dict) or plan.get("schema") != "contextcanon/onboarding-full-closure/v1"
                or plan.get("snapshot") != locator or plan.get("previous_closure") != previous
                or record.get("phase") not in {"reserved", "retiring", "complete"}
                or record.get("revision") != _sha256(_canonical(plan))):
            raise ContextCanonError("Invalid full closure receipt")
        successor = _sha256(_canonical([locator, record["revision"]]))
        next_dir = _directory(directory.parent / successor[:20])
        if record["phase"] != "complete" or not _kind(next_dir / "closure.json"):
            return directory, record, previous
        key, previous = successor, record["revision"]


def full_close(snapshot, *, workspace=None, catalog=(), apply=False, expected=None):
    snapshot = _directory(Path(snapshot))
    repo = find_repo_root(snapshot)
    locator = snapshot.relative_to(repo).as_posix()
    directory, saved, previous = _closure_slot(repo, locator)
    if (saved and saved["phase"] == "complete" and snapshot.exists()
            and not (apply and expected == saved["revision"])):
        previous = saved["revision"]
        directory = _directory(directory.parent / _sha256(_canonical([locator, previous]))[:20])
        saved = None
    receipt = directory / "closure.json"

    def current_plan(selected_workspace, detached_work=None):
        plan = _preview(repo, snapshot, selected_workspace, catalog, detached_work=detached_work)
        if previous is not None:
            plan["previous_closure"] = previous
        return plan

    if saved is None:
        if directory.exists() and any(directory.iterdir()):
            raise ContextCanonError(f"Unowned closure destination: {directory}")
        plan = current_plan(workspace)
        phase = "preview"
    else:
        plan, phase = saved["plan"], saved["phase"]
    revision = _sha256(_canonical(plan))
    project = repo if plan["project"] == "." else _path(repo, plan["project"])
    work = _path(repo, plan["workspace"])
    if workspace is not None and _directory(Path(workspace)) != work:
        raise ContextCanonError("Workspace differs from the reviewed closure")
    if (not snapshot.is_relative_to(repo / ".context/onboarding") and
            not snapshot.is_relative_to(project / ".context/onboarding")):
        raise ContextCanonError("Closure run is outside onboarding storage")
    if (project.is_relative_to(work) or work.is_relative_to(repo / ".context")
            or snapshot.is_relative_to(work)):
        raise ContextCanonError("Unsafe workspace retirement scope")
    result = {"plan": plan, "revision": revision, "phase": phase,
              "receipt": receipt.relative_to(repo).as_posix()}
    if phase == "complete":
        return dict(result, live_locator_reused=snapshot.exists() or work.exists())
    if not apply:
        result["git_status"] = _git_state(repo, [snapshot, work])
        return result
    if expected != revision:
        raise ContextCanonError("Full closure requires the exact reviewed revision")
    def record(state):
        return _canonical({"revision": revision, "phase": state, "plan": plan})
    directory.mkdir(parents=True, exist_ok=True)
    if phase == "preview":
        _write(receipt, None, record("reserved"))
        phase = "reserved"
    groups = [(work, directory / "w", plan["work_files"]), (snapshot, directory / "r", plan["run_files"])]
    if phase == "reserved":
        # Nothing is unlinked before both complete preimages have been moved and ordinary
        # maintenance succeeds without either run locator. Same-filesystem rename only.
        for source, held, manifest in groups:
            if source.exists() == held.exists():
                raise ContextCanonError(f"Ambiguous retirement state for {source}")
            _verify_tree(source if source.exists() else held, manifest)
        if snapshot.exists():
            if project_root_from_snapshot(snapshot) != project:
                raise ContextCanonError("Receipt differs from the project owning the live run")
            held_workspace = None if work.exists() else groups[0][1]
            if current_plan(work, detached_work=held_workspace) != plan:
                raise ContextCanonError("Live retirement selection differs from the reviewed plan")
        elif work.exists():
            raise ContextCanonError("Unexpected live workspace after run detachment")
        for source, held, manifest in groups:
            if source.exists():
                _verify_tree(source, manifest)
                source.rename(held)
        for _, held, manifest in groups:
            _verify_tree(held, manifest)
        try:
            if _maintenance(repo, project, plan["nodes"]) != plan["nodes"]:
                raise ContextCanonError("Independent maintenance changed with onboarding state detached")
        except (OSError, ContextCanonError):
            # Both complete verified preimages still exist. Restore their original paths
            # so a failed independence check does not leave normal onboarding unavailable.
            for source, held, manifest in reversed(groups):
                _verify_tree(held, manifest)
                if source.exists():
                    raise ContextCanonError(f"Cannot restore over new data: {source}")
                held.rename(source)
            _remove(receipt, record("reserved"))
            remove_empty_directory(directory)
            raise
        _write(receipt, record("reserved"), record("retiring"))
    for source, held, manifest in groups:
        if source.exists():
            raise ContextCanonError(f"Live onboarding state reappeared during retirement: {source}")
        _verify_tree(held, manifest, partial=True)
    if _maintenance(repo, project, plan["nodes"]) != plan["nodes"]:
        raise ContextCanonError("Current Context changed since closure review")
    extras = {"inventory": snapshot.parent / "inventory-acceptance.json", "migration": _receipt_path(project)}
    for key, digest in plan["other_records"].items():
        path = extras[key]
        if path.exists():
            record_value = _record(path)
            if (_sha256(_bytes(path)) != digest or record_value.get("evidence_digest") != plan["evidence"]
                    or (key == "migration" and (_validate_receipt(project, repo, record_value)[1] != snapshot
                                                or record_value.get("phase") != "complete"))):
                raise ContextCanonError(f"Shared onboarding record changed: {path}")
    for _, held, manifest in groups:
        for rel, digest in _verify_tree(held, manifest, partial=True).items():
            path = _path(held, rel)
            data = _bytes(path)
            if _sha256(data) != digest:
                raise ContextCanonError(f"Retired file changed: {path}")
            _remove(path, data)
        prune_empty_owned_directories(held)
        if _files(held):
            raise ContextCanonError(f"Unknown data appeared in {held}")
        remove_empty_directory(held)
    for key, digest in plan["other_records"].items():
        path = extras[key]
        if path.exists():
            data = _bytes(path)
            if _sha256(data) != digest:
                raise ContextCanonError(f"Refusing changed shared onboarding record: {path}")
            _remove(path, data)
    _write(receipt, record("retiring"), record("complete"))
    return dict(result, phase="complete")
