"""Explicit in-place Git visibility and byte-preservation policy (#117/#112).

No stage, commit, renormalization or Git history operation. Existing user
patterns outside the managed blocks remain byte-for-byte unchanged. Git
visibility is not a backup; external workspaces and user overrides remain
outside the promised Git recovery boundary.
"""
from __future__ import annotations

from dataclasses import asdict
import json
from pathlib import Path
import re

from .parser import ContextCanonError, find_repo_root
from .snapshot_engine import ObjectRef
from .typed_workspace import _kind, _read, _write
from .gitignore import START as CANDIDATE_START, END as CANDIDATE_END, TRANSIENT_STORE_RULES

LOCAL_START = "# >>> ContextCanon onboarding (managed)"
LOCAL_END = "# <<< ContextCanon onboarding (managed)"
SHARED_START = "# >>> ContextCanon shared onboarding scratch (managed)"
SHARED_END = "# <<< ContextCanon shared onboarding scratch (managed)"
ATTR_START = "# >>> ContextCanon exact onboarding bytes (managed)"
ATTR_END = "# <<< ContextCanon exact onboarding bytes (managed)"
SHARED_RULES = (
    "**/.context/handoffs/",
    "**/contextcanon-onboarding/handoffs/",
    "**/contextcanon-onboarding-*/handoffs/",
)
ATTR_RULES = (
    "**/.context/handoffs/*/.owner.json",
    "**/.context/handoffs/*/.contextcanon-handoff/manifest.json",
    "**/.context/handoffs/*/.contextcanon-handoff/RESULT.json",
    "**/.context/onboarding/**",
    "**/.context/onboarding-migrations/**",
    "**/.context/closed/**",
    "**/.context/versions/**",
    "**/.context/sources/**",
    "**/.context/package.json",
    "**/.context/resource-origins.json",
    "**/.context/context.yaml",
    "**/CONTEXT.node.yaml",
    "**/CONTEXT.src.md",
    "**/CONTEXT.md",
    "**/CONTEXT/**",
    "**/contextcanon-onboarding/**",
    "**/contextcanon-onboarding-*/**",
)
ATTR_SUFFIX = " -text -eol -filter -ident -working-tree-encoding"
WORKSPACE_MARKER = '<!-- contextcanon:onboarding-workspace schema="contextcanon/onboarding-workspace/v0" -->'
MAX_POLICY = 1024 * 1024


def _read_policy(path):
    raw = _read(path)
    if raw is not None:
        if len(raw) > MAX_POLICY:
            raise ContextCanonError("Git policy exceeds size bound: " + str(path))
        try:
            raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ContextCanonError("Git policy is not UTF-8: " + str(path)) from exc
    return raw


def _bounds(raw, start, end):
    """Recognize complete unique marker lines, not substrings of user prose."""
    def matches(value):
        return list(re.finditer(rb"(?m)^" + re.escape(value.encode()) + rb"(?=\r?$)", raw))
    first, last = matches(start), matches(end)
    if not first and not last:
        return None
    if len(first) != 1 or len(last) != 1 or first[0].start() >= last[0].start():
        raise ContextCanonError("Incomplete or duplicate managed Git policy block: " + start)
    return first[0].start(), last[0].end()


def _body(raw, start, end):
    bounds = _bounds(raw, start, end)
    return [] if bounds is None else raw[bounds[0]:bounds[1]].decode("utf-8").splitlines()[1:-1]


def replace_block(raw, start, end, rules):
    bounds = _bounds(raw, start, end)
    # Preserve external bytes, including mixed line endings and final whitespace.
    newline = b"\r\n" if b"\r\n" in raw else b"\n"
    block = newline.join(line.encode("utf-8") for line in (start, *rules, end))
    if bounds is not None:
        return raw[:bounds[0]] + block + raw[bounds[1]:]
    separator = b"" if not raw or raw.endswith(b"\n") else newline
    return raw + separator + block + newline


def _normal(path):
    path = Path(path).absolute()
    for parent in reversed(path.parents):
        if not _kind(parent, directory=True):
            raise ContextCanonError("Missing Git policy parent: " + str(parent))
    return path


def _workspace_rel(repo, workspace):
    # An explicitly external workspace cannot be made Git-restorable here.
    workspace = Path(workspace).absolute()
    if workspace.exists() or workspace.is_symlink():
        _normal(workspace)
        _kind(workspace, directory=True)
        raw = _read(workspace / "README.md")
        if raw is None or WORKSPACE_MARKER.encode() not in raw:
            raise ContextCanonError("Refusing to take over existing directory without ContextCanon onboarding marker: " + str(workspace))
    if not workspace.is_relative_to(repo):
        return None
    path = workspace.relative_to(repo).as_posix()
    if (path == "." or any(part in {".git", ".context", ".", ".."} for part in path.split("/"))
            or any(ch in path for ch in '*?[]\\"\r\n\t') or path.endswith(" ")):
        raise ContextCanonError("Unsupported onboarding workspace path for exact Git patterns: " + path)
    return path


def _custom_rules(raw, start, end):
    # Recover only the old tool-owned literal custom workspace exclusions.
    # They become scratch-only rules, not whole-workspace exclusions.
    result = set()
    for line in _body(raw, start, end):
        if (line.startswith("/") and line.endswith("/") and not line.startswith("/.context/")
                and "*" not in line and not any(ch in line for ch in '?[]\\"\r\n\t')):
            result.add(line if line.endswith("/handoffs/") else line + "handoffs/")
    return result


