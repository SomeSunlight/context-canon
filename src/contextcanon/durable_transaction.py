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


def _marker(base):
    return _canonical({"schema": "contextcanon/durable-write/v1",
                       "transaction": uuid4().hex, "base": asdict(base)})


def _clear(root, w, marker):
    # The new index is already durable (or the mutation was refused). Keep
    # the local recovery proof until project-marker removal succeeds.
    _remove(root / durable.PENDING, marker)
    _remove(w.control / durable.LOCAL_PENDING, marker)


@contextmanager
def durable_mutation(w):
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
        marker = _marker(base)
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


def recover_write(w):
    """Explicit operator recovery; only matching retained runtime can publish."""
    with w._locked(recovery=True), durable._project_lock(w.repo) as root:
        local = _read(w.control / durable.LOCAL_PENDING)
        pending = _read(root / durable.PENDING)
        if local is None or (pending is not None and pending != local):
            raise TypedNodeError("Recovery requires the exact originating runtime marker")
        marker = durable._json(local)
        if (not isinstance(marker, dict) or set(marker) != {"schema", "transaction", "base"}
                or marker["schema"] != "contextcanon/durable-write/v1"
                or not isinstance(marker["transaction"], str)
                or len(marker["transaction"]) != 32):
            raise TypedNodeError("Invalid durable write marker")
        base = durable._ref(marker["base"])
        data, _, _, _, _ = durable._load_checkpoint(w.repo)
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
        return result
