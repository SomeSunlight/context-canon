"""Reviewed, recoverable Resource relocation for isolated typed workspaces.

Reuse the compiler's real closure and existing Markdown inbound/closure
checks. The prospective view is read-only. A pending marker blocks normal
workspace operations until exact completion or explicit cancellation.
"""
from __future__ import annotations

from dataclasses import asdict, replace
import os
from pathlib import PurePosixPath

from .diff import diff_compiled
from .resources import _live_dependencies, _inbound_markdown_links
from .snapshot_engine import ObjectRef
from .typed_acceptance import _decode, _fingerprint, _ref, _state, accepted_state
from .typed_nodes import NODE_FILE, NodeAuthority, TypedNodeError
from .typed_workspace import (
    LEGACY, RESOURCE_PENDING, _canonical, _kind, _read, _relative, _remove, _write,
)

SCHEMA = "contextcanon/resource-move-review/v1"
HISTORICAL_SCHEMA = "contextcanon/resource-move-review/v2"
PENDING = "contextcanon/resource-move-pending/v1"
RESERVED = {NODE_FILE.casefold(), LEGACY.casefold(), "context.md",
            "agents.md", ".goosehints", ".contextcanon.yaml", ".contextcanon.yml"}
SKIP = {".git", ".context", "context", ".contextcanon-handoff"}


def _complete_scope(w):
    """Do not move a shared file while an authored Node is outside the scope."""
    w._check_fixture()
    found = set()
    def failed(exc):
        raise TypedNodeError(f"Cannot inspect complete Resource move scope: {exc}") from exc
    for folder, dirs, files in os.walk(w.repo, followlinks=False, onerror=failed):
        dirs[:] = [d for d in dirs if d.casefold() not in SKIP]
        if NODE_FILE in files or LEGACY in files:
            from pathlib import Path
            found.add(Path(folder).relative_to(w.repo).as_posix())
    if found != set(w.paths):
        raise TypedNodeError("Resource move requires the complete explicit repository Node scope")


def _path(w, rel):
    rel = _relative(rel)
    if rel == "." or PurePosixPath(rel).name.casefold() in RESERVED:
        raise TypedNodeError("Resource move cannot address a Node authority or generated/control file")
    current = w.repo
    for part in PurePosixPath(rel).parts[:-1]:
        current /= part
        if not _kind(current, directory=True):
            raise TypedNodeError("Resource move directory missing")
    path = current / PurePosixPath(rel).name
    _kind(path)
    return path


def _paths(w, old, new):
    _complete_scope(w)
    source, destination = _path(w, old), _path(w, new)
    if (source == destination or str(source).casefold() == str(destination).casefold()
            or source.suffix.casefold() != destination.suffix.casefold()):
        raise TypedNodeError("Resource move requires distinct paths with the same file type")
    roots = [w._node(p) for p in w.paths]
    def owner(path):
        return max((r for r in roots if path.is_relative_to(r)),
                   key=lambda r: len(r.parts), default=None)
    if owner(source) != owner(destination):
        raise TypedNodeError("Resource move crosses Context Node physical boundaries")
    return source, destination


def _relocate(w, authorities, source, destination):
    """Rewrite every authorized semantic owner; preserve the registered IDs."""
    changed, ids = {}, set()
    for root, node in authorities.items():
        topics = []
        found = False
        for topic in node.topics:
            targets = []
            for target in topic.targets:
                if target.kind == "resource" and (root / target.locator).resolve() == source:
                    if target.resource_id is None:
                        raise TypedNodeError("Register every affected Resource before moving it")
                    ids.add((node.metadata.id, target.resource_id))
                    locator = os.path.relpath(destination, root).replace(os.sep, "/")
                    target = replace(target, locator=locator)
                    found = True
                targets.append(target)
            topics.append(replace(topic, targets=tuple(targets)))
        if found:
            replacement = replace(node, topics=tuple(topics))
            replacement.validate()
            changed[root] = replacement
    if not changed:
        raise TypedNodeError("No registered authored Resource references the selected path")
    return changed, sorted(ids)


