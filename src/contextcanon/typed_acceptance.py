"""Review and accept an exact locally observed Context package, without publication.

YAML remains the sole authored dependency authority. The immutable decision
chain is authorization/recovery evidence, not a second editable source. A
single pending marker gates ordinary reads/writes during a multi-file
transition. Cooperating operations share the workspace lock.
"""
from __future__ import annotations

from dataclasses import asdict, replace
import json

from .diff import diff_compiled
from .package import artifact_files, compiled_package
from .snapshot_engine import ObjectRef
from .snapshot_packages import PackageBinding, seal_package, resolve_package, seal_presentation
from .typed_nodes import NODE_FILE, NodeAuthority, TypedNodeError
from .typed_workspace import PackageReceipt, _binding, _bindings, _canonical, _read, _write
from .versioning import minimum_patch_bump

STATE = "acceptance-state.json"
REVIEW = "contextcanon/acceptance-review/v1"
DECISION = "contextcanon/acceptance-decision/v1"


def _ref(value):
    try:
        return ObjectRef(**value)
    except (TypeError, ValueError) as exc:
        raise TypedNodeError("Invalid acceptance evidence reference") from exc


def _decode(content, keys, schema):
    try:
        value = json.loads(content)
        if (not isinstance(value, dict) or set(value) != set(keys) | {"schema"}
                or value["schema"] != schema or _canonical(value) != content):
            raise ValueError("unexpected schema or encoding")
        return value
    except (ValueError, TypeError, UnicodeError) as exc:
        raise TypedNodeError(f"Invalid acceptance evidence: {exc}") from exc


def _state(w):
    raw = _read(w.control / STATE)
    if raw is None:
        return None, {"schema": "contextcanon/acceptance-state/v1", "head": None, "pending": None}
    value = _decode(raw, ("head", "pending"), "contextcanon/acceptance-state/v1")
    for key in ("head", "pending"):
        if value[key] is not None:
            _ref(value[key])
    return raw, value


def require_pristine_activation(w):
    _, state = _state(w)
    if state["head"] is not None or state["pending"] is not None:
        raise TypedNodeError("Reviewed acceptance history exists; explicit decision recovery required before migration rollback")


def _review(w, ref):
    return _decode(w.store.read(ref),
                   ("conversion", "prior", "consumer", "provider", "before", "after",
                    "binding", "snapshot", "presentation", "observed", "preview", "diff"),
                   REVIEW)


def _decision(w, ref):
    return _decode(w.store.read(ref), ("conversion", "prior", "review", "actor", "rationale"), DECISION)


def _registration(review):
    try:
        return PackageReceipt(review["consumer"], PackageBinding(**review["binding"]),
                              _ref(review["snapshot"]), _ref(review["presentation"]))
    except (TypeError, ValueError) as exc:
        raise TypedNodeError("Invalid accepted registration") from exc


def _imports(node):
    return node.sources, node.parents, node.accepted_local


def _change_binding(node, package, *, consumer_version):
    """Replace exactly one existing relationship's pin; preserve its meaning.

    External Git transport provenance is deliberately not fabricated by this
    local-provider operation.
    """
    m = package.metadata
    parents, sources, local = list(node.parents), list(node.sources), list(node.accepted_local)
    matches = [("parent", i, p) for i, p in enumerate(parents) if p.id == m.id]
    matches += [("source", i, s) for i, s in enumerate(sources) if s.id == m.id]
    if len(matches) != 1:
        raise TypedNodeError("Candidate must match exactly one existing direct import")
    kind, i, ref = matches[0]
    fields = dict(name=m.name, version=m.version)
    pins = dict(normalized_digest=package.normalized_digest, package_digest=package.package_digest)
    if kind == "parent":
        parents[i] = replace(ref, **fields, **pins)
    else:
        if ref.has_transport:
            raise TypedNodeError("Git transport acceptance requires verified transport provenance; local review is insufficient")
        if ref.is_pinned:
            sources[i] = replace(ref, **fields, **pins)
        else:
            sources[i] = replace(ref, **fields)
            local = [replace(d, **fields, **pins) if d.id == m.id else d for d in local]
    result = replace(node, metadata=replace(node.metadata, version=consumer_version),
                     parents=tuple(parents), sources=tuple(sources), accepted_local=tuple(local))
    result.validate()
    return result


