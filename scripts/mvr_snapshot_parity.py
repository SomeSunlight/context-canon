"""I1 vertical proof: seal and resolve every I0-qualified exact package.

Run candidate code against independently generated, pinned legacy reports.
No working-tree or consumer writes; no candidate acceptance or publication.
"""
from dataclasses import asdict, replace
import hashlib
import json
from pathlib import Path
import sys
import tempfile

from contextcanon.package import PACKAGE_MANIFEST_PATH, export_digest
from contextcanon.snapshot_engine import LocalObjectStore, SnapshotError
from contextcanon.snapshot_packages import PackageBinding, seal_package, resolve_package

from scripts.mvr_corpus import canonical_bytes, git, verify
from scripts.mvr_corpus_ci import REGISTRY


def prove(corpus: Path) -> None:
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory(prefix="mvr-snapshot-parity-") as temp:
        root = Path(temp)
        store = LocalObjectStore(root)
        count = 0
        for case in registry["cases"]:
            name = case["id"]
            source = corpus / name
            manifest = verify(source, case["commit"])
            paths = {entry["path"]: entry for entry in manifest["entries"]}
            raw_report = (corpus / (name + ".oracle.json")).read_bytes()
            if hashlib.sha256(raw_report).hexdigest() != case["expected_oracle_report_sha256"]:
                raise ValueError(f"{name}: independent oracle report not verified")
            report = json.loads(raw_report)
            cache = {}

            def read(path: str) -> bytes:
                entry = paths[path]
                if entry["mode"] not in {"100644", "100755"}:
                    raise ValueError(f"Non-regular package file: {path}")
                oid = entry["oid"]
                if oid not in cache:
                    cache[oid] = git(source / "repository.git", "cat-file", "blob", oid)
                return cache[oid]

            revisions = []
            for location, expected in sorted(report["published"].items()):
                prefix = "" if location == "." else location + "/"
                p = expected["package"]
                files = {f["path"]: read(prefix + f["path"]) for f in p["files"]}
                manifest_bytes = read(prefix + PACKAGE_MANIFEST_PATH)
                if hashlib.sha256(manifest_bytes).hexdigest() != expected["manifest_sha256"]:
                    raise ValueError(f"{name}/{location}: package manifest differs from oracle")
                files[PACKAGE_MANIFEST_PATH] = manifest_bytes
                binding = PackageBinding(p["metadata"]["id"], p["metadata"]["version"],
                                         p["normalized_digest"], p["package_digest"])
                revision = seal_package(store, files, binding)
                if seal_package(store, dict(reversed(list(files.items()))), binding) != revision:
                    raise ValueError(f"{name}/{location}: nondeterministic snapshot")
                revisions.append((location, revision, binding, files, expected))

            # Resolve through a new instance, no in-memory index, no source
            # checkout, no Git or remote reads during the resolution phase.
            reader = LocalObjectStore(root)
            for location, revision, binding, original, expected in revisions:
                package, actual = resolve_package(reader, revision, binding)
                if (actual != original
                        or canonical_bytes(asdict(package)) != canonical_bytes(expected["package"])
                        or export_digest(package) != expected["export_digest"]):
                    raise ValueError(f"{name}/{location}: snapshot resolution parity failed")
                try:
                    resolve_package(reader, revision, replace(binding, node_id=binding.node_id + "-wrong"))
                except SnapshotError:
                    pass
                else:
                    raise ValueError(f"{name}/{location}: wrong binding was accepted")
            count += len(revisions)
            print(f"{name}: {len(revisions)} exact package snapshots, identities and bytes verified", flush=True)

        print(f"Total: {count} package locations; {len(list((root / 'objects').glob('*/*')))} unique immutable objects", flush=True)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python -m scripts.mvr_snapshot_parity CORPUS_DIRECTORY")
    prove(Path(sys.argv[1]).resolve())
