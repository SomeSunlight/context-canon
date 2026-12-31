"""Explicit Git-portable checkpoint for the isolated typed workspace.

Authored YAML/Resources stay in the checkout. Immutable project-owned evidence
is content-addressed, encoded as binary objects; a small manifest binds the
exact observed authority and compiler result. The runtime cache is rebuildable.
No staging, commits, remote transport, migration, adoption or automatic pruning.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import asdict
import json
from pathlib import Path
import re
import tempfile
import zlib

from .snapshot_engine import LocalObjectStore, ObjectRef, Snapshot
from .typed_nodes import TypedNodeError, NODE_FILE
from .typed_workspace import (
    TypedWorkspace, ConversionReceipt, ACTIVE, RECEIPT, LOCK, RESOURCE_PENDING,
    _canonical, _kind, _read, _root, _write, _remove,
)
from .typed_acceptance import STATE, _fingerprint
from .typed_resource_history import POINTER, _baseline
from .snapshot_packages import PackageBinding, resolve_package

LEGACY_SCHEMA = "contextcanon/durable-workspace/v1"
SCHEMA = "contextcanon/durable-workspace/v2"
DIRECTORY = ".context/durable"
INDEX = "checkpoint.json"
PROJECT_LOCK = "checkpoint.lock"
PENDING = "checkpoint.pending.json"
LOCAL_PENDING = "durable-write.pending.json"
MAGIC = b"CCO1\0"
LEGACY_ATTRIBUTES = b"objects/** -text -diff\ncheckpoint.json text eol=lf\n"
ATTRIBUTES = LEGACY_ATTRIBUTES + b"records/*.json text eol=lf\n"
NATIVE = frozenset({"work-records.json", "task-records.json", "knowledge-records.json",
                    "artifact-state.json", "import-findings.json"})
NATIVE_DIRECTORY = "records"
RECORDS = re.compile(r"(edit|acceptance-abort|resource-move|review|move-review)-([0-9a-f]{64})\.json")
# Deliberately explicit and bounded for the MVR. No inspection of arbitrary
# file content for apparent references, and no copy of unreferenced cache bytes.
MAX_OBJECT = 256 * 1024 * 1024
MAX_TOTAL = 1024 * 1024 * 1024
MAX_COUNT = 100000


def _ref(value):
    try:
        result = ObjectRef(**value)
    except (TypeError, ValueError) as exc:
        raise TypedNodeError("Invalid durable object reference") from exc
    if result.size > MAX_OBJECT:
        raise TypedNodeError("Durable object exceeds MVR size bound")
    return result


def _json(data):
    try:
        result = json.loads(data)
        if _canonical(result) != data:
            raise ValueError("noncanonical JSON")
        return result
    except (ValueError, TypeError, UnicodeError) as exc:
        raise TypedNodeError("Invalid durable record encoding") from exc


def _record_kind(name):
    if name == "knowledge-records.json":
        return "knowledge-records"
    if name == "task-records.json":
        return "task-records"
    if name == "work-records.json":
        return "work-records"
    if name == "import-findings.json":
        return "import-findings"
    if name == "artifact-state.json":
        return "artifact-state"
    if name == RECEIPT:
        return "conversion"
    if name == ACTIVE:
        return "active"
    if name == STATE:
        return "state"
    if name == POINTER:
        return "pointer"
    match = RECORDS.fullmatch(name)
    if match:
        return match[1]
    raise TypedNodeError("Unknown control record; classify before checkpoint: " + name)


def _children(kind, data):
    """Follow actual sealed-byte fields only, not digest-shaped observations."""
    if kind == "closure-proof":
        from .work_closure import retained_refs
        return retained_refs(data)
    if kind == "knowledge-records":
        from .knowledge_records import retained_refs
        return retained_refs(data)
    if kind in ("task-records", "task-brief", "task-result"):
        from . import task_records
        return {"task-records":task_records.retained_refs,"task-brief":task_records.brief_refs,
                "task-result":task_records.result_refs}[kind](data)
    if kind == "work-records":
        from .work_records import retained_refs
        return retained_refs(data)
    if kind == "import-findings":
        from .import_findings import retained_refs
        return retained_refs(data)
    if kind == "artifact-state":
        from .artifact_tracker import retained_refs
        return sorted(retained_refs(data), key=lambda pair: (pair[0].sha256,pair[1]))
    if kind == "leaf":
        return []
    if kind == "snapshot":
        return [(e.object, "leaf") for e in Snapshot.decode(data).entries]
    if kind == "conversion":
        receipt = ConversionReceipt.decode(data)
        return ([(r, k) for e in receipt.nodes for r, k in
                 ((e.original, "snapshot"), (e.authority, "leaf"), (e.projection, "leaf"))]
                + [(r, k) for p in receipt.packages for r, k in
                   ((p.revision, "snapshot"), (p.presentation, "leaf"))])
    value = _json(data)
    refs = []
    def add(v, k):
        if v is not None:
            refs.append((_ref(v), k))
    def schema(*allowed):
        if value.get("schema") not in allowed:
            raise TypedNodeError("Unsupported durable evidence schema for " + kind)
    if kind == "active":
        if set(value) != {"receipt"}:
            raise TypedNodeError("Invalid activation marker")
        add(value["receipt"], "conversion")
    elif kind == "pointer":
        add(value, "baseline")
    elif kind == "state":
        schema("contextcanon/acceptance-state/v1")
        if value["pending"] is not None:
            raise TypedNodeError("Recover pending acceptance before durable checkpoint")
        add(value["head"], "decision")
    elif kind == "decision":
        schema("contextcanon/acceptance-decision/v1")
        add(value["conversion"], "conversion")
        add(value["prior"], "decision")
        add(value["review"], "review")
    elif kind == "review":
        schema("contextcanon/acceptance-review/v1", "contextcanon/acceptance-review/v2")
        add(value["conversion"], "conversion")
        add(value["prior"], "decision")
        add(value["before"], "leaf")
        add(value["after"], "leaf")
        for item in value.get("candidates", [value]):
            add(item["snapshot"], "snapshot")
            add(item["presentation"], "leaf")
    elif kind == "baseline":
        schema("contextcanon/resource-baseline/v1")
        add(value["conversion"], "conversion")
        for item in value["packages"].values():
            add(item["snapshot"], "snapshot")
    elif kind == "edit":
        schema("contextcanon/edit-attempt/v1")
        add(value["conversion"], "conversion")
        add(value["previous"], "leaf")
        add(value["replacement"], "leaf")
    elif kind == "acceptance-abort":
        schema("contextcanon/acceptance-abort/v1")
        add(value["decision"], "decision")
        add(value["restored"], "leaf")
    elif kind == "resource-move":
        schema("contextcanon/resource-move-outcome/v1")
        add(value["review"], "move-review")
    elif kind == "move-review":
        schema("contextcanon/resource-move-review/v1", "contextcanon/resource-move-review/v2")
        add(value["conversion"], "conversion")
        add(value["acceptance_head"], "decision")
        add(value["resource"], "leaf")
        add(value.get("historical_baseline"), "baseline")
        for item in value["observed"].values():
            add(item["authority"], "leaf")
        for item in value["changes"].values():
            add(item["before"], "leaf")
            add(item["after"], "leaf")
    else:
        raise TypedNodeError("Unknown durable evidence role")
    return refs


def retain_review(workspace, kind, ref):
    """Root exact review evidence inside an already authorized durable transaction."""
    if kind not in ("review", "move-review"):
        raise TypedNodeError("Unsupported retained review kind")
    content = workspace.store.read(ref)
    path = workspace.control / f"{kind}-{ref.sha256}.json"
    previous = _read(path)
    if previous is not None and previous != content:
        raise TypedNodeError("Retained review identity collision")
    if previous is None:
        _write(path, None, content)


def _controls(workspace, *, allow_resource_pending=False):
    result = {}
    for p in sorted(workspace.control.iterdir()):
        if p.name in (LOCK, LOCAL_PENDING):
            continue
        if p.name == RESOURCE_PENDING:
            if allow_resource_pending:
                continue
            raise TypedNodeError("Recover pending Resource move before durable checkpoint")
        kind = _record_kind(p.name)
        content = _read(p)
        if content is None:
            raise TypedNodeError("Control record disappeared")
        ref = ObjectRef.of(content)
        match = RECORDS.fullmatch(p.name)
        if match and (match[2] != ref.sha256 or workspace.store.read(ref) != content):
            raise TypedNodeError("Control evidence differs from sealed identity")
        if kind == "conversion" and workspace.store.read(ref) != content:
            raise TypedNodeError("Conversion receipt differs from sealed identity")
        result[p.name] = content
    if not {RECEIPT, ACTIVE, POINTER} <= result.keys():
        raise TypedNodeError("Missing active durable control records")
    return result


def _closure(controls, read):
    objects, seen = {}, set()
    todo = [(ObjectRef.of(content), _record_kind(name)) for name, content in controls.items()]
    direct = {ObjectRef.of(content): content for content in controls.values()}
    total = 0
    while todo:
        ref, kind = todo.pop()
        if (ref, kind) in seen:
            continue
        seen.add((ref, kind))
        if ref not in objects:
            if ref.size > MAX_OBJECT or len(objects) >= MAX_COUNT or total + ref.size > MAX_TOTAL:
                raise TypedNodeError("Durable checkpoint exceeds MVR bounds")
            content = direct[ref] if ref in direct else read(ref)
            if ObjectRef.of(content) != ref:
                raise TypedNodeError("Durable object content mismatch")
            objects[ref] = content
            total += ref.size
        try:
            todo.extend(_children(kind, objects[ref]))
        except (KeyError, TypeError, AttributeError) as exc:
            raise TypedNodeError("Invalid durable evidence structure: " + kind) from exc
    return objects


def _directory(path):
    if not _kind(path, directory=True):
        path.mkdir()
    if not _kind(path, directory=True):
        raise TypedNodeError("Durable directory unavailable")
    return path


def _root_dir(repo, *, create=False):
    base = _root(repo)
    for part in DIRECTORY.split("/"):
        base = base / part
        if create:
            _directory(base)
        elif not _kind(base, directory=True):
            raise TypedNodeError("No durable checkpoint directory")
    return base


def _object_path(root, ref, *, create=False):
    for part in ("objects", ref.sha256[:2]):
        root = root / part
        if create:
            _directory(root)
        elif not _kind(root, directory=True):
            raise TypedNodeError("Missing durable object directory")
    return root / (ref.sha256[2:] + ".cco")


def _unpack(data, ref):
    if data is None or not data.startswith(MAGIC):
        raise TypedNodeError("Missing or invalid durable object envelope")
    try:
        decoder = zlib.decompressobj()
        content = decoder.decompress(data[len(MAGIC):], ref.size + 1)
        if not decoder.eof or decoder.unused_data or decoder.unconsumed_tail or ObjectRef.of(content) != ref:
            raise ValueError("size, digest or envelope mismatch")
        return content
    except (ValueError, zlib.error) as exc:
        raise TypedNodeError("Corrupt durable object: " + ref.sha256) from exc


def _read_object(root, ref):
    p = _object_path(root, ref)
    if not _kind(p):
        raise TypedNodeError("Missing durable object: " + ref.sha256)
    # A compressed object may be slightly bigger than the uncompressed bytes.
    if p.stat().st_size > ref.size + ref.size // 100 + 1024:
        raise TypedNodeError("Excessive durable envelope size")
    return _unpack(_read(p), ref)


def _put_object(root, ref, content):
    path = _object_path(root, ref, create=True)
    before = _read(path)
    if before is None:
        _write(path, None, MAGIC + zlib.compress(content, level=9))
    if _read_object(root, ref) != content:
        raise TypedNodeError("Durable object collision")


def _observe_locked(w, *, file_overrides=None, include_invalidation=False):
    receipt = w._receipt()
    authorities, revisions, registry = w._active_inputs(receipt)
    compiled = w._compile(authorities, registry, file_overrides=file_overrides)
    # Baseline packages and original legacy source must remain recoverable,
    # even if not consulted during ordinary build.
    # Validate project-owned operational records against this conversion too.
    from .artifact_tracker import _read_ledger
    from .import_findings import _load
    artifact_raw, artifacts = _read_ledger(w, receipt)
    _, imports = _load(w, receipt)
    from .work_records import _load as load_work, _validate_links
    _, _, issues, _ = load_work(w, receipt)
    _validate_links(w, receipt, issues)
    from .task_records import _load as load_tasks
    load_tasks(w, receipt)
    from .knowledge_records import _load as load_knowledge
    load_knowledge(w, receipt)
    _, entries = _baseline(w, receipt)
    for item in entries.values():
        resolve_package(w.store, _ref(item["snapshot"]), PackageBinding(**item["binding"]))
    observed = _fingerprint(w, compiled, revisions)
    if include_invalidation:
        from .local_invalidation import derive
        return observed, derive(w, compiled, revisions, imports, artifact_raw, artifacts)
    return observed


def _pending_guard(repo, control=None):
    base = _root(repo)
    for part in DIRECTORY.split("/"):
        base = base / part
        if not _kind(base, directory=True):
            break
    else:
        if _read(base / PENDING) is not None:
            raise TypedNodeError("Project durable write pending; recover the originating runtime explicitly")
    if control is not None and _read(control / LOCAL_PENDING) is not None:
        raise TypedNodeError("Runtime durable write pending; recover explicitly")


@contextmanager
def _project_lock(repo):
    from .fs_cleanup import remove_empty_directory
    root = _root_dir(repo, create=True)
    lock = root / PROJECT_LOCK
    try:
        lock.mkdir()
    except FileExistsError as exc:
        raise TypedNodeError("Project checkpoint locked; inspect owner/interruption before recovery") from exc
    try:
        yield root
    finally:
        if not remove_empty_directory(lock):
            raise TypedNodeError("Project checkpoint lock not released; inspect tool-owned lock")


def _native_sources(controls):
    """Stable, readable Git source encoding; sealed event bytes stay exact."""
    return {name: (json.dumps(_json(content), ensure_ascii=False, sort_keys=True,
                             indent=2) + "\n").encode("utf-8")
            for name, content in controls.items() if name in NATIVE}


def _native_files(root):
    folder = root / NATIVE_DIRECTORY
    if not _kind(folder, directory=True):
        return {}
    actual = {}
    for path in sorted(folder.iterdir()):
        if path.name not in NATIVE:
            raise TypedNodeError("Unknown native record source: " + path.name)
        if not _kind(path) or path.stat().st_size > MAX_OBJECT:
            raise TypedNodeError("Missing or excessive native record source")
        actual[path.name] = _read(path)
        if actual[path.name] is None:
            raise TypedNodeError("Native record source disappeared")
    return actual


def _native_expected(value, controls):
    return _native_sources(controls) if value is not None and value["schema"] == SCHEMA else {}


def _verify_native(root, expected):
    actual = _native_files(root)
    if actual != expected:
        raise TypedNodeError("Native record sources differ from the exact durable checkpoint")
    return {name: _canonical(json.loads(raw)) for name, raw in actual.items()}


def _native_history(previous, current):
    """A manual checkpoint must not discard previously accepted native history."""
    def prefix(old, new):
        return new[:len(old)] == old

    def contains(old, new):
        return all(k in new and new[k] == v for k, v in old.items())

    for name in NATIVE & previous.keys():
        if name not in current:
            raise TypedNodeError("Native record history cannot disappear: " + name)
        old, new = _json(previous[name]), _json(current[name])
        valid = old["schema"] == new["schema"] and old["conversion"] == new["conversion"]
        if name in ("work-records.json", "knowledge-records.json"):
            valid = valid and prefix(old["events"], new["events"])
        elif name == "task-records.json":
            for key, item in old["tasks"].items():
                other = new["tasks"].get(key)
                valid = valid and other is not None and (
                    all(item[k] == other[k] for k in ("brief", "actor", "rationale"))
                    and (item["result"] is None or item["result"] == other["result"])
                    and prefix(item["reviews"], other["reviews"]))
        elif name == "artifact-state.json":
            for key, item in old["tracks"].items():
                other = new["tracks"].get(key)
                valid = valid and other is not None and (
                    item["spec"] == other["spec"] and contains(item["findings"], other["findings"])
                    and prefix(item["reviews"], other["reviews"]))
        elif name == "import-findings.json":
            for key, item in old["findings"].items():
                other = new["findings"].get(key)
                valid = valid and other is not None and (
                    item["first"] == other["first"] and prefix(item["decisions"], other["decisions"]))
            # Current observations are deliberately replaceable; findings
            # and disposition history are not.
        if not valid:
            raise TypedNodeError("Native record history diverges from durable base: " + name)


def _native_preflight(root, prior, desired):
    """Allow only exact base or staged postimages; never adopt arbitrary files."""
    actual = _native_files(root)
    if not set(prior) <= set(desired):
        raise TypedNodeError("Native record history cannot disappear from a checkpoint")
    for name in set(actual) | set(prior) | set(desired):
        if actual.get(name) not in (prior.get(name), desired.get(name)):
            raise TypedNodeError("Native record source has unknown bytes: " + name)
    return actual


def _publish_native(root, prior, desired):
    actual = _native_preflight(root, prior, desired)
    if desired:
        folder = _directory(root / NATIVE_DIRECTORY)
        for name, raw in sorted(desired.items()):
            _write(folder / name, actual.get(name), raw)
    _verify_native(root, desired)


def _payload(observed, controls, objects, *, schema=SCHEMA):
    return _canonical({"schema": schema, "observed": observed,
                       "controls": {n: asdict(ObjectRef.of(b)) for n, b in controls.items()},
                       "objects": [asdict(r) for r in sorted(objects, key=lambda r: r.sha256)]})


def checkpoint(w, *, expected=None):
    """Explicit project-owned checkpoint, serialized across runtime directories."""
    with w._locked(), _project_lock(w.repo) as root:
        _pending_guard(w.repo, w.control)
        return _checkpoint_locked(w, root, expected=expected)


def _checkpoint_locked(w, root, *, expected, required_observed=None):
    """Caller holds both locks; publish objects first and exact index last."""
    w.last_local_invalidation = None
    observed, invalidation = _observe_locked(w, include_invalidation=True)
    if required_observed is not None and observed != required_observed:
        raise TypedNodeError("Checkout differs from the reviewed durable outcome")
    controls = _controls(w)
    objects = _closure(controls, w.store.read)
    if _observe_locked(w) != observed or _controls(w) != controls:
        raise TypedNodeError("Workspace changed during durable checkpoint")
    index = root / INDEX
    before = _read(index)
    if (ObjectRef.of(before) if before is not None else None) != expected:
        raise TypedNodeError("Stale durable checkpoint; inspect exact index before replacing")
    previous_value, previous_controls = None, {}
    if before is not None:
        loaded, previous_value, previous_controls, _, _ = _load_checkpoint(w.repo, verify_native=False)
        if loaded != before:
            raise TypedNodeError("Durable checkpoint changed before publication")
    _native_history(previous_controls, controls)
    previous_native = _native_expected(previous_value, previous_controls)
    desired_native = _native_sources(controls)
    _native_preflight(root, previous_native, desired_native)
    attrs = _read(root / ".gitattributes")
    if attrs not in (None, LEGACY_ATTRIBUTES, ATTRIBUTES):
        raise TypedNodeError("Unmanaged durable Git attributes; inspect explicitly")
    if before is None and any(p.name not in {".gitattributes", "objects", NATIVE_DIRECTORY, PROJECT_LOCK} for p in root.iterdir()):
        raise TypedNodeError("Unmanaged files in durable checkpoint directory")
    _write(root / ".gitattributes", attrs, ATTRIBUTES)
    for ref, content in sorted(objects.items(), key=lambda item: item[0].sha256):
        _put_object(root, ref, content)
    _publish_native(root, previous_native, desired_native)
    payload = _payload(observed, controls, objects)
    # Check inputs again before committing the index. External editors do
    # not participate in this advisory lock; no multi-file atomicity claim.
    if (_observe_locked(w, include_invalidation=True) != (observed, invalidation)
            or _controls(w) != controls):
        raise TypedNodeError("Workspace changed before durable checkpoint publication")
    _verify_native(root, desired_native)
    _write(index, before, payload)
    w.last_local_invalidation = invalidation
    return {"local_invalidation": invalidation, "status": "checkpointed", "path": DIRECTORY + "/" + INDEX,
            "revision": asdict(ObjectRef.of(payload)), "objects": len(objects),
            "payload_bytes": sum(r.size for r in objects),
            "envelope_bytes": sum(_object_path(root, r).stat().st_size for r in objects)}


def _load_checkpoint(repo, *, verify_native=True):
    root = _root_dir(repo)
    index = root / INDEX
    if not _kind(index) or index.stat().st_size > 32 * 1024 * 1024:
        raise TypedNodeError("Missing or excessive durable index")
    data = _read(index)
    if data is None or len(data) > 32 * 1024 * 1024:
        raise TypedNodeError("Missing or excessive durable index")
    value = _json(data)
    from .schema_compatibility import require_schema
    require_schema(value, (LEGACY_SCHEMA, SCHEMA), TypedNodeError)
    if (not isinstance(value, dict) or set(value) != {"schema", "observed", "controls", "objects"}
            or value["schema"] not in (LEGACY_SCHEMA, SCHEMA) or not isinstance(value["observed"], dict)
            or not isinstance(value["controls"], dict) or not isinstance(value["objects"], list)):
        raise TypedNodeError("Unsupported durable index")
    refs = [_ref(r) for r in value["objects"]]
    if (len(refs) > MAX_COUNT or [r.sha256 for r in refs] != sorted({r.sha256 for r in refs})
            or sum(r.size for r in refs) > MAX_TOTAL):
        raise TypedNodeError("Invalid or excessive durable object index")
    known = set(refs)
    def read(ref):
        if ref not in known:
            raise TypedNodeError("Durable reference missing from index")
        return _read_object(root, ref)
    controls = {}
    for name, item in value["controls"].items():
        _record_kind(name)
        ref = _ref(item)
        if RECORDS.fullmatch(name) and RECORDS.fullmatch(name)[2] != ref.sha256:
            raise TypedNodeError("Durable control filename differs from evidence identity")
        controls[name] = read(ref)
    if not {RECEIPT, ACTIVE, POINTER} <= controls.keys():
        raise TypedNodeError("Missing required durable control records")
    if verify_native:
        # Consume the exact readable sources, not a silent fallback to the
        # binary recovery copy when a current source is missing or altered.
        controls.update(_verify_native(root, _native_expected(value, controls)))
    objects = _closure(controls, read)
    if set(objects) != known:
        raise TypedNodeError("Durable checkpoint object closure differs from manifest")
    receipt = ConversionReceipt.decode(controls[RECEIPT])
    if (set(value["observed"]) != {e.path for e in receipt.nodes}
            or any(not isinstance(v, dict) or set(v) != {"authority", "binding"}
                   for v in value["observed"].values())):
        raise TypedNodeError("Durable checkpoint scope differs from conversion")
    return data, value, controls, objects, receipt


def restore_checkpoint(repo, destination):
    """Rebuild an absent external runtime directory from the exact checkout.

    Preflight all evidence and compile in an isolated sibling staging directory.
    No checkout writes or implicit mode switch. Commit the recovered runtime
    directory only after validation; refuse existing destination.
    """
    repo = _root(repo)
    destination = Path(destination).absolute()
    parent = _root(destination.parent)
    destination = parent / destination.name
    if destination.is_relative_to(repo) or repo.is_relative_to(destination) or destination.exists() or destination.is_symlink():
        raise TypedNodeError("Restore requires an absent external runtime directory")
    _pending_guard(repo)
    data, value, controls, objects, receipt = _load_checkpoint(repo)
    # Reject a different Git branch/worktree before creating runtime files.
    for entry in receipt.nodes:
        path = repo
        for part in Path(entry.path).parts:
            path = path / part
            if not _kind(path, directory=True):
                raise TypedNodeError("Missing authorized durable Node")
        raw = _read(path / NODE_FILE)
        if raw is None or ObjectRef.of(raw) != _ref(value["observed"][entry.path]["authority"]):
            raise TypedNodeError("Checkout authority differs from durable checkpoint: " + entry.path)
    with tempfile.TemporaryDirectory(prefix="cc-durable-", dir=parent) as temp:
        staged = Path(temp) / "runtime"
        staged.mkdir()
        control, store = staged / "control", staged / "store"
        control.mkdir()
        store.mkdir()
        local = LocalObjectStore(store)
        for ref, content in objects.items():
            if local.put(content) != ref:
                raise TypedNodeError("Runtime object restoration mismatch")
        for name, content in controls.items():
            _write(control / name, None, content)
        workspace = TypedWorkspace(repo, control, local, node_paths=[e.path for e in receipt.nodes])
        with workspace._locked():
            if _observe_locked(workspace) != value["observed"]:
                raise TypedNodeError("Checkout Resources or compiled result differ from durable checkpoint")
            if _controls(workspace) != controls:
                raise TypedNodeError("Restored control records differ")
        _pending_guard(repo)
        if _read(_root_dir(repo) / INDEX) != data:
            raise TypedNodeError("Durable index changed during restore")
        _verify_native(_root_dir(repo), _native_expected(value, controls))
        if destination.exists() or destination.is_symlink():
            raise TypedNodeError("Restore destination appeared; no overwrite")
        staged.rename(destination)
    return {"status": "restored", "control": str(destination / "control"),
            "store": str(destination / "store"), "node_paths": [e.path for e in receipt.nodes],
            "revision": asdict(ObjectRef.of(data))}


@contextmanager
def temporary_checkpoint_workspace(repo):
    """Explicit offline reader, with no persistent runtime or checkout writes.

    An external private temporary directory is the only write destination.
    No automatic activation, discovery, cache reuse or deletion of user data.
    """
    repo = _root(Path(repo))
    parent = Path(tempfile.gettempdir()).resolve(strict=True)
    if parent.is_relative_to(repo):
        raise TypedNodeError("Temporary checkpoint runtime must be outside the authorized checkout")
    with tempfile.TemporaryDirectory(prefix="cc-read-", dir=parent) as temporary:
        result = restore_checkpoint(repo, Path(temporary) / "runtime")
        workspace = TypedWorkspace(repo, Path(result["control"]),
                                   LocalObjectStore(Path(result["store"])),
                                   node_paths=result["node_paths"])
        yield workspace, ObjectRef(**result["revision"])


def checkpoint_projection(workspace, revision, scope):
    """Project the exact verified checkpoint, not later uncheckpointed YAML.

    The observation supplies the actual compiled package fingerprint; checking
    only the index before restore would permit a change between restore and
    the later read. External editors still do not share the cooperative lock.
    """
    from .context_graph import project_contexts
    _pending_guard(workspace.repo)
    index = _root_dir(workspace.repo) / INDEX
    data = _read(index)
    if data is None or ObjectRef.of(data) != revision:
        raise TypedNodeError("Durable checkpoint changed before consumption")
    # A native source can change without an index update; fail closed even
    # when the selected Context itself is unaffected.
    value = _json(data)
    controls = {name: workspace.store.read(_ref(item)) for name, item in value["controls"].items()
                if name in NATIVE}
    _verify_native(_root_dir(workspace.repo), _native_expected(value, controls))
    expected = value["observed"]
    compiled, revisions, packages, authorities = workspace.observe(
        include_packages=True, include_authorities=True)
    if _fingerprint(workspace, compiled, revisions) != expected:
        raise TypedNodeError("Checkout authority or Resources changed after checkpoint restoration")
    result = project_contexts(scope, compiled, revisions, accepted_contents=packages,
                              authorities=authorities)
    _pending_guard(workspace.repo)
    if _read(index) != data:
        raise TypedNodeError("Durable checkpoint changed during consumption")
    _verify_native(_root_dir(workspace.repo), _native_expected(value, controls))
    return result
