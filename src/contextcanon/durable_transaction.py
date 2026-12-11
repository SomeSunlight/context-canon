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
        if operation not in ("acceptance", "resource-move") or not isinstance(review, ObjectRef):
            raise TypedNodeError("Invalid reviewed durable transition")
        value["transition"] = {"operation": operation, "review": asdict(review)}
    return _canonical(value)


def _clear(root, w, marker):
    # The new index is already durable (or the mutation was refused). Keep
    # the local recovery proof until project-marker removal succeeds.
    _remove(root / durable.PENDING, marker)
    _remove(w.control / durable.LOCAL_PENDING, marker)


@contextmanager
def durable_mutation(w, *, transition=None):
    """Caller holds the workspace lock; no return until checkpoint is durable."""
    with durable._project_lock(w.repo) as root:
        durable._pending_guard(w.repo, w.control)
        data, value, controls, _, _ = durable._load_checkpoint(w.repo)
        base = ObjectRef.of(data)
        before = _state(w)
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
            durable._checkpoint_locked(w, root, expected=base)
        except Exception as exc:
            # A validation rejection without any mutation need not strand the
            # transaction. If inspection itself fails, retain both markers.
            try:
                unchanged = _state(w) == before and _read(root / durable.INDEX) == data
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
                    or transition["operation"] not in ("acceptance", "resource-move")):
                raise TypedNodeError("Invalid durable transition marker")
            durable._ref(transition["review"])
        data, _, _, _, _ = durable._load_checkpoint(w.repo)
        outcome = None
        if pending is not None and ObjectRef.of(data) == base:
            outcome = _recover_transition(w, transition, cancel=cancel)
        elif cancel:
            raise TypedNodeError("Cancellation requires exact pending project and base checkpoint")
        observed, controls = _state(w)
        objects = durable._closure(controls, w.store.read)
        desired = durable._payload(observed, controls, objects)
        if pending is None:
            # Only the post-publication cleanup residue may be removed. An
            # interruption before project marker creation never authorized a
            # domain write, and can likewise be cleared if state is exact.
            if data != desired:
                raise TypedNodeError("Local-only recovery marker differs from current checkpoint")
            _remove(w.control / durable.LOCAL_PENDING, local)
            return {"status": "recovered", "revision": asdict(ObjectRef.of(data))}
        if data == desired:
            result = {"status": "recovered", "revision": asdict(ObjectRef.of(data))}
        elif ObjectRef.of(data) == base:
            result = durable._checkpoint_locked(w, root, expected=base)
            result["status"] = "recovered"
        else:
            raise TypedNodeError("Project checkpoint changed since pending write; inspect explicitly")
        _clear(root, w, local)
        if outcome is not None:
            result["transition"] = outcome
        return result
