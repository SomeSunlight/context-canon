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
from .package import artifact_files, compiled_package, PACKAGE_MANIFEST_PATH
from .typed_candidates import (candidate_policy, read_external_candidate, validate_provenance,
                               discover_external_candidate)
from .snapshot_engine import ObjectRef
from .snapshot_packages import PackageBinding, seal_package, resolve_package, seal_presentation
from .typed_nodes import NODE_FILE, NodeAuthority, TypedNodeError
from .typed_workspace import PackageReceipt, RESOURCE_PENDING, _binding, _bindings, _canonical, _read, _write
from .versioning import minimum_patch_bump

STATE = "acceptance-state.json"
REVIEW = "contextcanon/acceptance-review/v1"
GROUP_REVIEW = "contextcanon/acceptance-review/v2"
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
    if _read(w.control / RESOURCE_PENDING) is not None:
        raise TypedNodeError("Resource move pending; explicit recovery or cancellation required")
    _, state = _state(w)
    if state["head"] is not None or state["pending"] is not None:
        raise TypedNodeError("Reviewed acceptance history exists; explicit decision recovery required before migration rollback")


def _review(w, ref):
    content = w.store.read(ref)
    try:
        raw = json.loads(content)
        schema = raw["schema"]
    except (TypeError, ValueError, KeyError) as exc:
        raise TypedNodeError("Invalid acceptance review") from exc
    common = ("conversion", "prior", "consumer", "before", "after", "observed", "preview", "diff")
    if schema == GROUP_REVIEW:
        value = _decode(content, (*common, "candidates"), GROUP_REVIEW)
        _items(value)
        return value
    return _decode(content, (*common, "provider", "binding", "snapshot", "presentation"), REVIEW)


def _items(review):
    """v1 singleton and v2 coordinated vectors share one acceptance path."""
    if review["schema"] == REVIEW:
        return ({k: review[k] for k in ("provider", "binding", "snapshot", "presentation")},)
    items = review["candidates"]
    if (not isinstance(items, list) or len(items) < 2
            or any(not isinstance(item, dict) or set(item) !=
                   {"provider", "binding", "snapshot", "presentation"} for item in items)):
        raise TypedNodeError("Invalid coordinated candidate vector")
    try:
        identities = [PackageBinding(**item["binding"]).node_id for item in items]
    except (TypeError, ValueError) as exc:
        raise TypedNodeError("Invalid coordinated binding") from exc
    if identities != sorted(set(identities)):
        raise TypedNodeError("Coordinated bindings must have unique sorted provider identities")
    return tuple(items)


def _decision(w, ref):
    return _decode(w.store.read(ref), ("conversion", "prior", "review", "actor", "rationale"), DECISION)


def _registration(review, item=None):
    item = item if item is not None else review
    try:
        return PackageReceipt(review["consumer"], PackageBinding(**item["binding"]),
                              _ref(item["snapshot"]), _ref(item["presentation"]))
    except (TypeError, ValueError) as exc:
        raise TypedNodeError("Invalid accepted registration") from exc


def _imports(node):
    return node.sources, node.parents, node.accepted_local


def _change_binding(node, package, *, consumer_version, provenance=None):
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
        if node.discovery is not None and provenance is not None:
            commit = validate_provenance(node, package, provenance)
            route = provenance["policy"]
            if route["kind"] == "git":
                pins.update(locator=route["location"], transport="git", node_path=route["node_path"],
                            transport_ref=commit)
            elif route["kind"] == "local":
                pins.update(locator=NODE_FILE, transport=None, node_path=None, transport_ref=None)
        elif ref.has_transport:
            if provenance is None:
                raise TypedNodeError("Git transport acceptance requires verified transport provenance; local review is insufficient")
            commit = validate_provenance(node, package, provenance)
            # Preserve legacy branch/tag discovery semantics. Update an exact
            # accepted commit pin only when the original ref is an exact SHA.
            if (len(ref.transport_ref or "") == 40
                    and all(c in "0123456789abcdef" for c in ref.transport_ref)):
                pins["transport_ref"] = commit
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
    if rel not in approved:
        raise TypedNodeError("Review outside exact authorized Node scope")
    before = NodeAuthority.decode(w.store.read(_ref(review["before"])))
    after = NodeAuthority.decode(w.store.read(_ref(review["after"])))
    w._check_edit(approved[rel], before)
    if before.metadata.version == after.metadata.version:
        raise TypedNodeError("Reviewed package change requires distinct consumer version")
    expected = before
    updated = dict(registrations)
    for item in _items(review):
        provider = item["provider"]
        if isinstance(provider, str) and (provider not in approved or rel == provider):
            raise TypedNodeError("Review outside exact authorized Node scope")
        reg = _registration(review, item)
        package, files = resolve_package(w.store, reg.revision, reg.binding)
        from .snapshot_packages import resolve_presentation
        resolve_presentation(w.store, reg.presentation, package)
        provenance = None
        if isinstance(provider, str):
            if approved[provider].metadata.id != reg.binding.node_id:
                raise TypedNodeError("Review provider identity mismatch")
        else:
            validate_provenance(before, package, provider)
            if provider["manifest"] != asdict(ObjectRef.of(files[PACKAGE_MANIFEST_PATH])):
                raise TypedNodeError("External candidate manifest evidence mismatch")
            provenance = provider
        expected = _change_binding(expected, package, consumer_version=after.metadata.version,
                                   provenance=provenance)
        old = [d for d in _bindings(before) if d.id == reg.binding.node_id]
        if len(old) != 1 or (rel, _binding(old[0])) not in updated:
            raise TypedNodeError("Reviewed prior exact binding is missing")
        previous = _binding(old[0])
        if previous == reg.binding or previous.version == reg.binding.version:
            raise TypedNodeError("Reviewed package change requires distinct provider version")
        del updated[rel, previous]
        updated[rel, reg.binding] = reg
    if expected != after:
        raise TypedNodeError("Decision would change more than the reviewed imports and consumer version")
    baseline = dict(approved)
    baseline[rel] = after
    return baseline, updated


