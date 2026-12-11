"""Explicit small on-demand harness entry, not a copy of governing Rules."""
import json

from .adapter_ownership import ADAPTERS, legacy_owned, read_adapter
from .dependency_core import GraphError
from .typed_workspace import _write


def bootstrap_bytes(adapter, path):
    if adapter not in ADAPTERS:
        raise GraphError("Unsupported harness bootstrap")
    header = ("# ContextCanon Agent Entry Point\n\n"
              "> **GENERATED FILE — DO NOT EDIT.**\n"
              "> Managed by ContextCanon.\n" if adapter == "agents" else
              "# GENERATED FILE — DO NOT EDIT. Managed by ContextCanon.\n")
    # NODE is data, not shell source. Avoid embedding private absolute paths
    # or assuming the invoking harness's cwd or shell.
    return (header + "\n"
            "On-demand ContextCanon bootstrap (v1).\n\n"
            "Before answering, analyzing, or editing, obtain the effective Context for this Node.\n"
            "Run: `contextcanon context --repo ROOT --node NODE`\n"
            "Pass ROOT as the actual authorized project checkout root and NODE as this exact "
            "repository-relative path (JSON string, not shell source): "
            + json.dumps(path, ensure_ascii=False) + ".\n"
            "Apply all effective Rules; evaluate Topic conditions and read every matching Required target "
            "using the reader's --topic and --read commands. Reference Topics are informational.\n"
            "If the reader is unavailable, request an explicitly exported current portable Context "
            "(README.md, effective-context.md and matching Required targets). "
            "Do not substitute a stale or latest Context or invent missing Rules.\n"
            ).encode("utf-8")


def apply_bootstrap(workspace, current, adapter, *, check=False):
    """Only the configured adapter of one verified declared Node is eligible."""
    if adapter not in current["detail"]["node"]["adapters"]:
        raise GraphError("Harness adapter is not enabled in the selected Node authority")
    root = workspace._node(current["detail"]["path"])
    path = root / ADAPTERS[adapter]
    expected = bootstrap_bytes(adapter, current["detail"]["path"])
    raw = read_adapter(path)
    if raw is None:
        status = "missing"
    elif raw == expected:
        status = "current"
    elif raw.replace(b"\r\n", b"\n") == expected or legacy_owned(path.name, raw):
        status = "managed-drift"
    else:
        raise GraphError(f"{path}: unmanaged or different bootstrap; review and back up existing instructions")
    if not check and status != "current":
        _write(path, raw, expected)
        status = "installed"
    return {"status": status, "adapter": adapter,
            "path": path.relative_to(workspace.repo).as_posix()}
