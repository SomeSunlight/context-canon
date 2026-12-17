"""Exact known generated adapter templates and conservative ownership checks."""
from pathlib import Path
import stat

from .parser import ContextCanonError

ADAPTERS = {"agents": "AGENTS.md", "goose": ".goosehints"}


def legacy_adapter_text(adapter, has_state):
    if adapter == "agents":
        state_line = " Read [STATE.md](STATE.md) when current project state or planning matters." if has_state else ""
        return (
            "# ContextCanon Agent Entry Point\n\n"
            "> **GENERATED FILE — DO NOT EDIT.**\n"
            "> Managed by ContextCanon.\n\n"
            "Read and follow [CONTEXT.md](CONTEXT.md) before answering, analyzing, or editing files. "
            "It defines the applicable Rules and Topic-loading instructions."
            f"{state_line}\n"
        )
    if adapter == "goose":
        state_line = " Read STATE.md when current project state or planning matters." if has_state else ""
        return (
            "# GENERATED FILE — DO NOT EDIT. Managed by ContextCanon.\n\n"
            "Read and follow CONTEXT.md before answering, analyzing, or editing files. "
            "It defines the applicable Rules and Topic-loading instructions."
            f"{state_line}\n"
        )
    raise ContextCanonError("Unsupported adapter: " + str(adapter))


def read_adapter(path: Path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if (not stat.S_ISREG(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400
            or info.st_size > 128 * 1024):
        raise ContextCanonError(f"{path}: unmanaged or redirected harness adapter; review and back up before replacement")
    return path.read_bytes()


def legacy_owned(name, raw):
    adapter = next((key for key, filename in ADAPTERS.items() if filename == name), None)
    if adapter is None or raw is None:
        return False
    # Ordinary Git autocrlf does not turn a known generated template into
    # an unmanaged file. Exact output bytes still determine drift.
    normalized = raw.replace(b"\r\n", b"\n")
    return any(normalized == legacy_adapter_text(adapter, state).encode("utf-8")
               for state in (False, True))


def require_legacy_owner(path, expected):
    raw = read_adapter(path)
    if raw is not None and raw != expected and not legacy_owned(path.name, raw):
        raise ContextCanonError(f"{path}: unmanaged harness adapter or different managed mode; "
                                "review, preserve and back up the existing file before enabling this adapter")
    return raw
