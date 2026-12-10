"""Git-portable workspace transport: exact independent clones, history, fail closed."""
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest

from contextcanon.compiler import Compiler
from contextcanon.domain_commands import DomainCommands
from contextcanon.durable_workspace import checkpoint, restore_checkpoint, DIRECTORY, INDEX
from contextcanon.outputs import write_outputs
from contextcanon.package import artifact_files
from contextcanon.snapshot_engine import LocalObjectStore, ObjectRef
from contextcanon.typed_nodes import NODE_FILE, TypedNodeError
from contextcanon.typed_workspace import TypedWorkspace, LEGACY
from scripts.mvr_corpus import git
from tests.test_typed_workspace import source, edge


def packages(w):
    return {p.relative_to(w.repo).as_posix(): artifact_files(c)
            for p, c in w.build().items()}


class DurableTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="ccdur-")
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.repo = self.base / "r"
        self.repo.mkdir()
        git(self.repo, "init", "-q")
        # Preserve explicit exact authored bytes on a normal fresh clone with
        # autocrlf enabled; this is test-owned configuration, not a product edit.
        (self.repo / ".gitattributes").write_bytes(b"*.yaml -text\n*.md -text\n")
        for p in ("parent", "reader"):
            (self.repo / p).mkdir()
        topic = ('\n## Local Topics\n\n### Read guide\n\nWhen useful:\n\n'
                 'Required:\n- Resource: `guide.md`\n'
                 '  <!-- ctx:resource id="GUIDE" -->\n<!-- ctx:topic id="T" -->\n')
        (self.repo / "parent" / LEGACY).write_bytes(source("p", "Parent", "P", topic=topic))
        (self.repo / "parent/guide.md").write_bytes(b"# Exact guide\r\n\r\nDurable fixture.\n")
        (self.repo / "reader" / LEGACY).write_bytes(source("r", "Reader", "R", edge("Parent", "../parent", "p")))
        for p in ("parent", "reader"):
            write_outputs(Compiler(self.repo).compile(self.repo / p))
        self.control, self.store = self.base / "c", self.base / "s"
        self.control.mkdir()
        self.store.mkdir()
        self.w = TypedWorkspace(self.repo, self.control, LocalObjectStore(self.store),
                                node_paths=("parent", "reader"))
        self.w.prepare()
        self.w.activate()
        self.index = self.repo / DIRECTORY / INDEX

    def commit(self, message):
        git(self.repo, "-c", "core.autocrlf=false", "add", "-A")
        git(self.repo, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "commit", "-qm", message)
        return git(self.repo, "rev-parse", "HEAD").decode().strip()

    def reopen(self, repo, runtime):
        result = restore_checkpoint(repo, runtime)
        return TypedWorkspace(repo, Path(result["control"]), LocalObjectStore(Path(result["store"])),
                              node_paths=result["node_paths"])

    def test_normal_clone_branch_and_reviewed_acceptance_history(self):
        old = packages(self.w)
        scratch = self.w.store.put(b"Unreferenced private candidate scratch")
        first = checkpoint(self.w)
        first_index = self.index.read_bytes()
        self.assertEqual(first, checkpoint(self.w, expected=ObjectRef(**first["revision"])))
        self.assertEqual(first_index, self.index.read_bytes())
        self.assertNotIn(scratch.sha256.encode(), first_index)
        self.assertFalse((self.repo / DIRECTORY / "objects" / scratch.sha256[:2] / (scratch.sha256[2:] + ".cco")).exists())
        c1 = self.commit("first durable revision")
        authorities, revisions = self.w.read_authorities()
        root = self.repo / "parent"
        node = authorities[root]
        updated = replace(node, metadata=replace(node.metadata, version="2"),
                          rules=(replace(node.rules[0], statement="New normative fixture."),))
        self.w.edit("parent", expected=revisions[root], content=updated.encode())
        commands = DomainCommands(self.w)
        review = commands.review("reader", "parent",
                                 expected=ObjectRef.of((self.repo / "reader" / NODE_FILE).read_bytes()),
                                 consumer_version="2")
        decision = commands.accept(ObjectRef(**review["review"]), actor="Fixture",
                                   rationale="Explicit test-only adoption")
        self.assertEqual("accepted", decision["status"])
        new = packages(self.w)
        self.assertNotEqual(old, new)
        with self.assertRaisesRegex(TypedNodeError, "Stale durable checkpoint"):
            checkpoint(self.w)
        self.assertEqual(first_index, self.index.read_bytes())
        second = checkpoint(self.w, expected=ObjectRef(**first["revision"]))
        self.assertNotEqual(first["revision"], second["revision"])
        c2 = self.commit("second durable revision")
        clone = self.base / "clone"
        git(self.base, "clone", "--no-local", "--no-hardlinks", "--no-recurse-submodules",
            "-c", "core.autocrlf=true", self.repo.as_uri(), str(clone))
        git(clone, "remote", "remove", "origin")
        # Neither cache nor original repository path may be consulted.
        self.control.rename(self.base / "original-control-offline")
        self.store.rename(self.base / "original-store-offline")
        self.repo.rename(self.base / "original-repo-offline")
        self.assertEqual(c2, git(clone, "rev-parse", "HEAD").decode().strip())
        restored = self.reopen(clone, self.base / "runtime-two")
        self.assertEqual(new, packages(restored))
        self.assertEqual((self.base / "original-control-offline" / "acceptance-state.json").read_bytes(),
                         (restored.control / "acceptance-state.json").read_bytes())
        self.assertEqual(restored.store.read(ObjectRef(**decision["decision"])),
                         LocalObjectStore(self.base / "original-store-offline").read(ObjectRef(**decision["decision"])))
        git(clone, "checkout", "--detach", c1)
        original = self.reopen(clone, self.base / "runtime-one")
        self.assertEqual(old, packages(original))
        self.assertFalse((original.control / "acceptance-state.json").exists())
        self.assertEqual(b"", git(clone, "status", "--porcelain", "--untracked-files=all"))
        git(clone, "checkout", "--detach", c2)
        with self.assertRaises(TypedNodeError):
            restore_checkpoint(clone, self.base / "runtime-two")
        self.assertEqual(new, packages(self.reopen(clone, self.base / "runtime-three")))

    def test_corrupt_missing_stale_and_unknown_control_refused(self):
        first = checkpoint(self.w)
        value = json.loads(self.index.read_bytes())
        ref = ObjectRef(**value["objects"][0])
        p = self.repo / DIRECTORY / "objects" / ref.sha256[:2] / (ref.sha256[2:] + ".cco")
        exact = p.read_bytes()
        dest = self.base / "restore"
        p.write_bytes(exact + b"junk")
        with self.assertRaises(TypedNodeError):
            restore_checkpoint(self.repo, dest)
        self.assertFalse(dest.exists())
        p.unlink()
        with self.assertRaises(TypedNodeError):
            restore_checkpoint(self.repo, dest)
        self.assertFalse(dest.exists())
        p.write_bytes(exact)
        raw = (self.repo / "parent" / NODE_FILE).read_bytes()
        (self.repo / "parent" / NODE_FILE).write_bytes(raw + b"\n")
        with self.assertRaisesRegex(TypedNodeError, "Checkout authority differs"):
            restore_checkpoint(self.repo, dest)
        self.assertFalse(dest.exists())
        (self.repo / "parent" / NODE_FILE).write_bytes(raw)
        guide = self.repo / "parent/guide.md"
        original = guide.read_bytes()
        guide.write_bytes(original + b"changed")
        with self.assertRaisesRegex(TypedNodeError, "Resources or compiled result differ"):
            restore_checkpoint(self.repo, dest)
        self.assertFalse(dest.exists())
        guide.write_bytes(original)
        (self.control / "unknown.json").write_bytes(b"{}")
        with self.assertRaisesRegex(TypedNodeError, "Unknown control record"):
            checkpoint(self.w, expected=ObjectRef(**first["revision"]))
        self.assertEqual(packages(self.w), packages(self.reopen(self.repo, dest)))