def accepted_state(w, receipt, *, allow_pending=False, head_override=None, allow_resource_pending=False):
    """Replay immutable evidence; never infer approval from edited YAML."""
    if not allow_resource_pending and _read(w.control / RESOURCE_PENDING) is not None:
        raise TypedNodeError("Resource move pending; explicit recovery or cancellation required")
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


def _check_version_history(w, receipt, head, candidate):
    """Do not reuse a known provider version with different exact content.

    Initial registrations and committed acceptance decisions are retained.
    Unknown external versions are not claimed to be globally unique.
    """
    known = [p.binding for p in receipt.packages]
    seen = set()
    while head is not None:
        ref = _ref(head)
        if ref in seen or len(seen) >= 10000:
            raise TypedNodeError("Invalid acceptance history")
        seen.add(ref)
        decision = _decision(w, ref)
        review = _review(w, _ref(decision["review"]))
        known.extend(_registration(review, item).binding for item in _items(review))
        head = decision["prior"]
    for old in known:
        if (old.node_id, old.version) == (candidate.node_id, candidate.version) and old != candidate:
            raise TypedNodeError("Candidate reuses a historically known provider version with different content")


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
    for item in _items(review):
        _check_version_history(w, receipt, review["prior"], _registration(review, item).binding)
        if isinstance(item["provider"], dict):
            policy = candidate_policy(w.repo, authorities[root], item["binding"]["node_id"])
            if policy != item["provider"]["policy"]:
                raise TypedNodeError("Stale review: source transport policy changed; review again")
    _, registrations = _apply(w, receipt, approved,
                              {(p.consumer, p.binding): p for p in registry.packages}, review)
    replacement = NodeAuthority.decode(w.store.read(_ref(review["after"])))
    changed = dict(authorities)
    changed[root] = replacement
    revised = dict(revisions)
    revised[root] = _ref(review["after"])
    after = w._compile(changed, replace(receipt, packages=tuple(registrations.values())))
    return (_fingerprint(w, after, revised), diff_compiled(before[root], after[root]).to_dict())


def review_local(w, consumer, provider, *, expected, consumer_version=None, write_through=False):
    """Seal a candidate and review exact effect; change no authored Node/pin."""
    return _review_candidate(w, consumer, provider, expected=expected, consumer_version=consumer_version, write_through=write_through)


def review_external(w, consumer, source_id, candidate, *, expected, consumer_version=None, write_through=False):
    """Read an explicitly supplied external package/clean Git checkout only."""
    return _review_candidate(w, consumer, None, expected=expected, consumer_version=consumer_version,
                             external=(source_id, candidate), write_through=write_through)


def review_discovered(w, consumer, source_id, *, expected, discovery_ref=None, consumer_version=None, write_through=False):
    """Explicitly discover and review through the configured repository."""
    return _review_candidates(w, consumer, [(None, (source_id, None, discovery_ref))],
                              expected=expected, consumer_version=consumer_version, group=False, write_through=write_through)


def review_group(w, consumer, providers, *, expected, consumer_version=None, external=(), write_through=False):
    """Review a vector of direct candidates together for exactly one consumer.

    A local provider is an authorized Node path; an external entry is
    (source_id, explicit candidate directory). All packages are sealed from
    one observation. No intermediate pin vector is compiled or written.
    """
    specs = [(p, None) for p in providers] + [(None, e) for e in external]
    if len(specs) < 2:
        raise TypedNodeError("Coordinated review requires at least two distinct providers")
    return _review_candidates(w, consumer, specs, expected=expected,
                              consumer_version=consumer_version, group=True, write_through=write_through)


def _review_candidate(w, consumer, provider, *, expected, consumer_version=None, external=None, write_through=False):
    return _review_candidates(w, consumer, [(provider, external)], expected=expected,
                              consumer_version=consumer_version, group=False, write_through=write_through)


