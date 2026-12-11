"""Explicit project-owned write-through, layered over existing domain operations.

One originating external runtime, one checkout-local checkpoint writer. A
pending marker is not a second authority; it blocks consumption until the
operator recovers the exact retained runtime. No Git mutation or private
scratch discovery. Cooperative local filesystem, not a hostile-process lock.
"""
from contextlib import contextmanager
from dataclasses import asdict
from uuid import uuid4

from . import durable_workspace as durable
from .snapshot_engine import ObjectRef
from .typed_nodes import TypedNodeError
from .typed_workspace import _canonical, _read, _remove, _write


def _state(w):
    observed = durable._observe_locked(w)
    controls = durable._controls(w)
    return observed, controls


def _marker(base, transition=None):
    value = {"schema": "contextcanon/durable-write/v1",
             "transaction": uuid4().hex, "base": asdict(base)}
    if transition is not None:
        operation, review = transition
        if operation not in ("acceptance", "resource-move", "resource-reconcile") or not isinstance(review, ObjectRef):
            raise TypedNodeError("Invalid reviewed durable transition")
        value["transition"] = {"operation": operation, "review": asdict(review)}
    return _canonical(value)


def _clear(root, w, marker):
    # The new index is already durable (or the mutation was refused). Keep
    # the local recovery proof until project-marker removal succeeds.
    _remove(root / durable.PENDING, marker)
    _remove(w.control / durable.LOCAL_PENDING, marker)


def _reconcile_before(w, ref, expected):
    """The only stale-check exception: reconstruct the exact pre-rename view."""
    from . import typed_resources as resources
    receipt = w._receipt()
    review = resources._load_review(w, ref)
    old, new, content, left, right, _, _ = resources._review_inputs(
        w, receipt, review, pending=False)
    if (left, right) != (None, content):
        raise TypedNodeError("External reconciliation requires the exact already-moved Resource")
    observed = durable._observe_locked(w, file_overrides={old: content, new: None})
    if observed != expected or review["observed"] != expected:
        raise TypedNodeError("External rename reviewed before-view differs from durable base")
    return observed, durable._controls(w)


def _reconcile_recovery(w, ref, value, base_controls, *, cancel):
    """Validate the exact journaled rename, including cancellation residue."""
    from . import typed_resources as resources
    from .typed_workspace import RESOURCE_PENDING
    receipt = w._receipt()
    review = resources._load_review(w, ref)
    if review["observed"] != value["observed"]:
        raise TypedNodeError("External rename review differs from durable base")
    old, new, content, left, right, staged, _ = resources._review_inputs(
        w, receipt, review, pending=True)
    controls = durable._controls(w, allow_resource_pending=True)
    allowed = dict(base_controls)
    records = {}
    for status in ("moved", "cancelled"):
        raw = resources._outcome_bytes(ref, "reconcile", status)
        name = "resource-move-" + ObjectRef.of(raw).sha256 + ".json"
        records[status] = name
        allowed[name] = raw
    if (any(controls.get(k) != v for k, v in base_controls.items())
            or any(allowed.get(k) != v for k, v in controls.items())):
        raise TypedNodeError("External rename recovery has unrelated control changes")
    marker = _read(w.control / RESOURCE_PENDING)
    outcome = None
    if marker is not None:
        if marker != _canonical({"schema": resources.PENDING, "review": asdict(ref),
                                 "mode": "reconcile"}):
            raise TypedNodeError("Pending external rename differs from durable transition")
        outcome = resources._recover_locked(w, cancel=cancel)
    elif all(current == before for _, current, before, _ in staged):
        if (left, right) == (content, None):
            # The original locator has been restored by the operator. No
            # filesystem action here; publish any exact cancellation record.
            if records["moved"] in controls and records["moved"] not in base_controls:
                raise TypedNodeError("Completed external rename cannot be cancelled")
            return None, review["observed"], False
        if (left, right) != (None, content):
            raise TypedNodeError("External rename recovery has unknown physical state")
        if records["cancelled"] in controls and cancel:
            return None, None, True
        outcome = resources._start_locked(w, ref, reconcile=True, cancel=cancel)
    elif (left, right) == (None, content) and all(current == after for _, current, _, after in staged):
        if cancel or records["moved"] not in controls:
            raise TypedNodeError("No pending external rename to cancel or unrecorded postimage")
        return None, review["preview"], False
    else:
        raise TypedNodeError("External rename recovery has an unjournaled partial authority state")
    if outcome["status"] == "cancelled":
        # The rename was external to the transaction. Cancellation must not
        # move that file back. No valid live build exists until resolution.
        return outcome, None, True
    return outcome, review["preview"], False