def _apply(w, receipt, approved, registrations, review):
    rel = review["consumer"]
    if rel not in approved or review["provider"] not in approved or rel == review["provider"]:
        raise TypedNodeError("Review outside exact authorized Node scope")
    before = NodeAuthority.decode(w.store.read(_ref(review["before"])))
    after = NodeAuthority.decode(w.store.read(_ref(review["after"])))
    w._check_edit(approved[rel], before)
    reg = _registration(review)
    package, _ = resolve_package(w.store, reg.revision, reg.binding)
    from .snapshot_packages import resolve_presentation
    resolve_presentation(w.store, reg.presentation, package)
    if approved[review["provider"]].metadata.id != reg.binding.node_id:
        raise TypedNodeError("Review provider identity mismatch")
    expected = _change_binding(before, package, consumer_version=after.metadata.version)
    if expected != after:
        raise TypedNodeError("Decision would change more than the reviewed import and consumer version")
    old = [d for d in _bindings(before) if d.id == reg.binding.node_id]
    if len(old) != 1 or (rel, _binding(old[0])) not in registrations:
        raise TypedNodeError("Reviewed prior exact binding is missing")
    previous = _binding(old[0])
    if (previous == reg.binding or previous.version == reg.binding.version
            or before.metadata.version == after.metadata.version):
        raise TypedNodeError("Reviewed package change requires distinct provider and consumer versions")
    updated = dict(registrations)
    del updated[rel, previous]
    updated[rel, reg.binding] = reg
    baseline = dict(approved)
    baseline[rel] = after
    return baseline, updated


def accepted_state(w, receipt, *, allow_pending=False, head_override=None):
    """Replay immutable evidence; never infer approval from edited YAML."""
    _, state = _state(w)
    if state["pending"] is not None and not allow_pending:
        raise TypedNodeError("Acceptance interrupted or pending; run explicit acceptance recovery")
    head = state["head"] if head_override is None else head_override
    conversion = asdict(ObjectRef.of(receipt.encode()))
    chain, seen = [], set()
    while head is not None:
        ref = _ref(head)
        if ref in seen or len(chain) >= 10000:
            raise TypedNodeError("Invalid or excessive acceptance decision chain")
        seen.add(ref)
        decision = _decision(w, ref)
        if (decision["conversion"] != conversion or not isinstance(decision["actor"], str)
                or not decision["actor"].strip() or not isinstance(decision["rationale"], str)
                or not decision["rationale"].strip()):
            raise TypedNodeError("Acceptance decision authority or conversion mismatch")
        review = _review(w, _ref(decision["review"]))
        if review["conversion"] != conversion or review["prior"] != decision["prior"]:
            raise TypedNodeError("Review does not match decision predecessor")
        chain.append(review)
        head = decision["prior"]
    approved = {entry.path: w._initial(entry) for entry in receipt.nodes}
    registrations = {(p.consumer, p.binding): p for p in receipt.packages}
    for review in reversed(chain):
        approved, registrations = _apply(w, receipt, approved, registrations, review)
    return approved, replace(receipt, packages=tuple(sorted(
        registrations.values(), key=lambda p: (p.consumer, p.binding.node_id))))


def _fingerprint(w, compiled, revisions):
    return {p.relative_to(w.repo).as_posix():
            {"authority": asdict(revisions[p]), "binding": asdict(PackageBinding.of(compiled_package(c)))}
            for p, c in sorted(compiled.items())}


def _preview(w, receipt, approved, registry, authorities, revisions, review):
    """Recompute the whole reviewed scope with exact candidate bytes."""
    before = w._compile(authorities, registry)
    if _fingerprint(w, before, revisions) != review["observed"]:
        raise TypedNodeError("Stale review: observed authority or package changed; review again")
    rel = review["consumer"]
    root = w._node(rel)
    if asdict(revisions[root]) != review["before"]:
        raise TypedNodeError("Stale consumer revision")
    _, registrations = _apply(w, receipt, approved,
                              {(p.consumer, p.binding): p for p in registry.packages}, review)
    replacement = NodeAuthority.decode(w.store.read(_ref(review["after"])))
    changed = dict(authorities)
    changed[root] = replacement
    revised = dict(revisions)
    revised[root] = _ref(review["after"])
    after = w._compile(changed, replace(receipt, packages=tuple(registrations.values())))
    return (_fingerprint(w, after, revised), diff_compiled(before[root], after[root]).to_dict())


