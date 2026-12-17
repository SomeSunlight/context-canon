"""Package-relative URI resolution, without filesystem or network access."""
from __future__ import annotations

import re
from urllib.parse import unquote, urlsplit


def package_target(source: str, href: str):
    """Return (status, path, fragment). Decode once, never escape package root.

    A fragment is preserved as evidence, not interpreted as a file path.
    External, absolute, query-bearing and malformed links stay inert.
    """
    if not isinstance(href, str) or not href or len(href) > 8192:
        return "unsupported", None, None
    if any(ord(c) < 32 or ord(c) == 127 for c in href) or href != href.strip():
        return "unsupported", None, None
    try:
        url = urlsplit(href)
        if url.scheme or url.netloc or href.startswith(("/", "\\")):
            return "external-or-absolute", None, None
        if url.query or "?" in href.split("#", 1)[0]:
            return "unsupported", None, None
        if re.search(r"%(?![0-9a-fA-F]{2})", url.path + url.fragment):
            return "unsupported", None, None
        path = unquote(url.path, errors="strict")
        fragment = unquote(url.fragment, errors="strict") or None
    except (ValueError, UnicodeError):
        return "unsupported", None, None
    if (path.startswith("/") or "\\" in path or ":" in path
            or any(ord(c) < 32 or ord(c) == 127 for c in path+(fragment or ""))):
        return "unsupported", None, None
    if not path:
        return ("fragment-only" if fragment else "unsupported"), None, fragment
    if path.endswith("/"):
        return "unsupported", None, fragment
    parts = source.split("/")[:-1]
    for part in path.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            if not parts:
                return "outside-package", None, fragment
            parts.pop()
        else:
            parts.append(part)
    if not parts:
        return "unsupported", None, fragment
    return "resolved-path", "/".join(parts), fragment