@contextmanager
def durable_mutation(w, *, transition=None):
    """Caller holds the workspace lock; no return until checkpoint is durable."""
    w.last_local_invalidation = None
    with durable._project_lock(w.repo) as root:
        durable._pending_guard(w.repo, w.control)
        data, value, controls, _, _ = durable._load_checkpoint(w.repo)
        base = ObjectRef.of(data)
        reconcile = transition is not None and transition[0] == "resource-reconcile"
        before = (_reconcile_before(w, transition[1], value["observed"])
                  if reconcile else _state(w))
        if before[1] != controls:
            raise TypedNodeError("Runtime differs from current durable control records; restore or explicitly checkpoint first")
        if before[0] != value["observed"]:
            raise TypedNodeError("Checkout differs from durable authority or Resources; explicitly validate and checkpoint direct edits first")
        marker = _marker(base, transition)
        local = w.control / durable.LOCAL_PENDING
        _write(local, None, marker)
        try:
            _write(root / durable.PENDING, None, marker)
        except Exception:
            _remove(local, marker)
            raise
        try:
            yield
            if reconcile:
                from .typed_resources import _load_review
                durable._checkpoint_locked(w, root, expected=base,
                                           required_observed=_load_review(w, transition[1])["preview"])
            else:
                durable._checkpoint_locked(w, root, expected=base)
        except Exception as exc:
            # A validation rejection without any mutation need not strand the
            # transaction. If inspection itself fails, retain both markers.
            try:
                current = (_reconcile_before(w, transition[1], value["observed"])
                           if reconcile else _state(w))
                unchanged = current == before and _read(root / durable.INDEX) == data
                if unchanged:
                    durable._verify_native(root, durable._native_expected(value, controls))
            except Exception:
                unchanged = False
            if unchanged:
                _clear(root, w, marker)
                raise
            raise TypedNodeError("Project write interrupted; retain originating runtime and run durable recover-write") from exc
        _clear(root, w, marker)


def _recover_transition(w, transition, *, cancel):
    """Only an exact journal-authorized pending domain operation may resume."""
    from . import typed_acceptance as acceptance, typed_resources as resources
    from .typed_workspace import RESOURCE_PENDING
    _, state = acceptance._state(w)
    move = _read(w.control / RESOURCE_PENDING)
    if state["pending"] is not None:
        if move is not None or transition is None or transition["operation"] != "acceptance":
            raise TypedNodeError("Pending acceptance does not match durable transition")
        decision = acceptance._decision(w, durable._ref(state["pending"]))
        if decision["review"] != transition["review"]:
            raise TypedNodeError("Pending acceptance review differs from durable transition")
        return acceptance._recover_locked(w, cancel=cancel)
    if move is not None:
        if transition is None or transition["operation"] != "resource-move":
            raise TypedNodeError("Pending Resource move does not match durable transition")
        marker = acceptance._decode(move, ("review", "mode"), resources.PENDING)
        if marker["review"] != transition["review"] or marker["mode"] != "move":
            raise TypedNodeError("Pending Resource review differs from durable transition")
        return resources._recover_locked(w, cancel=cancel)
    if cancel:
        raise TypedNodeError("No pending domain transition to cancel; completed writes cannot be cancelled")
    return None


