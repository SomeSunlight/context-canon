"""Personal inspection profile. No project write, adoption or processing grants."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory, mkdtemp
from urllib.parse import urlsplit

from .dependency_core import Availability, Coverage, GraphError
from .durable_workspace import DIRECTORY, INDEX, PENDING, LEGACY_SCHEMA, SCHEMA, restore_checkpoint
from .graph_cli import _mapping
from .library_cli import discover
from .parser import ContextCanonError
from .snapshot_engine import LocalObjectStore
from .typed_nodes import NODE_FILE, NodeAuthority
from .schema_compatibility import require_schema
from .typed_workspace import TypedWorkspace, _root, _read, _write, _kind


def inspect_project(repo):
    scan = discover(repo)
    root = Path(scan["root"])
    paths = []
    typed = []
    for candidate in scan["candidates"]:
        if candidate["repository"] not in (None, str(root)):
            raise GraphError("Select each nested repository separately")
        path = candidate["path"]
        paths.append(path)
        if NODE_FILE in candidate["formats"]:
            raw = _read(root / path / NODE_FILE)
            NodeAuthority.decode(raw)
            typed.append(path)
    for part in (root / ".context", root / DIRECTORY):
        if not _kind(part, directory=True):
            break
    else:
        index = _read(root / DIRECTORY / INDEX)
        if index is not None:
            require_schema(json.loads(index, object_pairs_hook=_mapping), (LEGACY_SCHEMA, SCHEMA), GraphError)
            if not typed:
                raise GraphError("Checkpoint exists but Node YAML is missing")
        elif typed:
            raise GraphError("Missing checkpoint. Restore project evidence before opening.")
    if typed and not (root / DIRECTORY / INDEX).is_file():
        raise GraphError("Missing checkpoint. Restore project evidence before opening.")
    if typed and len(typed) != len(paths):
        raise GraphError("Inconsistent Node authorities. Verify the checkout.")
    return {**scan, "paths": paths, "mode": "YAML" if typed else
            "Markdown · read only" if paths else "Onboarding required"}


def git(root, *args, batch=None):
    try:
        env = {key: value for key, value in os.environ.items()
               if key not in {"GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR",
                              "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES"}}
        output = subprocess.run(["git", "--no-replace-objects", "-C", str(root),
                               "-c", "core.hooksPath=" + str(root / ".git/no-hooks"), "-c", "protocol.allow=never",
                               "-c", "protocol.https.allow=always", "-c", "http.followRedirects=false",
                               *args], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              input=batch, env={**env, "GIT_TERMINAL_PROMPT": "0"},
                              check=True, timeout=120).stdout
        return output if batch is not None else output.decode().rstrip("\n")
    except (subprocess.SubprocessError, OSError) as exc:
        raise GraphError("Git operation failed. Check access, revision and local cache.") from exc


def pinned_files(repo, sha, *, create=False):
    """Materialize exact regular blobs without checkout hooks, filters or LFS."""
    from io import BytesIO
    from pathlib import PureWindowsPath

    if not re.fullmatch(r"[a-f0-9]{40}", sha) or git(repo, "rev-parse", "HEAD") != sha:
        raise GraphError("Cached commit differs from pinned revision")
    entries = {}
    total = 0
    for record in git(repo, "ls-tree", "-rlz", sha).split("\0"):
        if not record:
            continue
        meta, path = record.split("\t", 1)
        mode, kind, oid, size = meta.split()
        if mode not in ("100644", "100755") or kind != "blob":
            raise GraphError("Incomplete coverage. Links and submodules require separate inspection.")
        parts = path.split("/")
        if ("\\" in path or ":" in path or any(ord(c) < 32 for c in path)
                or any(p.casefold() in ("", ".", "..", ".git") or p.endswith((" ", "."))
                       or PureWindowsPath(p).is_reserved() for p in parts)):
            raise GraphError("Nonportable Git path")
        total += int(size)
        if total > 256 * 1024**2 or len(entries) >= 20000:
            raise GraphError("Git snapshot exceeds 20000 files or 256 MiB")
        entries[path] = (oid, int(size))
    if create:
        requests = "".join(oid + "\n" for oid, _ in entries.values())
        blobs = BytesIO(git(repo, "cat-file", "--batch", batch=requests.encode()))
        for path, (oid, size) in entries.items():
            if blobs.readline() != f"{oid} blob {size}\n".encode():
                raise GraphError("Unexpected Git object")
            data = blobs.read(size)
            if len(data) != size or blobs.read(1) != b"\n":
                raise GraphError("Truncated Git object")
            dest = repo / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as stream:
                stream.write(data)
    def failed(error):
        raise error
    for directory, dirs, files in os.walk(repo, onerror=failed):
        parent = Path(directory)
        if parent == repo and ".git" in dirs:
            dirs.remove(".git")
        for name in dirs:
            _kind(parent / name, directory=True)
        for name in files:
            path = parent / name
            expected = entries.pop(path.relative_to(repo).as_posix(), None)
            if not expected or not _kind(path) or path.stat().st_size != expected[1]:
                raise GraphError("Cached files differ from pinned revision")
            digest = hashlib.sha1(f"blob {expected[1]}\0".encode(), usedforsecurity=False)
            digest.update(_read(path))
            if digest.hexdigest() != expected[0]:
                raise GraphError("Cached bytes differ from pinned revision")
    if entries:
        raise GraphError("Missing files in pinned revision")


def acquire(cache, location, ref):
    url = urlsplit(location)
    if (url.scheme != "https" or not url.hostname or not url.path.strip("/")
            or any(c in location for c in "@?#\\") or any(ord(c) <= 32 for c in location)):
        raise GraphError("Use an HTTPS repository URL without credentials, query or fragment.")
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_./-]*", ref) or ".." in ref:
        raise GraphError("Specify a branch, tag or full commit.")
    git(cache, "init", "-q")
    git(cache, "fetch", "--depth=1", "--no-tags", "--no-recurse-submodules", location, ref)
    sha = git(cache, "rev-parse", "--verify", "FETCH_HEAD^{commit}")
    if re.fullmatch("[a-fA-F0-9]{40}", ref) and sha != ref.lower():
        raise GraphError("Fetched revision differs from requested commit")
    git(cache, "update-ref", "--no-deref", "HEAD", sha)
    pinned_files(cache, sha, create=True)
    return sha


def mirror(source, target):
    """Bound the private conversion copy and refuse redirected or special files."""
    baseline = {}
    if target is not None:
        target.mkdir()
        (target / ".git").mkdir()
    count = size = 0
    def fail(error):
        raise error
    for directory, dirs, files in os.walk(source, onerror=fail):
        parent = Path(directory)
        dest = target / parent.relative_to(source) if target is not None else None
        if ".git" in dirs:
            if parent != source:
                raise GraphError("Open nested repositories separately")
            dirs.remove(".git")
        count += len(files) + len(dirs)
        if count > 20000:
            raise GraphError("Inspection exceeds 20000 entries")
        for name in dirs:
            _kind(parent / name, directory=True)
            if dest is not None:
                (dest / name).mkdir()
        for name in files:
            if name == ".git":
                continue
            path = parent / name
            _kind(path)
            size += path.stat().st_size
            if size > 256 * 1024**2:
                raise GraphError("Inspection exceeds 256 MiB")
            raw = _read(path)
            baseline[path.relative_to(source).as_posix()] = hashlib.sha256(raw).hexdigest()
            if dest is not None:
                (dest / name).write_bytes(raw)
    return baseline


class Profile:
    def __init__(self, home):
        home.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.home = _root(home)
        self.file = self.home / "sources.json"
        self.before = _read(self.file)
        self.sources = json.loads(self.before or b"{}", object_pairs_hook=_mapping)
        self.runtime = TemporaryDirectory(prefix="cc-view-")
        self.info = {}

    def add(self, location, ref, *, replacing=None):
        import uuid
        remote = location.startswith("https://")
        if remote:
            root = self.home / uuid.uuid4().hex
            root.mkdir()
            sha = acquire(root, location, ref or "HEAD")
        else:
            if not Path(location).is_absolute() or ref:
                raise GraphError("Provide an absolute local folder without a revision.")
            root = _root(Path(location))
            if (self.home.is_relative_to(root) or root.is_relative_to(self.home)
                    or Path(self.runtime.name).is_relative_to(root)):
                raise GraphError("Choose a project outside the personal profile.")
            location, sha = str(root), None
        projects = [root]
        if not remote:
            scan = discover(root)
            roots = {row["repository"] for row in scan["candidates"]}
            if scan["complete"] and roots and None not in roots and str(root) not in roots:
                projects = sorted(Path(path) for path in roots)
        updated = dict(self.sources)
        for project in projects:
            locator = location if remote else str(project)
            scope = location.rstrip("/").split("/")[-1].removesuffix(".git") if remote else project.name
            scope += " · " + (sha or hashlib.sha256(locator.encode()).hexdigest())[:12]
            if scope in updated:
                if updated[scope]["location"] == locator and updated[scope]["revision"] == sha:
                    continue
                raise GraphError("Conflicting project registration")
            updated[scope] = dict(location=locator, root=str(project), revision=sha)
        if replacing is not None:
            if updated == self.sources or replacing not in self.sources:
                raise GraphError("Cannot replace the original registration")
            del updated[replacing]
        if len(updated) > 200:
            raise GraphError("Choose a smaller folder. At most 200 projects can be loaded.")
        if updated == self.sources:
            raise GraphError("Project already registered")
        self.save(updated)

    def save(self, updated):
        content = json.dumps(updated, indent=2).encode()
        _write(self.file, self.before, content)
        self.sources, self.before = updated, content

    def edit_runtime(self, scope, current):
        """Keep the originating control and store across shutdown and refresh."""
        from uuid import uuid4

        source = self.sources[scope]
        if source["revision"] or self.info[scope]["mode"] != "YAML":
            raise GraphError("Only a verified local YAML project can enable editing")
        name = "edit-" + uuid4().hex
        restored = restore_checkpoint(current.repo, self.home / name)
        workspace = TypedWorkspace(current.repo, Path(restored["control"]),
                                   LocalObjectStore(Path(restored["store"])), node_paths=current.paths)
        self.save({**self.sources, scope: {**source, "runtime": name}})
        return workspace

    def recover(self, scope):
        from .durable_transaction import recover_write
        source = self.sources[scope]
        name = source.get("runtime", "")
        if source["revision"] or not re.fullmatch("edit-[a-f0-9]{32}", name):
            raise GraphError("Use the original editing profile for recovery")
        repo = _root(Path(source["root"]))
        scan = inspect_project(repo)
        if not scan["complete"] or scan["mode"] != "YAML":
            raise GraphError("Resolve incomplete discovery before recovery")
        base = _root(self.home / name)
        workspace = TypedWorkspace(repo, base / "control", LocalObjectStore(base / "store"),
                                   node_paths=scan["paths"])
        return recover_write(workspace)

    def load(self):
        workspaces, missing = {}, []
        for scope, source in self.sources.items():
            self.info[scope] = dict(source)
            try:
                repo = _root(Path(source["root"]))
                if source["revision"]:
                    pinned_files(repo, source["revision"])
                else:
                    from .project_upgrade import backup, _load
                    if _kind(backup(self.home, repo)):
                        self.info[scope]["upgrade_backup"] = True
                        if not _load(self.home, repo)[1]["complete"]:
                            self.info[scope]["mode"] = "Update interrupted"
                            raise GraphError("Review restoration of the interrupted project update.")
                scan = inspect_project(repo)
                self.info[scope]["mode"] = scan["mode"]
                if not scan["complete"]:
                    raise GraphError(f"Incomplete discovery: {scan['gaps'][0]}")
                if not scan["paths"]:
                    if not source["revision"] and not any(repo.iterdir()):
                        self.info[scope]["mode"] = "Empty folder"
                        raise GraphError("Create your first Context in this folder.")
                    raise GraphError("No Context found. Run contextcanon onboard --help for Markdown onboarding.")
                base = Path(mkdtemp(dir=self.runtime.name))
                if scan["mode"] == "YAML":
                    if _read(repo / DIRECTORY / PENDING) is not None and source.get("runtime"):
                        self.info[scope]["mode"] = "Recovery required"
                    restored = restore_checkpoint(repo, base / "runtime")
                    workspace = TypedWorkspace(repo, Path(restored["control"]),
                                               LocalObjectStore(Path(restored["store"])), node_paths=scan["paths"])
                else:
                    mirror(repo, base / "copy")
                    for name in ("control", "store"):
                        (base / name).mkdir()
                    workspace = TypedWorkspace(base / "copy", base / "control",
                                               LocalObjectStore(base / "store"), node_paths=scan["paths"])
                    workspace.prepare()
                    workspace.activate()
                workspaces[scope] = workspace
            except (ContextCanonError, OSError, ValueError) as exc:
                missing.append(Coverage(scope, Availability.UNAVAILABLE, reason=str(exc)))
        return workspaces, tuple(missing), ()


def prepare_project(profile, scope, name=""):
    """Review a new Context or a private upgrade copy. No writes to the source."""
    from uuid import uuid4
    from .durable_workspace import checkpoint
    from .typed_workspace import LEGACY

    source = profile.sources[scope]
    root = _root(Path(source["root"]))
    scan = inspect_project(root)
    if not scan["complete"] or scan["mode"] == "YAML":
        raise GraphError("Require complete Markdown discovery or an empty folder")
    create = not scan["paths"]
    if create and (source["revision"] or any(root.iterdir())):
        raise GraphError("Create requires an empty local folder. Use onboarding for existing content.")
    if create and not re.fullmatch(r"[\w][\w .-]{0,99}", name):
        raise GraphError("Choose a name using letters, numbers, spaces, dots or hyphens")
    if source["revision"]:
        raise GraphError("Use a local disposable copy for upgrades")
    base = Path(profile.runtime.name) / uuid4().hex
    base.mkdir()
    repo = base / "project"
    baseline = mirror(root, repo)
    if create:
        (repo / LEGACY).write_bytes(
            f'# {name}\n<!-- ctx:node id="{uuid4()}" name="{name}" version="1" -->\n'.encode())
    for folder in ("control", "store"):
        (base / folder).mkdir()
    workspace = TypedWorkspace(repo, base / "control", LocalObjectStore(base / "store"),
                               node_paths=scan["paths"] or ["."])
    receipt = workspace.prepare()
    workspace.activate()
    checkpoint(workspace)
    restore_checkpoint(repo, base / "verify")
    return {"scope": scope, "baseline": baseline, "create": create, "repo": repo, "root": root,
            "nodes": [node.path for node in receipt.nodes],
            "warnings": [warning for node in receipt.nodes for warning in node.warnings]}


def publish_project(profile, review, destination, *, keep_original=False):
    """Create-only publication. The original remains available for recovery."""
    from .typed_workspace import _remove
    repo = review["repo"]
    if review["create"]:
        target = _root(review["root"])
        if any(target.iterdir()):
            raise GraphError("The destination is no longer empty")
    else:
        target = Path(destination)
        if not target.is_absolute():
            raise GraphError("Specify a new absolute folder for the upgraded copy")
        target = _root(target.parent) / target.name
        if any(target.is_relative_to(p) or p.is_relative_to(target)
               for p in (review["root"], profile.home, Path(profile.runtime.name))):
            raise GraphError("Keep the new copy separate from the source and profile")
        target.mkdir(mode=0o700)
    created = []
    try:
        for path in sorted(repo.rglob("*"), key=lambda p: p == repo / DIRECTORY / INDEX):
            relative = path.relative_to(repo)
            if relative.parts[0] == ".git":
                continue
            dest = target / relative
            if path.is_dir() and _kind(path, directory=True):
                dest.mkdir()
                created.append((dest, None))
            else:
                data = _read(path)
                _write(dest, None, data)
                created.append((dest, data))
        with TemporaryDirectory() as tmp:
            restore_checkpoint(target, Path(tmp) / "verify")
    except Exception:
        from .fs_cleanup import remove_empty_directory
        for path, content in reversed(created):
            if content is None:
                remove_empty_directory(path)
            elif _read(path) == content:
                _remove(path, content)
        raise
    if not review["create"]:
        profile.add(str(target), "", replacing=None if keep_original else review["scope"])
    return target


def start_onboarding(profile, scope):
    from .onboarding_workspace import open_inventory_workspace
    source = profile.sources[scope]
    root = _root(Path(source["root"]))
    scan = inspect_project(root)
    if source["revision"] or not scan["complete"] or scan["paths"] or not _kind(root / ".git", directory=True):
        raise GraphError("Choose a local Git root without existing Context and with complete discovery.")
    return str(open_inventory_workspace(root).plan_path)
