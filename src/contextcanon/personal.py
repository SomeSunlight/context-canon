"""Personal inspection profile. No project write, adoption or processing grants."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

import yaml

from .dependency_core import Availability, Coverage, GraphError
from .durable_workspace import DIRECTORY, INDEX, LEGACY_SCHEMA, SCHEMA, restore_checkpoint
from .graph_cli import _mapping
from .library_cli import discover
from .parser import ContextCanonError
from .snapshot_engine import LocalObjectStore
from .typed_nodes import NODE_FILE, SCHEMA as NODE_SCHEMA, NodeAuthority, _StrictLoader
from .typed_workspace import TypedWorkspace, _root, _read, _write, _kind


def require_schema(data, supported):
    schema = data.get("schema") if isinstance(data, dict) else None
    if schema in supported:
        return
    family, _, _ = supported[-1].rpartition("/")
    match = re.fullmatch(re.escape(family) + r"/v([1-9][0-9]{0,8})", str(schema))
    if match and int(match[1]) > int(supported[-1].split("/v")[-1]):
        reason = "This project uses a newer data format. Please update ContextCanon to open it."
    else:
        reason = "Missing or unknown schema. Verify the project files."
    raise GraphError(f"{reason} Found {schema!r}. Supported {', '.join(supported)}")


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
            try:
                require_schema(yaml.load(raw, Loader=_StrictLoader), (NODE_SCHEMA,))
            except yaml.YAMLError as exc:
                raise GraphError("Malformed Node YAML") from exc
            NodeAuthority.decode(raw)
            typed.append(path)
    for part in (root / ".context", root / DIRECTORY):
        if not _kind(part, directory=True):
            break
    else:
        index = _read(root / DIRECTORY / INDEX)
        if index is not None:
            require_schema(json.loads(index, object_pairs_hook=_mapping), (LEGACY_SCHEMA, SCHEMA))
            if not typed:
                raise GraphError("Checkpoint exists but Node YAML is missing")
        elif typed:
            raise GraphError("Missing checkpoint. Restore project evidence before opening.")
    if typed and len(typed) != len(paths):
        raise GraphError("Inconsistent Node authorities. Verify the checkout.")
    return {**scan, "paths": paths, "mode": "YAML" if typed else
            "Markdown · read only" if paths else "Onboarding required"}


def git(root, *args):
    try:
        return subprocess.run(["git", "-C", str(root), "-c", "protocol.allow=never",
                               "-c", "protocol.https.allow=always", "-c", "http.followRedirects=false",
                               *args], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
                              check=True, timeout=120).stdout.strip().decode()
    except (subprocess.SubprocessError, OSError) as exc:
        raise GraphError("Git operation failed. Check access, revision and local cache.") from exc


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
    git(cache, "-c", "core.autocrlf=false", "-c", "core.hooksPath=" + str(cache / ".git/no-hooks"),
        "checkout", "--detach", sha)
    return sha


def mirror(source, target):
    """Bound the private conversion copy and refuse redirected or special files."""
    target.mkdir()
    (target / ".git").mkdir()
    count = size = 0
    def fail(error):
        raise error
    for directory, dirs, files in os.walk(source, onerror=fail):
        parent = Path(directory)
        dest = target / parent.relative_to(source)
        if ".git" in dirs:
            if parent != source:
                raise GraphError("Open nested repositories separately")
            dirs.remove(".git")
        count += len(files) + len(dirs)
        if count > 20000:
            raise GraphError("Inspection exceeds 20000 entries")
        for name in dirs:
            _kind(parent / name, directory=True)
            (dest / name).mkdir()
        for name in files:
            if name == ".git":
                continue
            path = parent / name
            _kind(path)
            size += path.stat().st_size
            if size > 256 * 1024**2:
                raise GraphError("Inspection exceeds 256 MiB")
            (dest / name).write_bytes(_read(path))


class Profile:
    def __init__(self, home):
        home.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.home = _root(home)
        self.file = self.home / "sources.json"
        self.before = _read(self.file)
        self.sources = json.loads(self.before or b"{}", object_pairs_hook=_mapping)
        self.runtime = TemporaryDirectory(prefix="cc-view-")
        self.info = {}

    def add(self, location, ref):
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
            if self.home.is_relative_to(root) or Path(self.runtime.name).is_relative_to(root):
                raise GraphError("Choose a project outside the personal profile.")
            location, sha = str(root), None
        scope = location.rstrip("/").split("/")[-1].removesuffix(".git") if remote else root.name
        scope += " · " + (sha or hashlib.sha256(location.encode()).hexdigest())[:12]
        if scope in self.sources:
            raise GraphError("Project already registered or name conflicts")
        updated = {**self.sources, scope: dict(location=location, root=str(root), revision=sha)}
        content = json.dumps(updated, indent=2).encode()
        _write(self.file, self.before, content)
        self.sources, self.before = updated, content

    def load(self):
        workspaces, missing = {}, []
        for i, (scope, source) in enumerate(self.sources.items()):
            self.info[scope] = dict(source)
            try:
                repo = _root(Path(source["root"]))
                if source["revision"]:
                    if (git(repo, "rev-parse", "HEAD") != source["revision"]
                            or git(repo, "status", "--porcelain", "--ignored", "--untracked-files=all")):
                        raise GraphError("Cached checkout differs from pinned revision")
                scan = inspect_project(repo)
                self.info[scope]["mode"] = scan["mode"]
                if not scan["complete"]:
                    raise GraphError(f"Incomplete discovery: {scan['gaps'][0]}")
                if not scan["paths"]:
                    raise GraphError("No Context found. Run contextcanon onboard --help for Markdown onboarding.")
                base = Path(self.runtime.name) / str(i)
                base.mkdir()
                if scan["mode"] == "YAML":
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