def _preview(w, registry, authorities, revisions, source, destination, content):
    # Preserve the existing relative Markdown closure safety contract,
    # including directory targets which do not enter package file content.
    before_links = _live_dependencies(w.repo, source, root_content=content)
    after_links = _live_dependencies(w.repo, destination, root_content=content)
    if before_links != after_links:
        raise TypedNodeError("Resource move changes relative Markdown closure")
    replacements, identities = _relocate(w, authorities, source, destination)
    before = w._compile(authorities, registry, file_overrides={source: content, destination: None})
    changed = {**authorities, **replacements}
    updated = {**revisions, **{p: ObjectRef.of(n.encode()) for p, n in replacements.items()}}
    after = w._compile(changed, registry, file_overrides={source: None, destination: content})
    observed, prospective = _fingerprint(w, before, revisions), _fingerprint(w, after, updated)
    for p in before:
        if p not in replacements and observed[p.relative_to(w.repo).as_posix()] != prospective[p.relative_to(w.repo).as_posix()]:
            raise TypedNodeError("Resource move would change another Node outside its reviewed locator rewrites")
    changes = {}
    for path, node in sorted(replacements.items()):
        rel = path.relative_to(w.repo).as_posix()
        changes[rel] = {"before": asdict(revisions[path]),
                        "after": asdict(w.store.put(node.encode()))}
    return {"observed": observed, "preview": prospective, "changes": changes,
            "identities": [list(pair) for pair in identities],
            "effects": {p.relative_to(w.repo).as_posix(): diff_compiled(before[p], after[p]).to_dict()
                        for p in sorted(replacements)}}


def review_move(w, old, new, *, expected, historical=False, write_through=False):
    """Seal a review before moving, or reconstruct from exact historical evidence."""
    if historical and write_through:
        raise TypedNodeError("Historical rename review cannot checkpoint an unresolved move")
    with w._locked(write_through=write_through):
        receipt = w._receipt()
        authorities, revisions, registry = w._active_inputs(receipt)
        source, destination = _paths(w, old, new)
        left, right = _read(source), _read(destination)
        baseline = None
        if historical:
            from .typed_resource_history import historical as prior_resource
            baseline, content, deps = prior_resource(w, receipt, authorities, old)
            if (left is not None or right != content or ObjectRef.of(content) != expected):
                raise TypedNodeError("Historical Resource candidate does not match exact prior bytes")
            if _live_dependencies(w.repo, destination) != deps:
                raise TypedNodeError("Historical Resource candidate changes prior Markdown closure")
        else:
            content = left
            if content is None or ObjectRef.of(content) != expected or right is not None:
                raise TypedNodeError("Resource move source revision or destination precondition failed")
        for p in authorities:
            raw = _read(p / NODE_FILE)
            if raw is None or ObjectRef.of(raw) != revisions[p]:
                raise TypedNodeError("Authority changed during Resource move review")
            w.store.put(raw)
        data = {"schema": SCHEMA, "conversion": asdict(ObjectRef.of(receipt.encode())),
                "acceptance_head": _state(w)[1]["head"], "old": old, "new": new,
                "resource": asdict(w.store.put(content)),
                "inbound_markdown_links": list(_inbound_markdown_links(w.repo, source))}
        if baseline is not None:
            data.update(schema=HISTORICAL_SCHEMA, historical_baseline=asdict(baseline))
        data.update(_preview(w, registry, authorities, revisions, source, destination, content))
        if (w._load(receipt)[1] != revisions or _read(source) != left
                or _read(destination) != right):
            raise TypedNodeError("Resource or authority changed during review")
        ref = w.store.put(_canonical(data))
        if write_through:
            from .durable_workspace import retain_review
            retain_review(w, "move-review", ref)
        return {"status": "reviewed-not-moved", "review": asdict(ref), **data}


