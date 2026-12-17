from __future__ import annotations

from pathlib import Path

from .parser import ContextCanonError, find_repo_root


TRANSIENT_STORE_RULES = tuple(f"**/.context/{name}/" for name in (
    "candidates", "parent-candidates", "source-reviews", "parent-reviews", "migration-trash",
))
START = "# >>> ContextCanon candidate scratch (managed)"
END = "# <<< ContextCanon candidate scratch (managed)"


def ensure_candidate_gitignore(node_root: Path) -> Path:
    """Keep review scratch ignored without rewriting unrelated user bytes."""
    from .onboarding_git_policy import replace_block, _read_policy, _normal
    from .typed_workspace import _write
    path = find_repo_root(node_root.resolve()) / ".gitignore"
    before = _read_policy(_normal(path))
    _write(path, before, replace_block(before or b"", START, END, TRANSIENT_STORE_RULES))
    return path


def ensure_onboarding_store_gitignore(project: Path) -> Path:
    """Keep only reproducible handoff scratch ignored; active runs are durable."""
    from .onboarding_git_policy import SHARED_START, SHARED_END, SHARED_RULES, replace_block
    from .typed_workspace import _read, _write
    path = find_repo_root(project.resolve()) / ".gitignore"
    before = _read(path)
    _write(path, before, replace_block(before or b"", SHARED_START, SHARED_END, SHARED_RULES))
    return path
