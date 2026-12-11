"""Create-only, portable static consumption of one exact observed Context.

The entry index is navigation, never authority. Keep the default brief and
legacy package files byte-exact. No traversal of unobserved repository files.
"""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
from pathlib import Path, PurePosixPath, PureWindowsPath
import posixpath
from urllib.parse import quote

from .dependency_core import GraphError
from .snapshot_engine import ObjectRef, _logical_path
from .typed_workspace import _kind, _write, _remove

SCHEMA = "contextcanon/static-export/v1"
MANIFEST = "export-manifest.json"
PENDING = ".export-pending"
MAX_FILES = 100000
MAX_BYTES = 1024 * 1024 * 1024
MAX_CONTEXTS = 1000


def _id(address):
    return hashlib.sha256(address.encode("utf-8")).hexdigest()


def _label(value):
    # User-authored labels must not become a Markdown link destination.
    return str(value).replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]").replace("\r", " ").replace("\n", " ")


def _link(source, target, label):
    relative = posixpath.relpath(target, posixpath.dirname(source) or ".")
    return "[" + _label(label) + "](" + quote(relative, safe="/") + ")"


def _safe_path(path):
    _logical_path(path)
    for part in path.split("/"):
        if (part.casefold() == ".git" or part.endswith((" ", "."))
                or PureWindowsPath(part).is_reserved()
                or any(c in '<>:"|?*' or ord(c) < 32 for c in part)):
            raise GraphError("Nonportable static export path: " + path)
    return path