def review_local(w, consumer, provider, *, expected, consumer_version=None):
    """Seal a candidate and review exact effect; change no authored Node/pin."""
    with w._locked():
        receipt = w._receipt()
        approved, registry = accepted_state(w, receipt)
        authorities, revisions = w._load(receipt, approved)
        root, upstream = w._node(consumer), w._node(provider)
        if root == upstream or revisions[root] != expected:
            raise TypedNodeError("Stale consumer revision or self import")
        before = w._compile(authorities, registry)
        observed = compiled_package(before[upstream])
        binding = PackageBinding.of(observed)
        node = authorities[root]
        deps = [d for d in _bindings(node) if d.id == binding.node_id]
        if len(deps) != 1:
            raise TypedNodeError("Provider is not an existing direct import")
        if _binding(deps[0]) == binding:
            raise TypedNodeError("Exact package already accepted")
        if deps[0].version == binding.version:
            raise TypedNodeError("Provider package changed but reused its version; advance provider version")
        new_version = consumer_version or minimum_patch_bump(node.metadata.version)
        if not new_version or new_version == node.metadata.version:
            raise TypedNodeError("Specify a distinct consumer version for this acceptance")
        replacement = _change_binding(node, observed, consumer_version=new_version)
        raw = _read(root / NODE_FILE)
        if raw is None or ObjectRef.of(raw) != expected:
            raise TypedNodeError("Stale consumer revision")
        snapshot = seal_package(w.store, artifact_files(before[upstream]), binding)
        canonical, _ = resolve_package(w.store, snapshot, binding)
        presentation = seal_presentation(w.store, canonical, observed)
        _, state = _state(w)
        review = {"schema": REVIEW, "conversion": asdict(ObjectRef.of(receipt.encode())),
                  "prior": state["head"], "consumer": consumer, "provider": provider,
                  "before": asdict(w.store.put(raw)), "after": asdict(w.store.put(replacement.encode())),
                  "binding": asdict(binding), "snapshot": asdict(snapshot),
                  "presentation": asdict(presentation),
                  "observed": _fingerprint(w, before, revisions), "preview": None, "diff": None}
        review["preview"], review["diff"] = _preview(w, receipt, approved, registry,
                                                     authorities, revisions, review)
        if w._load(receipt, approved)[1] != revisions:
            raise TypedNodeError("Authority changed during review")
        ref = w.store.put(_canonical(review))
        return {"review": asdict(ref), "consumer": consumer, "provider": provider,
                "candidate": asdict(binding), "effect": review["diff"],
                "status": "reviewed-not-accepted"}


def _resume(w, receipt, raw_state, state):
    ref = _ref(state["pending"])
    decision = _decision(w, ref)
    review = _review(w, _ref(decision["review"]))
    conversion = asdict(ObjectRef.of(receipt.encode()))
    if (decision["conversion"] != conversion or review["conversion"] != conversion
            or decision["prior"] != state["head"] or review["prior"] != state["head"]
            or not isinstance(decision["actor"], str) or not decision["actor"].strip()
            or not isinstance(decision["rationale"], str) or not decision["rationale"].strip()):
        raise TypedNodeError("Pending decision does not match active authorization")
    approved, registry = accepted_state(w, receipt, allow_pending=True)
    root = w._node(review["consumer"])
    before = w.store.read(_ref(review["before"]))
    after = w.store.read(_ref(review["after"]))
    current = _read(root / NODE_FILE)
    if current not in (before, after):
        raise TypedNodeError("Pending acceptance has unknown consumer bytes; preserve evidence and inspect explicitly")
    # Reconstruct the pre-transition observation without mutating the checkout.
    authorities, revisions = {}, {}
    w._active(receipt)
    for entry in receipt.nodes:
        p = w._node(entry.path)
        content = before if p == root else _read(p / NODE_FILE)
        if content is None:
            raise TypedNodeError("Missing authority during acceptance recovery")
        node = NodeAuthority.decode(content)
        w._check_edit(approved[entry.path], node)
        authorities[p], revisions[p] = node, ObjectRef.of(content)
    preview, diff = _preview(w, receipt, approved, registry, authorities, revisions, review)
    if _canonical(preview) != _canonical(review["preview"]) or _canonical(diff) != _canonical(review["diff"]):
        raise TypedNodeError("Reviewed effect differs; acceptance remains pending")
    _write(root / NODE_FILE, current, after)
    committed = {"schema": state["schema"], "head": state["pending"], "pending": None}
    _write(w.control / STATE, raw_state, _canonical(committed))
    return {"status": "accepted", "decision": asdict(ref), "review": decision["review"],
            "consumer": review["consumer"], "binding": review["binding"]}