def _handoff_rules(roots):
    # Git cannot reinclude a file below an excluded directory. Traverse only
    # the task root and its control directory; copied Evidence and ZIPs stay out.
    for root in sorted(roots):
        yield root
        yield "!" + root
        yield root + "**"
        yield "!" + root + "*/"
        if root == "**/.context/handoffs/":
            yield "!" + root + "*/.owner.json"
        control = "!" + root + "*/.contextcanon-handoff/"
        yield control
        yield control + "manifest.json"
        yield control + "RESULT.json"


def _attr_pattern(path):
    return json.dumps("/" + path + "/**", ensure_ascii=False)


def plan(project, workspace):
    from .onboarding import resolve_onboarding_scope
    scope = resolve_onboarding_scope(Path(project))
    repo, project = scope.repository_root, scope.project_root
    # Verify lexical existing ancestors before resolving Windows short-path
    # aliases (e.g. RUNNER~1). A new workspace may have missing ancestors.
    workspace = Path(workspace).absolute()
    for parent in reversed(workspace.parents):
        if parent.exists() or parent.is_symlink():
            _kind(parent, directory=True)
    if workspace.exists() or workspace.is_symlink():
        _kind(workspace, directory=True)
    workspace = workspace.resolve()
    workspace_rel = _workspace_rel(repo, workspace)
    targets = {repo / ".gitignore", project / ".gitignore", repo / ".gitattributes"}
    before = {path: _read_policy(_normal(path)) for path in targets}
    desired = {}
    for path in sorted(targets - {repo / ".gitattributes"}):
        raw = before[path] or b""
        if path.parent == repo:
            raw = replace_block(raw, CANDIDATE_START, CANDIDATE_END, TRANSIENT_STORE_RULES)
            raw = replace_block(raw, SHARED_START, SHARED_END, _handoff_rules(SHARED_RULES))
        if path.parent == project or _bounds(raw, LOCAL_START, LOCAL_END) is not None:
            custom = _custom_rules(raw, LOCAL_START, LOCAL_END)
            if workspace_rel is not None and Path(workspace).absolute().is_relative_to(path.parent):
                relative = Path(workspace).absolute().relative_to(path.parent).as_posix()
                custom.add("/" + relative + "/handoffs/")
            raw = replace_block(raw, LOCAL_START, LOCAL_END,
                                ("# Active onboarding records are Git-visible; only task copies are scratch.",
                                 *_handoff_rules(custom)))
        # The root also needs a custom legacy task-copy exclusion when a
        # subtree uses a custom workspace outside that subtree.
        if path.parent == repo and workspace_rel is not None and project != repo:
            local = _custom_rules(raw, LOCAL_START, LOCAL_END)
            local.add("/" + workspace_rel + "/handoffs/")
            raw = replace_block(raw, LOCAL_START, LOCAL_END,
                                ("# Active onboarding records are Git-visible; only task copies are scratch.",
                                 *_handoff_rules(local)))
        desired[path] = raw
    attrs = repo / ".gitattributes"
    raw = before[attrs] or b""
    custom = set()
    for line in _body(raw, ATTR_START, ATTR_END):
        if line.startswith('"/') and line.endswith(ATTR_SUFFIX):
            try:
                value = json.loads(line[:-len(ATTR_SUFFIX)])
            except ValueError as exc:
                raise ContextCanonError("Invalid managed custom workspace attribute") from exc
            if not isinstance(value, str) or not value.endswith("/**"):
                raise ContextCanonError("Invalid managed custom workspace attribute")
            custom.add(line)
    if workspace_rel is not None:
        custom.add(_attr_pattern(workspace_rel) + ATTR_SUFFIX)
    # Upgrade known old root/nested custom workspace patterns as well.
    for path in desired:
        for pattern in _custom_rules(desired[path], LOCAL_START, LOCAL_END):
            relative = pattern[1:-len("/handoffs/")]
            full = (path.parent / relative).relative_to(repo).as_posix()
            custom.add(_attr_pattern(full) + ATTR_SUFFIX)
    desired[attrs] = replace_block(raw, ATTR_START, ATTR_END,
                                   (*(pattern + ATTR_SUFFIX for pattern in ATTR_RULES), *sorted(custom)))
    changes = [{"path": path.relative_to(repo).as_posix(),
                "before": None if before[path] is None else asdict(ObjectRef.of(before[path])),
                "after": asdict(ObjectRef.of(desired[path])),
                "changed": before[path] != desired[path]} for path in sorted(desired)]
    report = {"schema": "contextcanon/onboarding-git-policy/v1",
              "project": project.relative_to(repo).as_posix(),
              "workspace": workspace_rel, "workspace_in_repository": workspace_rel is not None,
              "files": changes,
              "limits": ["Git visibility does not commit or restore missing historical files.",
                         "Review Evidence and human records before staging; do not commit private data.",
                         "User and nested Git ignore/attribute overrides may still exclude or transform bytes.",
                         "Review Git-visible raw handoff results before committing; validation and acceptance remain explicit."]}
    report["revision"] = ObjectRef.of(json.dumps(report, sort_keys=True, ensure_ascii=False).encode()).sha256
    return report, before, desired


def update_policy(project, workspace, *, apply=False, expected=None):
    report, before, desired = plan(project, workspace)
    if not apply:
        return report
    if expected != report["revision"]:
        raise ContextCanonError("Stale Git policy preview; inspect current policy and retry")
    if any(_read_policy(path) != raw for path, raw in before.items()):
        raise ContextCanonError("Git policy changed after preview")
    # Two/three independent atomic files. A partial update is detectable by a
    # fresh preview and can be retried. No Git staging or rollback of user edits.
    for path, raw in sorted(desired.items()):
        _write(path, before[path], raw)
    return {**report, "status": "applied"}


def ensure_policy(project, workspace):
    report, before, desired = plan(project, workspace)
    for path, raw in sorted(desired.items()):
        _write(path, before[path], raw)
    return Path(project).resolve() / ".gitignore"
