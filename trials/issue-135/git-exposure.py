"""Synthetic primitive evidence: not a production ContextCanon storage format."""
import hashlib
import io
from pathlib import Path
import subprocess
import tempfile
import zipfile


def run():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        repo = root / "repo"
        repo.mkdir()

        def git(*args, cwd=repo):
            return subprocess.check_output(["git", *args], cwd=cwd, stderr=subprocess.STDOUT)

        git("init", "-q")
        git("config", "user.name", "Trial")
        git("config", "user.email", "trial@example.invalid")
        git("config", "core.autocrlf", "true")
        original = b"Historical policy OLD_TERM\r\n\r\nExact resource\n"
        token = hashlib.sha256(original).hexdigest()
        (repo / "CONTEXT.node.yaml").write_bytes(
            ("rule: current OLD_TERM\naccepted_sha256: " + token + "\n").encode())
        (repo / "CONTEXT.md").write_bytes(b"# Context\nCurrent OLD_TERM\n")
        (repo / "retained").mkdir()
        (repo / "retained/old.md").write_bytes(original)
        (repo / ".gitattributes").write_bytes(
            b"retained/** -text -filter -ident -working-tree-encoding\n")
        git("add", ".")
        git("commit", "-qm", "legacy")
        before = git("grep", "-l", "OLD_TERM").decode().splitlines()
        assert before == ["CONTEXT.md", "CONTEXT.node.yaml", "retained/old.md"], before
        print("legacy tracked grep", before)

        def archive(data):
            stream = io.BytesIO()
            with zipfile.ZipFile(stream, "w") as z:
                entry = zipfile.ZipInfo("old.md", (1980, 1, 1, 0, 0, 0))
                entry.compress_type = zipfile.ZIP_DEFLATED
                entry.external_attr = 0o100444 << 16
                z.writestr(entry, data)
            return stream.getvalue()

        payload = archive(original)
        assert payload == archive(original)
        (repo / "retained/old.md").unlink()
        (repo / "retained/payload.zip").write_bytes(payload)
        (repo / "CONTEXT.md").write_bytes(
            b"# Context\nRead the Context through the explicit reader.\n")
        git("add", "-A")
        git("commit", "-qm", "encapsulated")
        after = git("grep", "-l", "OLD_TERM").decode().splitlines()
        assert after == ["CONTEXT.node.yaml"], after
        print("encapsulated tracked grep", after)
        print("old payload", len(original), "archive", len(payload), "bytes")
        clone = root / "clone"
        git("clone", "-q", "--no-local", str(repo), str(clone))
        stored = (clone / "retained/payload.zip").read_bytes()
        assert stored == payload
        with zipfile.ZipFile(io.BytesIO(stored)) as z:
            recovered = z.read("old.md")
        assert hashlib.sha256(recovered).hexdigest() == token
        print("fresh clone exact bytes incl mixed EOL: PASS")
        git("sparse-checkout", "init", "--no-cone", cwd=clone)
        git("sparse-checkout", "set", "/CONTEXT.node.yaml", "/CONTEXT.md",
            "/.gitattributes", cwd=clone)
        assert not (clone / "retained/payload.zip").exists()
        assert git("show", "HEAD:retained/payload.zip", cwd=clone) == payload
        print("sparse checkout removed payload from working tree; committed bytes still accessible: PASS")


if __name__ == "__main__":
    run()