def accept_review(w, review_ref, *, actor, rationale):
    """Explicitly accept only the reviewed candidate, with stale checks."""
    if not isinstance(actor, str) or not actor.strip() or not isinstance(rationale, str) or not rationale.strip():
        raise TypedNodeError("Acceptance requires explicit actor and rationale")
    with w._locked():
        receipt = w._receipt()
        raw, state = _state(w)
        approved, registry = accepted_state(w, receipt)
        review = _review(w, review_ref)
        if (review["conversion"] != asdict(ObjectRef.of(receipt.encode()))
                or review["prior"] != state["head"]):
            raise TypedNodeError("Stale or foreign review; review again")
        authorities, revisions = w._load(receipt, approved)
        preview, diff = _preview(w, receipt, approved, registry, authorities, revisions, review)
        if _canonical(preview) != _canonical(review["preview"]) or _canonical(diff) != _canonical(review["diff"]):
            raise TypedNodeError("Reviewed effect differs; review again")
        if w._load(receipt, approved)[1] != revisions:
            raise TypedNodeError("Authority changed during acceptance")
        decision = {"schema": DECISION, "conversion": review["conversion"], "prior": state["head"],
                    "review": asdict(review_ref), "actor": actor, "rationale": rationale}
        ref = w.store.put(_canonical(decision))
        pending = {**state, "pending": asdict(ref)}
        encoded = _canonical(pending)
        _write(w.control / STATE, raw, encoded)
        return _resume(w, receipt, encoded, pending)


def recover_acceptance(w):
    """Explicit resume only; unknown/mismatched bytes never overwritten."""
    with w._locked():
        receipt = w._receipt()
        raw, state = _state(w)
        if state["pending"] is None:
            raise TypedNodeError("No pending acceptance to recover")
        return _resume(w, receipt, raw, state)



def cancel_pending_acceptance(w):
    """Explicit abort before final commit; restore exact known prior bytes.

    The decision attempt remains sealed, and an abort receipt is persisted.
    This does not reverse an already committed acceptance.
    """
    with w._locked():
        receipt = w._receipt()
        w._active(receipt)
        raw, state = _state(w)
        if state["pending"] is None:
            raise TypedNodeError("No pending acceptance to cancel")
        ref = _ref(state["pending"])
        decision = _decision(w, ref)
        review = _review(w, _ref(decision["review"]))
        conversion = asdict(ObjectRef.of(receipt.encode()))
        if (decision["conversion"] != conversion or review["conversion"] != conversion
                or decision["prior"] != state["head"] or review["prior"] != state["head"]):
            raise TypedNodeError("Pending acceptance does not match active authorization")
        approved, registry = accepted_state(w, receipt, allow_pending=True)
        _apply(w, receipt, approved, {(p.consumer, p.binding): p for p in registry.packages}, review)
        root = w._node(review["consumer"])
        before, after = w.store.read(_ref(review["before"])), w.store.read(_ref(review["after"]))
        current = _read(root / NODE_FILE)
        if current not in (before, after):
            raise TypedNodeError("Pending acceptance has unknown consumer bytes; preserve evidence")
        abort = _canonical({"schema": "contextcanon/acceptance-abort/v1",
                            "decision": asdict(ref), "restored": review["before"]})
        evidence = w.store.put(abort)
        record = w.control / ("acceptance-abort-" + evidence.sha256 + ".json")
        old = _read(record)
        if old not in (None, abort):
            raise TypedNodeError("Abort evidence collision")
        _write(record, old, abort)
        _write(root / NODE_FILE, current, before)
        _write(w.control / STATE, raw, _canonical({**state, "pending": None}))
        return {"status": "cancelled", "decision": asdict(ref), "evidence": asdict(evidence)}
