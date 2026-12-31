"""Explicit reusable processing configuration, independent of view and write grants.

A config is an entry to already explicit workspace and monitor-route files,
not discovery or a new authority. Paths are relative to that config's location.
No implicit network, remote lookup, credentials or runtime creation.
"""
import json
from pathlib import Path

from .dependency_core import GraphError
from .graph_cli import _mapping
from .typed_workspace import _kind

SCHEMA = "contextcanon/processing-config/v1"
MAX_CONFIG = 64 * 1024


def processing_paths(*, manifest=None, routes=None, config=None):
    if config is None:
        if manifest is None:
            raise GraphError("Explicit processing manifest or config required")
        return manifest, routes
    if manifest is not None or routes is not None:
        raise GraphError("Processing config cannot be combined with manifest or route overrides")
    path = Path(config)
    if not _kind(path) or path.stat().st_size > MAX_CONFIG:
        raise GraphError("Missing or excessive processing config")
    path = path.resolve(strict=True)
    value = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_mapping)
    if (not isinstance(value, dict) or set(value) != {"schema", "manifest", "routes"}
            or value["schema"] != SCHEMA):
        raise GraphError("Invalid processing config fields")

    def local(raw):
        if (not isinstance(raw, str) or not raw.strip() or "\x00" in raw
                or "://" in raw):
            raise GraphError("Processing config requires explicit local paths")
        return path.parent / raw

    return local(value["manifest"]), None if value["routes"] is None else local(value["routes"])
