"""Reversible publication layout for authorized Nodes in a disposable checkout."""
from dataclasses import asdict, replace

from .adapter_ownership import ADAPTERS
from .durable_workspace import _controls, _load_checkpoint, _observe_locked, _project_lock, _root_dir
from .harness_bootstrap import bootstrap_bytes
from .outputs import expected_outputs
from .snapshot_engine import ObjectRef
from .typed_nodes import TypedNodeError
from .typed_workspace import LEGACY, _canonical, _kind, _read, _remove, _write


def _parents(root, path, *, create=False):
    parent = root
    for part in path.relative_to(root).parent.parts:
        parent = parent / part
        if not _kind(parent, directory=True) and create:
            parent.mkdir()


def _targets(w, receipt, compiled):
    targets = {}
    authored = {w.repo / origin.repo_path for node in compiled.values()
                for origin in node.resource_origins.values() if origin.node_id == node.metadata.id}
    # An authored Markdown link to an authorized Node's Official Context is
    # represented by the compiler's package-local bridge, not source file bytes.
    authored.difference_update(root / "CONTEXT.md" for root in compiled)
    for entry in receipt.nodes:
        root = w._node(entry.path)
        node = compiled[root]
        # Handle adapter transitions separately: the ordinary legacy writer
        # correctly refuses to overwrite a valid on-demand bootstrap.
        legacy = expected_outputs(replace(node, adapters={}))
        legacy[LEGACY] = w.store.read(entry.projection)
        sources = {}
        for adapter in node.metadata.adapters:
            name = ADAPTERS[adapter]
            legacy[name] = node.adapters[name].encode("utf-8")
            sources[name] = bootstrap_bytes(adapter, entry.path)
        for name, materialized in legacy.items():
            path = root / name
            _parents(w.repo, path)
            if path in authored or path in targets:
                raise TypedNodeError(f"Publication overlaps an authored Resource or another Node: {path}")
            targets[path] = (materialized, sources.get(name))
    return targets


def projection_layout(w, mode, *, expected=None):
    """Compare against reproducible exact bytes; retry either direction by revision."""
    if mode not in ("on-demand", "compatibility"):
        raise TypedNodeError("Unknown projection layout")
    _root_dir(w.repo)
    with w._locked(), _project_lock(w.repo):
        index, state, controls, _, receipt = _load_checkpoint(w.repo)
        if _observe_locked(w) != state["observed"] or _controls(w) != controls:
            raise TypedNodeError("Create a matching project-owned checkpoint before changing publication layout")
        authorities, _, registry = w._active_inputs(receipt)
        compiled = w._compile(authorities, registry)
        targets = _targets(w, receipt, compiled)
        operations = []
        fingerprint = {}
        for path, pair in sorted(targets.items()):
            before = _read(path)
            materialized, on_demand = pair
            destination = on_demand if mode == "on-demand" else materialized
            if before not in (None, *pair):
                raise TypedNodeError(f"Unrecognized projection bytes; preserve or resolve drift: {path}")
            rel = path.relative_to(w.repo).as_posix()
            fingerprint[rel] = [None if raw is None else asdict(ObjectRef.of(raw)) for raw in pair]
            if before != destination:
                operations.append((rel, path, before, destination))
        plan = {"mode": mode, "checkpoint": asdict(ObjectRef.of(index)), "projections": fingerprint}
        revision = ObjectRef.of(_canonical(plan)).sha256
        result = {"revision": revision, "mode": mode, "changes": [r[0] for r in operations],
                  "applied": False}
        if expected is None:
            return result
        if expected != revision:
            raise TypedNodeError("Projection layout requires the exact reviewed revision")
        for _, path, before, destination in operations:
            _parents(w.repo, path, create=destination is not None)
            if destination is None:
                _remove(path, before)
            else:
                _write(path, before, destination)
        if _observe_locked(w) != state["observed"]:
            raise TypedNodeError("Recheck the checkpoint before resuming the publication transition")
        return dict(result, applied=True)
