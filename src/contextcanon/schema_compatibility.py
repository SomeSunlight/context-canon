"""Actionable diagnostics for existing versioned schema families."""
import re


def require_schema(data, supported, error):
    schema = data.get("schema") if isinstance(data, dict) else None
    if schema in supported:
        return
    family, _, version = supported[-1].rpartition("/")
    match = re.fullmatch(re.escape(family) + r"/v([1-9][0-9]*)", schema) if isinstance(schema, str) else None
    if match and (len(match[1]), match[1]) > (len(version[1:]), version[1:]):
        reason = "This project uses a newer data format. Please update ContextCanon to open it."
    elif schema is None:
        reason = "Missing schema. Restore the original project data."
    elif not isinstance(schema, str) or not re.fullmatch(r"[\w/-]+/v(?:0|[1-9][0-9]*)", schema):
        reason = "Malformed schema. Check the project data."
    else:
        reason = "Unknown or unsupported schema. Verify the project files."
    raise error(f"{reason} Found {schema!r}. Supported {', '.join(supported)}")