def _load_review(w, ref):
    content = w.store.read(ref)
    import json
    try:
        schema = json.loads(content)["schema"]
    except (ValueError, TypeError, KeyError) as exc:
        raise TypedNodeError("Invalid Resource move review") from exc
    keys = ("conversion", "acceptance_head", "old", "new", "resource",
            "inbound_markdown_links", "observed", "preview", "changes", "identities", "effects")
    if schema == HISTORICAL_SCHEMA:
        return _decode(content, (*keys, "historical_baseline"), HISTORICAL_SCHEMA)
    return _decode(content, keys, SCHEMA)


def _review_inputs(w, receipt, review, *, pending):
    """Reconstruct exact before/after views from sealed bytes, never rewrite to preview."""
    w._active(receipt)
    if (review["conversion"] != asdict(ObjectRef.of(receipt.encode()))
            or review["acceptance_head"] != _state(w)[1]["head"]):
        raise TypedNodeError("Stale or foreign Resource move review")
    approved, registry = accepted_state(w, receipt, allow_resource_pending=pending)
    source, destination = _paths(w, review["old"], review["new"])
    content = w.store.read(_ref(review["resource"]))
    left, right = _read(source), _read(destination)
    if (left not in (None, content) or right not in (None, content)
            or (left is None and right is None)):
        raise TypedNodeError("Resource move has unknown or missing bytes; preserve evidence")
    if left is not None and right is not None and not os.path.samefile(source, destination):
        raise TypedNodeError("Resource move destination is an unrelated existing file")
    if set(review["observed"]) != set(w.paths) or not set(review["changes"]) <= set(w.paths):
        raise TypedNodeError("Resource move review scope mismatch")
    authorities, revisions, staged = {}, {}, []
    for rel in w.paths:
        root = w._node(rel)
        rev = _ref(review["observed"][rel]["authority"])
        before = w.store.read(rev)
        current = _read(root / NODE_FILE)
        if rel in review["changes"]:
            item = review["changes"][rel]
            if item["before"] != asdict(rev):
                raise TypedNodeError("Resource move review authority mismatch")
            after = w.store.read(_ref(item["after"]))
            if current != before and not (pending and current == after):
                raise TypedNodeError("Resource move has unknown consumer bytes; preserve evidence")
            staged.append((root / NODE_FILE, current, before, after))
        elif current != before:
            raise TypedNodeError("Stale Resource move review: another authority changed")
        node = NodeAuthority.decode(before)
        w._check_edit(approved[rel], node)
        authorities[root], revisions[root] = node, rev
    if review["schema"] == HISTORICAL_SCHEMA:
        from .typed_resource_history import historical as prior_resource
        _, prior, deps = prior_resource(w, receipt, authorities, review["old"],
                                         ref=_ref(review["historical_baseline"]))
        if prior != content or _live_dependencies(w.repo, destination, root_content=content) != deps:
            raise TypedNodeError("Historical Resource evidence or closure changed")
    computed = _preview(w, registry, authorities, revisions, source, destination, content)
    if any(_canonical(computed[k]) != _canonical(review[k]) for k in computed):
        raise TypedNodeError("Resource move reviewed effect changed; preserve evidence")
    return source, destination, content, left, right, staged, registry


def _place(source, destination, content):
    # Do not clobber a destination, and retain filesystem mode/bytes by hard link.
    if _read(destination) is None:
        if _read(source) != content:
            raise TypedNodeError("Resource move source changed")
        os.link(source, destination)
    if _read(destination) != content:
        raise TypedNodeError("Resource move destination changed")


