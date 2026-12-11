from __future__ import annotations

from pathlib import Path

from .parser import ContextCanonError, find_repo_root


TRANSIENT_STORE_RULES = tuple(f"**/.context/{name}/" for name in (
    "candidates", "parent-candidates", "source-reviews", "parent-reviews", "migration-trash",
))
START = "# >>> ContextCanon candidate scratch (managed)"
END = "# <<< ContextCanon candidate scratch (managed)"


def ensure_candidate_gitignore(node_root: Path) -> Path:
    """Keep local review scratch out of normal staging, also for existing Nodes."""
    path = find_repo_root(node_root.resolve()) / ".gitignore"
    try:
        before = path.read_text(encoding="utf-8") if path.exists() else ""
    except UnicodeDecodeError as exc:
        raise ContextCanonError(f"Project .gitignore is not valid UTF-8: {path}") from exc
    block = "\n".join((START, *TRANSIENT_STORE_RULES, END))
    start, end = before.find(START), before.find(END)
    if (start >= 0) != (end >= 0) or (start >= 0 and end < start):
        raise ContextCanonError(f"Incomplete ContextCanon candidate scratch ignore block: {path}")
    if start >= 0:
        after = before[:start] + block + before[end + len(END):]
    else:
        after = before.rstrip("\n") + ("\n\n" if before.strip() else "") + block + "\n"
    if after != before:
        path.write_text(after, encoding="utf-8")
    return path


def ensure_onboarding_store_gitignore(project: Path) -> Path:
    """Keep only reproducible handoff scratch ignored; active runs are durable."""
    from .onboarding_git_policy import SHARED_START, SHARED_END, SHARED_RULES, replace_block
    from .typed_workspace import _read, _write
    path = find_repo_root(project.resolve()) / ".gitignore"
    before = _read(path)
    _write(path, before, replace_block(before or b"", SHARED_START, SHARED_END, SHARED_RULES))
    return path
