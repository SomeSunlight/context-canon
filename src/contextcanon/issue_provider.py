"""Explicit read-only GitHub-compatible Issue adapter.

Use the already configured gh executable/host authentication; never accept or
forward tokens from a manifest. No default network calls, no provider writes.
A supplied JSON response is an imported observation, not proof of live origin.
"""
from dataclasses import asdict
import json
import subprocess
from datetime import datetime
from urllib.parse import urlsplit

from .snapshot_engine import ObjectRef
from .typed_nodes import TypedNodeError

MAX_RESPONSE = 2 * 1024 * 1024


def normalize(authority, data):
    from .work_records import provider, require, text
    provider(authority)
    require(isinstance(data, bytes) and len(data) <= MAX_RESPONSE, "Bounded provider response required")
    try:
        def unique(pairs):
            out = {}
            for key, value in pairs:
                require(key not in out, "Duplicate provider field")
                out[key] = value
            return out
        row = json.loads(data, object_pairs_hook=unique)
        require(isinstance(row, dict) and "pull_request" not in row, "Expected an Issue, not a PR")
        require(type(row.get("number")) is int and row["number"] == authority["number"],
                "Provider Issue number differs")
        url = urlsplit(row["html_url"])
        expected = "/" + authority["repository"] + "/issues/" + str(authority["number"])
        require(url.scheme in ("http", "https") and (authority["kind"] != "github" or url.scheme == "https")
                and url.netloc.casefold() == authority["host"]
                and url.path.casefold() == expected.casefold() and not url.query and not url.fragment,
                "Provider Issue URL differs from declared authority")
        text(row["title"], limit=1000)
        require(row["state"] in ("open", "closed"), "Unknown provider Issue state")
        updated = row["updated_at"]
        text(updated, limit=100)
        require(datetime.fromisoformat(updated.replace("Z", "+00:00")).tzinfo is not None,
                "Provider update timestamp must include offset")
        return {"provider":authority, "title":row["title"], "state":row["state"],
                "updated_at":updated, "evidence":asdict(ObjectRef.of(data))}
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        raise TypedNodeError("Invalid provider Issue response") from exc


def fetch(authority):
    from .work_records import provider
    provider(authority)
    endpoint = "repos/" + authority["repository"] + "/issues/" + str(authority["number"])
    # gh chooses its own already configured credentials for this exact host.
    # Do not expose child stderr, which may contain private host diagnostics.
    try:
        result = subprocess.run(["gh", "api", "--hostname", authority["host"],
                                 "--method", "GET", endpoint],
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, timeout=30, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise TypedNodeError("Provider observation unavailable; check gh installation/authentication and configured host") from exc
    if result.returncode:
        raise TypedNodeError("Provider observation unavailable; check exact host, repository and access")
    return normalize(authority, result.stdout), result.stdout