def export_files(app, address):
    """Render a bounded snapshot of effective and explicitly navigable Contexts."""
    all_loaded = app.all_loaded()
    app.current_context(address)
    files, aliases, directories = {}, {}, {}
    total = 0
    queue, seen = [address], set()
    packages, unavailable = {}, []

    def add(path, content):
        nonlocal total
        path = _safe_path(path)
        if path in files:
            if files[path] != content:
                raise GraphError("Conflicting static export file: " + path)
            return
        parts = path.split("/")
        for i in range(1, len(parts)):
            parent = "/".join(parts[:i])
            key = parent.casefold()
            if key in aliases or directories.setdefault(key, parent) != parent:
                raise GraphError("Aliased static export directory: " + parent)
        key = path.casefold()
        if key in aliases or key in directories:
            raise GraphError("Aliased static export path: " + path)
        aliases[key] = path
        total += len(content)
        if len(files) >= MAX_FILES or total > MAX_BYTES:
            raise GraphError("Static export exceeds MVR bounds")
        files[path] = content

    def entry(current):
        return "README.md" if current == address else "contexts/" + _id(current) + "/README.md"

    def package(carrier):
        if carrier not in packages:
            observed = app.observed_package_files(all_loaded, carrier)
            root = "packages/" + _id(carrier)
            packages[carrier] = root if "CONTEXT.md" in observed else None
            for path, raw in observed.items():
                add(root + "/" + path, raw)
        return packages[carrier]

    def target_path(target):
        if target["availability"] != "known":
            return None
        occurrence = target["address"]
        if target["kind"] == "context" and target["role"] == "current":
            if occurrence not in seen and occurrence not in queue:
                queue.append(occurrence)
            return entry(occurrence)
        document = app.document(all_loaded, occurrence)["document"]
        if document["status"] != "available" or document["carrier"] is None:
            return None
        root = package(document["carrier"])
        if root is None:
            return None
        target = root + "/" + document["package_path"]
        if target not in files or files[target] != app.document_bytes(all_loaded, occurrence):
            raise GraphError("Static target differs from exact observed package")
        return target

    while queue:
        current = queue.pop(0)
        if current in seen:
            continue
        if len(seen) >= MAX_CONTEXTS:
            raise GraphError("Static export Context navigation exceeds MVR bound")
        seen.add(current)
        scope = app.current_context(current)
        result = app.effective_context(scope, current)
        selected = result["node"]
        effective = result["effective"]
        index = entry(current)
        brief = posixpath.join(posixpath.dirname(index), "effective-context.md")
        add(brief, app.context_preview_bytes(scope, current))
        lines = ["# " + _label(selected["label"]) + " — offline Context snapshot", "",
                 "Read-only snapshot of an exact observation, not an editable or live authority.",
                 "Start with " + _link(index, brief, "the Effective Context (exact default agent output)") + ".",
                 "Apply its effective Rules; evaluate Topic conditions and read all matching Required targets below.",
                 "Reference Topics are informational. An unresolved target must not be replaced by the latest version.",
                 "Observed revision: " + selected["revision"], ""]
        root = package(current)
        if root is None:
            raise GraphError("Current Context package bytes unavailable")
        lines.extend(["Historical-format byte comparison / compatibility view: "
                      + _link(index, root + "/CONTEXT.md", "exact legacy Context package"), "",
                      "## Accepted imports — exact retained carriers", ""])
        for item in effective["imports"]:
            carrier = item["target"]
            role = "Parent (normative)" if item["edge"]["kind"] == "parent" else "Reference (informational)"
            root = package(carrier["address"])
            label = _label(carrier["label"]) + " — " + role + " — revision " + str(carrier["revision"])
            if root:
                lines.append("- " + label + ": " + _link(index, root + "/CONTEXT.md", "exact accepted package"))
            else:
                lines.append("- " + label + ": unavailable")
                unavailable.append({"context": current, "target": carrier["address"], "intent": "import"})
        lines.extend(["", "## Topics", ""])
        topics = [(t, "Effective") for t in effective["topics"]]
        topics += [(t, "Informational Reference") for ref in effective["references"] for t in ref["topics"]]
        for topic, role in topics:
            detail = topic["detail"]
            lines.extend(["### " + _label(detail["title"]) + " — " + role,
                          "", detail["condition"], ""])
            for link in topic["targets"]:
                target = link["target"]
                intent = "Required" if link["edge"]["kind"] == "requires" else "Optional"
                destination = target_path(target)
                if destination is None:
                    lines.append("- " + intent + ": " + _label(target["label"]) + " — exact target unavailable")
                    unavailable.append({"context": current, "topic": topic["node"]["address"],
                                        "target": target["address"], "intent": intent.lower()})
                else:
                    lines.append("- " + intent + ": " + _link(index, destination, target["label"]))
                if link["declaration"].get("why"):
                    lines.append("  Why: " + link["declaration"]["why"])
            lines.append("")
        lines.extend(["", "This snapshot is not refreshed automatically.",
                      "Use ContextCanon for current validation and authoring."])
        add(index, ("\n".join(lines).rstrip() + "\n").encode("utf-8"))

    report = {"schema": SCHEMA, "entry": "README.md", "context": address,
              "status": "exported-incomplete" if any(u["intent"] != "optional" for u in unavailable) else "exported",
              "contexts": sorted(seen), "unavailable": unavailable,
              "files": {path: asdict(ObjectRef.of(raw)) for path, raw in sorted(files.items())}}
    add(MANIFEST, (json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8"))
    return files, report


def publish_export(workspace, destination, files, *, in_project=False):
    """Exclusive directory creation; completion marker last, never overwrite.

    On interruption retain the visibly incomplete output rather than deleting
    an unknown externally modified directory. The caller selects a new path
    for retry. No filesystem permission or hostile-writer security claim.
    """
    destination = Path(destination).absolute()
    # Reject redirected ancestors rather than follow a symlink/junction to an
    # unrelated project or to the private runtime.
    for parent in reversed(destination.parents):
        if not _kind(parent, directory=True):
            raise GraphError("Static export parent directory must already exist")
    destination = destination.parent.resolve(strict=True) / destination.name
    if destination.is_relative_to(workspace.control) or destination.is_relative_to(workspace.store.root):
        raise GraphError("Static export cannot write into private runtime storage")
    if destination.is_relative_to(workspace.repo):
        if not in_project:
            raise GraphError("In-project static export requires --in-project-export")
        rel = destination.relative_to(workspace.repo)
        if any(p.casefold() in {".git", ".context", "context", ".contextcanon-handoff"} for p in rel.parts):
            raise GraphError("Static export cannot enter control or generated package directories")
    elif in_project:
        raise GraphError("--in-project-export requires a destination in the selected repository")
    if MANIFEST not in files or PENDING in files:
        raise GraphError("Invalid static export completion manifest")
    # Validate the planned output paths before creating anything.
    for path in files:
        _safe_path(path)
    destination.mkdir(exist_ok=False)
    marker = b"Static export incomplete. Do not consume as a complete snapshot.\n"
    _write(destination / PENDING, None, marker)
    for name, raw in sorted(files.items()):
        if name == MANIFEST:
            continue
        target = destination
        for part in PurePosixPath(name).parts[:-1]:
            target /= part
            if not _kind(target, directory=True):
                target.mkdir()
        _write(target / PurePosixPath(name).name, None, raw)
    _write(destination / MANIFEST, None, files[MANIFEST])
    _remove(destination / PENDING, marker)
