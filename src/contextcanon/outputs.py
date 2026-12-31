from __future__ import annotations

from .fs_cleanup import remove_empty_directory
from .path_budget import preflight_paths
from .model import CompiledNode
from .package import PACKAGE_MANIFEST_PATH
from .resource_layout import ORIGINS_PATH
from .render import render_node_readme
from .parser import ContextCanonError
from .source_help import GUIDE_MARKER, GUIDE_NAME, guide_text
from .adapter_ownership import require_legacy_owner


def expected_outputs(compiled: CompiledNode) -> dict[str, bytes]:
    guide = compiled.parsed.root / GUIDE_NAME
    if guide.exists() or guide.is_symlink():
        try:
            owned = not guide.is_symlink() and guide.is_file() and guide.read_text(encoding="utf-8").startswith(GUIDE_MARKER + "\n")
        except (OSError, UnicodeDecodeError):
            owned = False
        if not owned:
            raise ContextCanonError(f"{guide}: source format guide destination is not ContextCanon-owned; rename this file before building")
    outputs: dict[str, bytes] = {
        GUIDE_NAME: guide_text().encode("utf-8"),
        "CONTEXT.md": compiled.official_markdown.encode("utf-8"),
        ".context/context.yaml": compiled.machine_yaml.encode("utf-8"),
        PACKAGE_MANIFEST_PATH: compiled.package_manifest.encode("utf-8"),
    }
    outputs.update({path: content for path, content in compiled.resources.items()})
    for path, text in compiled.adapters.items():
        content = text.encode("utf-8")
        require_legacy_owner(compiled.parsed.root / path, content)
        outputs[path] = content
    readme = compiled.parsed.root / "README.md"
    manage_readme = not readme.exists()
    if readme.is_file() and not readme.is_symlink():
        try:
            manage_readme = readme.read_text(encoding="utf-8").startswith("<!-- contextcanon:generated-node-readme -->\n")
        except (OSError, UnicodeDecodeError):
            manage_readme = False
    if manage_readme:
        outputs["README.md"] = render_node_readme(compiled).encode("utf-8")
    return outputs


def write_outputs(compiled: CompiledNode) -> list[str]:
    outputs = expected_outputs(compiled)
    root = compiled.parsed.root
    preflight_paths(root, outputs, action="Official Context output publication")
    changed: list[str] = []

    context_dir = root / "CONTEXT"
    expected_context_paths = {path for path in outputs if path.startswith("CONTEXT/")}
    if context_dir.exists():
        actual_context_paths = {
            path.relative_to(root).as_posix()
            for path in context_dir.rglob("*")
            if path.is_file()
        }
        for extra in sorted(actual_context_paths - expected_context_paths):
            (root / extra).unlink()
            changed.append(f"removed {extra}")
        for directory in sorted(
            (path for path in context_dir.rglob("*") if path.is_dir()),
            key=lambda path: len(path.parts),
            reverse=True,
        ):
            remove_empty_directory(directory)
        if not expected_context_paths:
            if remove_empty_directory(context_dir):
                changed.append("removed CONTEXT/")

    if ORIGINS_PATH not in outputs and (root / ORIGINS_PATH).is_file():
        (root / ORIGINS_PATH).unlink()
        changed.append(f"removed {ORIGINS_PATH}")

    for rel, content in outputs.items():
        destination = root / rel
        destination.parent.mkdir(parents=True, exist_ok=True)
        if rel in compiled.adapters:
            # Revalidate ownership at the write boundary as well as preflight.
            from .typed_workspace import _write
            old = require_legacy_owner(destination, content)
            if old != content:
                _write(destination, old, content)
                changed.append(rel)
        else:
            old = destination.read_bytes() if destination.is_file() else None
            if old != content:
                destination.write_bytes(content)
                changed.append(rel)
    return changed


def check_outputs(compiled: CompiledNode) -> list[str]:
    outputs = expected_outputs(compiled)
    root = compiled.parsed.root
    drift: list[str] = []

    for relation, authored, packages in (
        ("Source", compiled.parsed.sources, compiled.source_packages),
        ("Parent", compiled.parsed.parents, compiled.parent_packages),
    ):
        canonical_names = {package.metadata.id: package.metadata.name for package in packages}
        for dependency in authored:
            canonical_name = canonical_names.get(dependency.id)
            if canonical_name is not None and dependency.name != canonical_name:
                drift.append(
                    f"{relation} label mismatch for {dependency.id}: "
                    f"{dependency.name!r} != accepted package name {canonical_name!r}"
                )
    for rel, content in outputs.items():
        destination = root / rel
        if not destination.is_file():
            drift.append(f"missing {rel}")
        elif destination.read_bytes() != content:
            drift.append(f"changed {rel}")

    context_dir = root / "CONTEXT"
    expected_context = {rel for rel in outputs if rel.startswith("CONTEXT/")}
    if context_dir.exists():
        actual_context = {
            path.relative_to(root).as_posix()
            for path in context_dir.rglob("*")
            if path.is_file()
        }
        for extra in sorted(actual_context - expected_context):
            drift.append(f"extra {extra}")
    elif expected_context:
        drift.append("missing CONTEXT/")
    return drift