def _finish(w, receipt, marker, raw, *, cancel=False):
    ref = _ref(marker["review"])
    review = _load_review(w, ref)
    old, new, content, _, _, staged, registry = _review_inputs(w, receipt, review, pending=True)
    # Cancelling a reconciliation restores the externally moved file state
    # present at its start, not an unsolicited reverse filesystem rename.
    keep_new = not cancel or marker["mode"] == "reconcile"
    source, destination = (old, new) if keep_new else (new, old)
    _place(source, destination, content)
    for path, current, before, after in staged:
        _write(path, current, before if cancel else after)
    if _read(source) is not None:
        _remove(source, content)
    # Check actual committed bytes against the reviewed full compilation.
    # A cancelled external reconciliation intentionally restores the original
    # unresolved locator state, so only successful moves and normal cancels
    # can compile the real filesystem without a virtual before view.
    if not cancel or marker["mode"] == "move":
        approved, _ = accepted_state(w, receipt, allow_resource_pending=True)
        authorities, revisions = {}, {}
        for rel in w.paths:
            root = w._node(rel)
            data = _read(root / NODE_FILE)
            if data is None:
                raise TypedNodeError("Resource move authority disappeared")
            node = NodeAuthority.decode(data)
            w._check_edit(approved[rel], node)
            authorities[root], revisions[root] = node, ObjectRef.of(data)
        compiled = w._compile(authorities, registry)
        if _fingerprint(w, compiled, revisions) != review["observed" if cancel else "preview"]:
            raise TypedNodeError("Resource move final compilation differs; operation remains pending")
    outcome = "cancelled" if cancel else "moved"
    evidence = _outcome_bytes(ref, marker["mode"], outcome)
    record = w.store.put(evidence)
    path = w.control / ("resource-move-" + record.sha256 + ".json")
    existing = _read(path)
    if existing not in (None, evidence):
        raise TypedNodeError("Resource move outcome evidence collision")
    _write(path, existing, evidence)
    _remove(w.control / RESOURCE_PENDING, raw)
    return {"status": outcome, "review": asdict(ref), "evidence": asdict(record),
            "old": review["old"], "new": review["new"],
            "identities": review["identities"], "inbound_markdown_links": review["inbound_markdown_links"]}


def _outcome_bytes(ref, mode, status):
    return _canonical({"schema": "contextcanon/resource-move-outcome/v1",
                       "review": asdict(ref), "mode": mode, "status": status})


def _start_locked(w, review_ref, *, reconcile, cancel=False):
    """Start the exact reviewed transition under the caller's locks."""
    receipt = w._receipt()
    accepted_state(w, receipt)
    review = _load_review(w, review_ref)
    if review["schema"] == HISTORICAL_SCHEMA and not reconcile:
        raise TypedNodeError("Select explicit reconciliation for a historical Resource review")
    _, _, content, left, right, _, _ = _review_inputs(w, receipt, review, pending=False)
    if (left, right) != ((None, content) if reconcile else (content, None)):
        raise TypedNodeError("Resource move precondition differs; select explicit move or reconciliation")
    marker = {"schema": PENDING, "review": asdict(review_ref),
              "mode": "reconcile" if reconcile else "move"}
    raw = _canonical(marker)
    _write(w.control / RESOURCE_PENDING, None, raw)
    return _finish(w, receipt, marker, raw, cancel=cancel)


def apply_move(w, review_ref, *, reconcile=False, write_through=False):
    """Apply exact reviewed move or explicitly reconcile a prior external rename."""
    operation = "resource-reconcile" if reconcile else "resource-move"
    with w._locked(write_through=write_through, transition=(operation, review_ref)):
        return _start_locked(w, review_ref, reconcile=reconcile)


def recover_move(w, *, cancel=False):
    with w._locked():
        return _recover_locked(w, cancel=cancel)


def _recover_locked(w, *, cancel=False):
    receipt = w._receipt()
    raw = _read(w.control / RESOURCE_PENDING)
    if raw is None:
        raise TypedNodeError("No pending Resource move")
    marker = _decode(raw, ("review", "mode"), PENDING)
    if marker["mode"] not in ("move", "reconcile"):
        raise TypedNodeError("Invalid pending Resource move mode")
    return _finish(w, receipt, marker, raw, cancel=cancel)
