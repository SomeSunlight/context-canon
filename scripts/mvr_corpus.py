"""I0 regression fixture capture: exact local Git objects, not working-tree copies.

This is test tooling, not the production Snapshot Engine or a migration command.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

REF = "refs/heads/frozen"
SCHEMA = "contextcanon/mvr-git-corpus/v1"


def git(repo: Path, *args: str) -> bytes:
    # Ignore caller Git routing/config overrides. No remote discovery, lazy
    # fetching, credential prompts, global filters or network protocols.
    env = {key: value for key, value in os.environ.items()
           if not key.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_TERMINAL_PROMPT="0", GIT_NO_LAZY_FETCH="1")
    result = subprocess.run(
        ["git", "-C", str(repo), "-c", "protocol.allow=never",
         "-c", "protocol.file.allow=always", *args],
        env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if result.returncode:
        raise ValueError(f"Git {args[0]} failed ({result.returncode}): "
                         + result.stderr.decode("utf-8", errors="replace").strip())
    return result.stdout


def exact_commit(repo: Path, commit: str) -> str:
    if not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", commit):
        raise ValueError("An exact lowercase Git commit ID is required, not a ref")
    actual = git(repo, "rev-parse", "--verify", commit + "^{commit}").decode().strip()
    if actual != commit:
        raise ValueError("Input is not the exact requested commit object")
    return actual


def manifest(repo: Path, commit: str) -> dict:
    exact_commit(repo, commit)
    entries = []
    for record in git(repo, "ls-tree", "-r", "-z", "--full-tree", commit).split(b"\0"):
        if not record:
            continue
        header, path = record.split(b"\t", 1)
        mode, kind, oid = header.decode("ascii").split()
        # No lossy normalization or replacement of unusual path names.
        entries.append(dict(path=path.decode("utf-8"), mode=mode,
                            kind=kind, oid=oid))
    return {
        "schema": SCHEMA,
        "commit": commit,
        "tree": git(repo, "rev-parse", commit + "^{tree}").decode().strip(),
        "object_format": git(repo, "rev-parse", "--show-object-format").decode().strip(),
        "entries": entries,
    }


def canonical_bytes(value: dict) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def verify(snapshot: Path, commit: str) -> dict:
    """Verify an offline snapshot against an independently supplied exact commit."""
    repo = snapshot / "repository.git"
    if not repo.is_dir() or repo.is_symlink():
        raise ValueError("Missing or redirected frozen repository")
    for path in (repo / "objects/info/alternates", repo / "objects/info/http-alternates"):
        if path.exists() or path.is_symlink():
            raise ValueError("Frozen repository depends on an external object store")
    if list((repo / "objects/pack").glob("*.promisor")):
        raise ValueError("Frozen repository has promised rather than retained objects")
    if git(repo, "rev-parse", "--verify", REF).decode().strip() != commit:
        raise ValueError("Frozen ref does not match requested commit")
    git(repo, "fsck", "--full", "--strict", "--no-reflogs")
    actual = manifest(repo, commit)
    if (snapshot / "manifest.json").read_bytes() != canonical_bytes(actual):
        raise ValueError("Frozen manifest does not match the exact Git tree")
    return actual


def freeze(source: Path, destination: Path, commit: str) -> dict:
    """Capture a commit using Git's own object transfer and verification.

    The shallow boundary deliberately excludes earlier Git history. Retained
    historical Context packages *in the pinned tree* are included verbatim.
    No checkout, smudge filter, working-tree read, symlink traversal, or
    submodule checkout is used. The caller owns the local source and target.
    """
    source = source.resolve(strict=True)
    exact_commit(source, commit)
    if destination.exists() or destination.is_symlink():
        raise ValueError("Snapshot destination already exists; never overwrite")
    destination = destination.resolve()
    git_dir = Path(git(source, "rev-parse", "--absolute-git-dir").decode().strip()).resolve()
    bare = git(source, "rev-parse", "--is-bare-repository").strip() == b"true"
    root = git_dir if bare else Path(
        git(source, "rev-parse", "--show-toplevel").decode().strip()).resolve()
    if destination.is_relative_to(root) or destination.is_relative_to(git_dir):
        raise ValueError("Snapshot destination must be outside the source repository")
    if not destination.parent.is_dir():
        raise ValueError("Snapshot destination parent must already exist")
    fmt = git(source, "rev-parse", "--show-object-format").decode().strip()
    # Build privately in a sibling staging directory, then publish only after
    # verification. TemporaryDirectory owns only this disposable staging tree.
    with tempfile.TemporaryDirectory(prefix=".mvr-capture-", dir=destination.parent,
                                     ignore_cleanup_errors=True) as temp:
        stage = Path(temp) / "snapshot"
        stage.mkdir()
        repo = stage / "repository.git"
        repo.mkdir()
        git(repo, "init", "--bare", "--template=", "--object-format=" + fmt)
        git(repo, "fetch", "--depth=1", "--no-tags", "--no-recurse-submodules",
            "--no-write-fetch-head", source.as_uri(), commit + ":" + REF)
        git(repo, "symbolic-ref", "HEAD", REF)
        data = manifest(repo, commit)
        (stage / "manifest.json").write_bytes(canonical_bytes(data))
        verify(stage, commit)
        if destination.exists() or destination.is_symlink():
            raise ValueError("Snapshot destination appeared during capture")
        stage.rename(destination)
    return data


def checkout_raw(repo: Path, destination: Path, commit: str) -> None:
    """Materialize regular tracked blobs in a new disposable clone without conversion."""
    entries = manifest(repo, commit)["entries"]
    if any(e["mode"] not in {"100644", "100755"} for e in entries):
        raise ValueError("Raw checkout requires regular tracked blobs only")
    if destination.exists() or destination.is_symlink():
        raise ValueError("Raw checkout destination already exists")
    git(destination.parent, "clone", "--no-local", "--no-checkout",
        "--no-recurse-submodules", "--template=", repo.resolve().as_uri(),
        str(destination.resolve()))
    # Repository .gitattributes can explicitly request CRLF even with
    # core.autocrlf=false. Override conversion only inside this clone.
    info = destination / ".git" / "info"
    info.mkdir(exist_ok=True)
    (info / "attributes").write_bytes(
        b"* -text -eol -filter -ident -working-tree-encoding\n")
    git(destination, "-c", "core.autocrlf=false", "checkout", "--detach", commit)


def summary(data: dict) -> dict:
    entries = data["entries"]
    # These are path inventories, not the semantic live-Node discovery result.
    return {
        "commit": data["commit"],
        "tree": data["tree"],
        "manifest_sha256": hashlib.sha256(canonical_bytes(data)).hexdigest(),
        "tracked_entries": len(entries),
        "authoring_candidates": [e["path"] for e in entries
                                 if e["path"].split("/")[-1] == "CONTEXT.src.md"],
        "package_manifests": sum(e["path"].endswith(".context/package.json")
                                 for e in entries),
        "gitlinks": [e["path"] for e in entries if e["kind"] == "commit"],
        "symlinks": [e["path"] for e in entries if e["mode"] == "120000"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    capture = commands.add_parser("freeze")
    capture.add_argument("source", type=Path)
    capture.add_argument("destination", type=Path)
    capture.add_argument("commit")
    check = commands.add_parser("verify")
    check.add_argument("snapshot", type=Path)
    check.add_argument("commit")
    args = parser.parse_args()
    try:
        data = (freeze(args.source, args.destination, args.commit)
                if args.command == "freeze" else verify(args.snapshot, args.commit))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Corpus capture/verification failed: {exc}\n")
    print(json.dumps(summary(data), indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