def _review_candidates(w, consumer, specs, *, expected, consumer_version, group, write_through=False):
    with w._locked(write_through=write_through):
        receipt = w._receipt()
        approved, registry = accepted_state(w, receipt)
        authorities, revisions = w._load(receipt, approved)
        root = w._node(consumer)
        if revisions[root] != expected:
            raise TypedNodeError("Stale consumer revision")
        before = w._compile(authorities, registry)
        node = authorities[root]
        raw = _read(root / NODE_FILE)
        if raw is None or ObjectRef.of(raw) != expected:
            raise TypedNodeError("Stale consumer revision")
        new_version = consumer_version or minimum_patch_bump(node.metadata.version)
        if not new_version or new_version == node.metadata.version:
            raise TypedNodeError("Specify a distinct consumer version for this acceptance")
        _, state = _state(w)
        selected = {}
        for provider, external in specs:
            provenance = None
            if external is None:
                upstream = w._node(provider)
                if root == upstream:
                    raise TypedNodeError("Self import")
                observed = compiled_package(before[upstream])
                files = artifact_files(before[upstream])
            else:
                if len(external) == 3 and external[1] is None:
                    observed, files, provenance = discover_external_candidate(w.repo, node, external[0], external[2])
                else:
                    observed, files, provenance = read_external_candidate(w.repo, node, *external)
                provider = provenance
            binding = PackageBinding.of(observed)
            if binding.node_id in selected:
                raise TypedNodeError("Duplicate coordinated provider identity")
            deps = [d for d in _bindings(node) if d.id == binding.node_id]
            if len(deps) != 1:
                raise TypedNodeError("Provider is not an existing direct import")
            if _binding(deps[0]) == binding:
                raise TypedNodeError("Exact package already accepted")
            if deps[0].version == binding.version:
                raise TypedNodeError("Provider package changed but reused its version; advance provider version")
            _check_version_history(w, receipt, state["head"], binding)
            snapshot = seal_package(w.store, files, binding)
            canonical, _ = resolve_package(w.store, snapshot, binding)
            presentation = seal_presentation(w.store, canonical, observed, consumer=root)
            item = {"provider": provider, "binding": asdict(binding),
                    "snapshot": asdict(snapshot), "presentation": asdict(presentation)}
            selected[binding.node_id] = (item, observed, provenance)

        replacement = node
        items = []
        for identity in sorted(selected):
            item, observed, provenance = selected[identity]
            replacement = _change_binding(replacement, observed, consumer_version=new_version,
                                          provenance=provenance)
            items.append(item)
        review = {"schema": GROUP_REVIEW if group else REVIEW,
                  "conversion": asdict(ObjectRef.of(receipt.encode())),
                  "prior": state["head"], "consumer": consumer,
                  "before": asdict(w.store.put(raw)), "after": asdict(w.store.put(replacement.encode())),
                  "observed": _fingerprint(w, before, revisions), "preview": None, "diff": None}
        review.update({"candidates": items} if group else items[0])
        review["preview"], review["diff"] = _preview(w, receipt, approved, registry,
                                                     authorities, revisions, review)
        if w._load(receipt, approved)[1] != revisions:
            raise TypedNodeError("Authority changed during review")
        ref = w.store.put(_canonical(review))
        if write_through:
            from .durable_workspace import retain_review
            retain_review(w, "review", ref)
        result = {"review": asdict(ref), "consumer": consumer, "effect": review["diff"],
                  "status": "reviewed-not-accepted"}
        if group:
            result["candidates"] = [{"provider": item["provider"], "binding": item["binding"]}
                                    for item in items]
        else:
            result.update(provider=items[0]["provider"], candidate=items[0]["binding"])
        return result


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
    result = {"status": "accepted", "decision": asdict(ref), "review": decision["review"],
              "consumer": review["consumer"]}
    if review["schema"] == GROUP_REVIEW:
        result["bindings"] = [item["binding"] for item in _items(review)]
    else:
        result["binding"] = review["binding"]
    return result


def accept_review(w, review_ref, *, actor, rationale, write_through=False):
    """Explicitly accept only the reviewed candidate, with stale checks."""
    if not isinstance(actor, str) or not actor.strip() or not isinstance(rationale, str) or not rationale.strip():
        raise TypedNodeError("Acceptance requires explicit actor and rationale")
    with w._locked(write_through=write_through, transition=('acceptance', review_ref)):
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
        return _recover_locked(w)


def cancel_pending_acceptance(w):
    """Explicit abort before final commit; retain sealed abort evidence."""
    with w._locked():
        return _recover_locked(w, cancel=True)


def _recover_locked(w, *, cancel=False):
    """Domain recovery under caller's lock, including durable recovery."""
    if not cancel:
        receipt = w._receipt()
        raw, state = _state(w)
        if state["pending"] is None:
            raise TypedNodeError("No pending acceptance to recover")
        return _resume(w, receipt, raw, state)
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
