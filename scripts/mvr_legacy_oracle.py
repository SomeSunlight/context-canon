"""I0 legacy-oracle qualification over verified, disposable Git snapshots.

Run against the separately installed, pinned legacy ContextCanon baseline.
No package is rebuilt, adopted, propagated or published by this script.
"""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
from pathlib import Path, PurePosixPath
import tempfile

from contextcanon.compiler import Compiler, COMPILER_VERSION, discover_nodes
from contextcanon.outputs import check_outputs, expected_outputs
from contextcanon.package import (
    PACKAGE_MANIFEST_PATH, compiled_package, export_digest, load_package_files,
)
from contextcanon.resource_layout import ORIGINS_PATH

from scripts.mvr_corpus import canonical_bytes, git, summary, verify

SCHEMA = "contextcanon/mvr-legacy-oracle/v1"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def qualify(snapshot: Path, commit: str) -> dict:
    """Read retained package bytes and compile an exact disposable checkout."""
    snapshot = snapshot.resolve()
    data = verify(snapshot, commit)
    repo = snapshot / "repository.git"
    entries = {e["path"]: e for e in data["entries"]}
    blobs: dict[str, bytes] = {}

    def read(path: str) -> bytes:
        entry = entries[path]
        if entry["mode"] not in {"100644", "100755"}:
            raise ValueError(f"Not a regular tracked blob: {path}")
        oid = entry["oid"]
        if oid not in blobs:
            blobs[oid] = git(repo, "cat-file", "blob", oid)
        return blobs[oid]

    def relative(prefix: str, path: str) -> str:
        return path[len(prefix):]

    published = {}
    for path in sorted(entries):
        if path != PACKAGE_MANIFEST_PATH and not path.endswith("/" + PACKAGE_MANIFEST_PATH):
            continue
        prefix = path[:-len(PACKAGE_MANIFEST_PATH)]
        contents = {PACKAGE_MANIFEST_PATH: read(path)}
        raw = json.loads(contents[PACKAGE_MANIFEST_PATH])
        # Match the legacy loader's entire package file set, not just paths
        # declared by an unverified manifest. Use original Git blobs.
        for candidate in entries:
            if not candidate.startswith(prefix):
                continue
            rel = relative(prefix, candidate)
            if (rel == "CONTEXT.md" or rel.startswith("CONTEXT/")
                or (rel == ORIGINS_PATH
                    and any(f.get("path") == ORIGINS_PATH for f in raw["files"]))):
                contents[rel] = read(candidate)
        package = load_package_files(contents)
        published[prefix.rstrip("/") or "."] = {
            "schema": raw["schema"],
            "manifest_sha256": sha256(contents[PACKAGE_MANIFEST_PATH]),
            "package": asdict(package),
            "export_digest": export_digest(package),
        }

    # Do not materialize paths that might point outside the disposable
    # checkout. Current pinned real cases have only ordinary tracked blobs.
    for path, entry in entries.items():
        if entry["mode"] not in {"100644", "100755"}:
            raise ValueError(f"Legacy checkout requires explicit handling of {path}")
        if read(path).startswith(b"version https://git-lfs.github.com/spec/v1\n"):
            raise ValueError(f"External LFS payload not qualified: {path}")

    with tempfile.TemporaryDirectory(prefix="mvr-oracle-", ignore_cleanup_errors=True) as temp:
        root = Path(temp)
        checkout = root / "checkout"
        git(root, "clone", "--no-local", "--no-checkout", "--no-recurse-submodules",
            "--template=", repo.as_uri(), str(checkout))
        git(checkout, "-c", "core.autocrlf=false", "checkout", "--detach", commit)
        for path in entries:
            if (checkout / path).read_bytes() != read(path):
                raise ValueError(f"Checkout changed raw committed bytes: {path}")
        before = git(checkout, "status", "--porcelain", "--untracked-files=all")
        if before:
            raise ValueError("Disposable checkout is not clean")

        def compile_all() -> dict:
            compiler = Compiler(checkout)
            result = {}
            for node_root in discover_nodes(checkout):
                rel = node_root.relative_to(checkout).as_posix()
                compiled = compiler.compile(node_root)
                authored = asdict(compiled.parsed)
                del authored["root"]
                del authored["repo_root"]
                package = compiled_package(compiled)
                result[rel] = {
                    "authored": authored,
                    "effective": asdict(package),
                    "export_digest": export_digest(package),
                    "outputs": {name: sha256(content)
                                for name, content in sorted(expected_outputs(compiled).items())},
                    "published_output_drift": sorted(check_outputs(compiled)),
                }
            return result

        first = compile_all()
        second = compile_all()
        if canonical_bytes(first) != canonical_bytes(second):
            raise ValueError("Independent legacy compiler runs are not deterministic")
        if git(checkout, "status", "--porcelain", "--untracked-files=all") != before:
            raise ValueError("Legacy oracle modified the disposable checkout")
        for path in entries:
            if (checkout / path).read_bytes() != read(path):
                raise ValueError(f"Legacy oracle changed tracked bytes: {path}")

    verify(snapshot, commit)
    return {
        "schema": SCHEMA,
        "legacy_compiler_version": COMPILER_VERSION,
        "snapshot": summary(data),
        "published": published,
        "nodes": first,
    }


def report_summary(report: dict) -> dict:
    nodes = report["nodes"]
    published = report["published"]
    return {
        "commit": report["snapshot"]["commit"],
        "report_sha256": sha256(canonical_bytes(report)),
        "manifest_sha256": report["snapshot"]["manifest_sha256"],
        "tracked_entries": report["snapshot"]["tracked_entries"],
        "live_nodes": sorted(nodes),
        "verified_packages": len(published),
        "package_schemas": sorted({p["schema"] for p in published.values()}),
        "local_rules": sum(len(n["authored"]["rules"]) for n in nodes.values()),
        "local_topics": sum(len(n["authored"]["topics"]) for n in nodes.values()),
        "local_changes": sum(len(n["authored"]["changes"]) for n in nodes.values()),
        "local_parents": sum(len(n["authored"]["parents"]) + sum(
            s["relationship"] == "parent" for s in n["authored"]["sources"]
        ) for n in nodes.values()),
        "local_references": sum(sum(s["relationship"] == "reference"
                                    for s in n["authored"]["sources"]) for n in nodes.values()),
        "drift": {path: node["published_output_drift"] for path, node in nodes.items()
                  if node["published_output_drift"]},
    }