def recover_write(w, *, cancel=False):
    """Explicit operator recovery; only matching retained runtime can publish."""
    w.last_local_invalidation = None
    with w._locked(recovery=True), durable._project_lock(w.repo) as root:
        local = _read(w.control / durable.LOCAL_PENDING)
        pending = _read(root / durable.PENDING)
        if local is None or (pending is not None and pending != local):
            raise TypedNodeError("Recovery requires the exact originating runtime marker")
        marker = durable._json(local)
        if (not isinstance(marker, dict) or set(marker) not in ({"schema", "transaction", "base"}, {"schema", "transaction", "base", "transition"})
                or marker["schema"] != "contextcanon/durable-write/v1"
                or not isinstance(marker["transaction"], str)
                or len(marker["transaction"]) != 32):
            raise TypedNodeError("Invalid durable write marker")
        base = durable._ref(marker["base"])
        transition = marker.get("transition")
        if "transition" in marker:
            if (not isinstance(transition, dict) or set(transition) != {"operation", "review"}
                    or transition["operation"] not in ("acceptance", "resource-move", "resource-reconcile")):
                raise TypedNodeError("Invalid durable transition marker")
            durable._ref(transition["review"])
        data, value, base_controls, _, _ = durable._load_checkpoint(w.repo, verify_native=False)
        prior_native = durable._native_expected(value, base_controls)
        if pending is not None and ObjectRef.of(data) == base:
            staged_native = {}
            for name in durable.NATIVE:
                content = _read(w.control / name)
                if content is not None:
                    staged_native[name] = content
            durable._native_preflight(root, prior_native, durable._native_sources(staged_native))
        else:
            durable._verify_native(root, prior_native)
        outcome = None
        required_observed = None
        reconcile = transition is not None and transition["operation"] == "resource-reconcile"
        if pending is not None and ObjectRef.of(data) == base:
            if reconcile:
                outcome, required_observed, unresolved = _reconcile_recovery(
                    w, durable._ref(transition["review"]), value, base_controls, cancel=cancel)
                if unresolved:
                    return {"status": "cancelled-awaiting-resolution", "checkpoint_published": False,
                            "transition": outcome, "review": transition["review"],
                            "next": "Restore the original Resource locator and recover, or resume this exact review."}
            else:
                outcome = _recover_transition(w, transition, cancel=cancel)
        elif cancel:
            raise TypedNodeError("Cancellation requires exact pending project and base checkpoint")
        observed, invalidation = durable._observe_locked(w, include_invalidation=True)
        controls = durable._controls(w)
        if required_observed is not None and observed != required_observed:
            raise TypedNodeError("Recovered checkout differs from reviewed durable outcome")
        objects = durable._closure(controls, w.store.read)
        # A v1 already-published checkpoint may have a cleanup marker from
        # the old executable. Preserve exact recovery without implicit upgrade.
        legacy_cleanup = value["schema"] == durable.LEGACY_SCHEMA and (
            pending is None or ObjectRef.of(data) != base)
        desired = durable._payload(observed, controls, objects,
                                   schema=durable.LEGACY_SCHEMA if legacy_cleanup else durable.SCHEMA)
        if pending is None:
            # Only the post-publication cleanup residue may be removed. An
            # interruption before project marker creation never authorized a
            # domain write, and can likewise be cleared if state is exact.
            if data != desired:
                raise TypedNodeError("Local-only recovery marker differs from current checkpoint")
            _remove(w.control / durable.LOCAL_PENDING, local)
            w.last_local_invalidation = invalidation
            return {"status": "recovered", "revision": asdict(ObjectRef.of(data)),
                    "local_invalidation": invalidation}
        if data == desired:
            durable._verify_native(root, durable._native_expected(durable._json(desired), controls))
            result = {"status": "recovered", "revision": asdict(ObjectRef.of(data)),
                      "local_invalidation": invalidation}
        elif ObjectRef.of(data) == base:
            if required_observed is None:
                result = durable._checkpoint_locked(w, root, expected=base)
            else:
                result = durable._checkpoint_locked(w, root, expected=base,
                                                     required_observed=required_observed)
            result["status"] = "recovered"
        else:
            raise TypedNodeError("Project checkpoint changed since pending write; inspect explicitly")
        _clear(root, w, local)
        w.last_local_invalidation = result["local_invalidation"]
        if outcome is not None:
            result["transition"] = outcome
        return result
