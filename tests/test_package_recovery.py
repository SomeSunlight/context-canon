import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest

from contextcanon.package import load_package
from contextcanon.package_recovery import recover_file
from contextcanon.parser import ContextCanonError


class PackageRecoveryTests(unittest.TestCase):
    def test_issue133_exact_historical_bytes_and_independent_donor(self):
        source = Path(__file__).resolve().parents[1]
        store = Path(".context/versions")
        target = store / "3a9bfcf032abfdfa"
        artifact = "CONTEXT/references/nd268d581199b5a7/nodes/internal/framework-development/docs/state.md"
        donor = store / "256b84b6c6c9d3b0" / artifact
        listing = subprocess.check_output(["git", "-C", str(source), "ls-tree", "-rz", "HEAD", "--",
                                           target.as_posix(), donor.as_posix()])
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp).resolve()
            (repo / ".git").mkdir()
            for entry in listing.split(b"\0"):
                if entry:
                    metadata, name = entry.split(b"\t", 1)
                    blob = metadata.split()[2].decode("ascii")
                    path = repo / name.decode("utf-8")
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(subprocess.check_output(["git", "-C", str(source), "cat-file", "blob", blob]))
            root = repo / target
            file = root / artifact
            accepted = load_package(root)
            original = file.read_bytes()
            self.assertEqual(len(original), 1382)
            damaged = original + b"\n"
            self.assertEqual(hashlib.sha256(damaged).hexdigest(),
                             "d5eee4e08818b59a186ad90cf92bbf06ea2eebb7f126a1ad45cbe890f4b6b508")
            file.write_bytes(damaged)
            with self.assertRaises(ContextCanonError):
                load_package(root)
            with self.assertRaises(ContextCanonError):
                recover_file(root, artifact, file)
            preview = recover_file(root, artifact, repo / donor)
            self.assertEqual(file.read_bytes(), damaged)
            extra = root / "private.txt"
            extra.write_bytes(b"do not touch")
            with self.assertRaises(ContextCanonError):
                recover_file(root, artifact, repo / donor, apply=True, expected=preview["revision"])
            extra.unlink()
            file.write_bytes(damaged + b" ")
            with self.assertRaisesRegex(ContextCanonError, "exact current preview"):
                recover_file(root, artifact, repo / donor, apply=True, expected=preview["revision"])
            file.write_bytes(damaged)
            self.assertTrue(recover_file(root, artifact, repo / donor, apply=True,
                                         expected=preview["revision"])["changed"])
            self.assertEqual(file.read_bytes(), original)
            self.assertEqual(load_package(root), accepted)

    def test_package_import_clone_typed_rebuild_and_same_identity_rollback(self):
        from contextcanon.compiler import Compiler
        from contextcanon.durable_workspace import checkpoint, restore_checkpoint
        from contextcanon.onboarding_git_policy import ensure_policy
        from contextcanon.outputs import write_outputs
        from contextcanon.package import artifact_files, compiled_package
        from contextcanon.snapshot_engine import LocalObjectStore
        from contextcanon.typed_workspace import TypedWorkspace
        from contextcanon.version_store import install_version
        from tests.test_onboarding_git_policy import git
        from tests.test_version_store import node, consumer
        import shutil

        for setting, opposite in (("false", "true"), ("true", "false")):
            with self.subTest(autocrlf=setting), tempfile.TemporaryDirectory() as temp:
                base = Path(temp).resolve()
                repo = base / "r"
                repo.mkdir()
                git(repo, "init", "-q")
                git(repo, "config", "core.autocrlf", setting)
                (repo / ".gitattributes").write_bytes(b"* text=auto eol=lf\n")
                ensure_policy(repo, repo / "contextcanon-onboarding")
                provider = repo / "provider"
                node(provider, "provider", topic=True)
                docs = provider / "docs"
                (docs / "guide.md").write_bytes(b"# Guide\r\n\n[Text](details.md)\r\n[Asset](image.bin)\n")
                (docs / "details.md").write_bytes(b"# Detail\r\nSecond line\r\n")
                (docs / "image.bin").write_bytes(b"\x00\xff\r\n\x80\n")
                compiled = Compiler(repo).compile(provider)
                package = compiled_package(compiled)
                write_outputs(compiled)
                expected = artifact_files(compiled)
                for name in ("guide.md", "details.md", "image.bin"):
                    self.assertIn((docs / name).read_bytes(), expected.values())
                paths = ("parent-use", "reference-use")
                originals = {}
                for path, relation in zip(paths, ("parent", "reference")):
                    root = repo / path
                    consumer(root, package, node_id=path, relationship=relation)
                    stored = install_version(root, provider, package)
                    originals[path] = (root / "CONTEXT.src.md").read_bytes()
                shutil.rmtree(provider)
                oracle = {p: artifact_files(Compiler(repo).compile(repo / p)) for p in paths}
                control, objects = base / "c", base / "s"
                control.mkdir()
                objects.mkdir()
                w = TypedWorkspace(repo, control, LocalObjectStore(objects), node_paths=paths)
                w.prepare()
                w.activate()
                checkpoint(w)
                git(repo, "add", "-A")
                git(repo, "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid", "commit", "-qm", "typed")
                clone = base / "clone"
                git(repo, "clone", "--no-local", "-c", "core.autocrlf=" + opposite, str(repo), str(clone))
                location = stored.relative_to(repo)
                repo.rename(base / "offline-project")
                shutil.rmtree(control)
                shutil.rmtree(objects)
                self.assertEqual(load_package(clone / location), package)
                for rel, data in expected.items():
                    self.assertEqual((clone / location / rel).read_bytes(), data)
                state = restore_checkpoint(clone, base / "restored")
                restored = TypedWorkspace(clone, Path(state["control"]), LocalObjectStore(Path(state["store"])),
                                          node_paths=paths)
                for root, result in restored.build().items():
                    self.assertEqual(artifact_files(result), oracle[root.name])
                restored.rollback_activation()
                for p in paths:
                    self.assertEqual((clone / p / "CONTEXT.src.md").read_bytes(), originals[p])
                    self.assertEqual(artifact_files(Compiler(clone).compile(clone / p)), oracle[p])
