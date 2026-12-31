"""External candidate and historical reuse tests through the actual typed API.

Use a real local Git repository with exact committed objects; never contact
a remote, accept an unreviewed pin, or publish to a real consumer.
"""
from dataclasses import replace
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from contextcanon.compiler import Compiler
from contextcanon.domain_commands import DomainCommands
from contextcanon.outputs import write_outputs
from contextcanon.package import artifact_files
from contextcanon.parser import ContextCanonError
from contextcanon.snapshot_engine import LocalObjectStore, ObjectRef
from contextcanon.typed_nodes import NODE_FILE, NodeAuthority, TypedNodeError
from contextcanon.typed_workspace import TypedWorkspace
from contextcanon.typed_acceptance import STATE
from contextcanon.config import upsert_git_source, upsert_local_mapping

from tests.test_git_transport import PROVIDER_TEMPLATE, CONSUMER_TEMPLATE
from tests.test_typed_workspace import source, edge


class TypedExternalCandidateTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="cce-")
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.provider, self.consumer, self.control, self.store = (
            self.base / name for name in ("p", "c", "ctl", "objects"))
        for p in (self.provider, self.consumer, self.control, self.store):
            p.mkdir()
        self.git("init", "-b", "main")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "user.name", "Fixture")
        self.git("config", "core.autocrlf", "false")
        self.origin = "https://example.invalid/provider.git"
        self.git("remote", "add", "origin", self.origin)
        self.node_path = "nodes/library/python-development"
        self.node = self.provider / self.node_path
        self.node.mkdir(parents=True)
        self.first = self.publish("1.0.0", "Initial rule.")
        self.first_commit = self.git("rev-parse", "HEAD")
        self.second = self.publish("2.0.0", "New candidate rule.")
        self.second_commit = self.git("rev-parse", "HEAD")
        self.source_id = self.first.metadata.id
        self.paths = (".",)

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.provider), *args], check=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              text=True).stdout.strip()

    def publish(self, version, statement):
        (self.node / "CONTEXT.src.md").write_bytes(PROVIDER_TEMPLATE.format(
            version=version, statement=statement).encode())
        compiled = Compiler(self.provider).compile(self.node)
        write_outputs(compiled)
        self.git("add", ".")
        self.git("commit", "-m", version + " " + statement)
        return compiled

    def setup_consumer(self, transport="git", exact=True, configured=False, mixed=False):
        (self.consumer / ".git").mkdir()
        src = CONSUMER_TEMPLATE.format(locator=self.origin,
            version=self.first.metadata.version, normalized=self.first.normalized_digest,
            package=self.first.package_digest)
        if transport != "git":
            src = src.replace(' transport="git" ref="main" node-path="' + self.node_path + '"', "")
        elif exact:
            src = src.replace('ref="main"', 'ref="' + self.first_commit + '"')
        if mixed:
            local = self.consumer / "local"
            local.mkdir()
            (local / "CONTEXT.src.md").write_bytes(source("local", "Local", "L"))
            write_outputs(Compiler(self.consumer).compile(local))
            src += "\n" + edge("Local", "local", "local") + "\n"
            self.paths = (".", "local")
        (self.consumer / "CONTEXT.src.md").write_bytes(src.encode())
        carrier = self.consumer / ".context/sources" / self.first.package_digest
        for relative, content in artifact_files(self.first).items():
            path = carrier / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        if configured and transport == "git":
            upsert_git_source(self.consumer, self.source_id, self.origin, "main", self.node_path)
        elif configured:
            upsert_local_mapping(self.consumer, self.source_id, self.provider, self.node_path)
        write_outputs(Compiler(self.consumer).compile(self.consumer))
        w = self.open()
        w.prepare()
        w.activate()
        return DomainCommands(w)

    def open(self):
        return TypedWorkspace(self.consumer, self.control, LocalObjectStore(self.store),
                              node_paths=self.paths)

    def rev(self):
        return ObjectRef.of((self.consumer / NODE_FILE).read_bytes())

    def review(self, api, root=None):
        return api.review_external(".", self.source_id, root or self.node,
                                   expected=self.rev())

    def accept(self, api, review):
        return api.accept(ObjectRef(**review["review"]), actor="fixture owner",
                          rationale="Review exact external package")

    def test_git_exact_commit_and_offline_acceptance(self):
        api = self.setup_consumer()
        initial = self.rev()
        review = self.review(api)
        self.assertEqual("reviewed-not-accepted", review["status"])
        self.assertEqual(self.second_commit, review["provider"]["commit"])
        self.assertEqual(self.second.package_digest, review["candidate"]["package_digest"])
        self.assertEqual(initial, self.rev())
        # The upstream checkout is no longer available, even at acceptance.
        # Rename rather than delete: Git objects can be read-only on Windows.
        self.provider.rename(self.base / "offline-provider")
        self.assertFalse(self.node.exists())
        self.assertEqual("accepted", self.accept(api, review)["status"])
        compiled = self.open().build()[self.consumer]
        self.assertEqual(self.second.package_digest, compiled.source_packages[0].package_digest)
        self.assertEqual(self.second_commit, compiled.parsed.sources[0].transport_ref)
        self.assertEqual("New candidate rule.", compiled.inherited_rules[0].statement)

    def test_git_dirty_wrong_origin_and_wrong_node_refused(self):
        api = self.setup_consumer(exact=False)
        original = (self.node / "CONTEXT.md").read_bytes()
        (self.node / "CONTEXT.md").write_bytes(original + b"dirty")
        with self.assertRaises(ContextCanonError):
            self.review(api)
        (self.node / "CONTEXT.md").write_bytes(original)
        self.git("remote", "set-url", "origin", "https://example.invalid/wrong.git")
        with self.assertRaisesRegex(TypedNodeError, "origin or Node path"):
            self.review(api)
        self.git("remote", "set-url", "origin", self.origin)
        with self.assertRaisesRegex(TypedNodeError, "origin or Node path"):
            self.review(api, self.provider)
        review = self.review(api)
        self.accept(api, review)
        self.assertEqual("main", self.open().build()[self.consumer].parsed.sources[0].transport_ref)

    def test_config_change_invalidates_review(self):
        api = self.setup_consumer(configured=True)
        review = self.review(api)
        upsert_git_source(self.consumer, self.source_id, self.origin, "another-branch", self.node_path)
        with self.assertRaisesRegex(TypedNodeError, "transport policy changed"):
            self.accept(api, review)
        self.assertFalse((self.control / STATE).exists())

    def test_configured_local_exact_package_and_history(self):
        api = self.setup_consumer(transport="local", configured=True)
        with self.assertRaisesRegex(TypedNodeError, "configured local"):
            self.review(api, self.provider)
        review = self.review(api)
        self.assertIsNone(review["provider"]["commit"])
        self.accept(api, review)
        self.publish("1.0.0", "Different content using historical version.")
        with self.assertRaisesRegex(TypedNodeError, "historically known"):
            self.review(api)
        self.assertEqual(self.second.package_digest,
                         self.open().build()[self.consumer].source_packages[0].package_digest)

    def test_explicit_git_discovery_uses_existing_transport_and_seals_exact_head(self):
        # Local transport fixture exercises actual Git clone, not network.
        self.origin = self.provider.as_posix()
        api = self.setup_consumer()
        before = self.rev()
        reviewed = api.review_discovered(".", self.source_id, expected=before)
        self.assertEqual(self.second_commit, reviewed["provider"]["commit"])
        self.assertEqual(self.second.package_digest, reviewed["candidate"]["package_digest"])
        self.assertEqual(before, self.rev())
        self.assertFalse((self.control / STATE).exists())
        exact = api.review_discovered(".", self.source_id, expected=before,
                                      discovery_ref=self.second_commit)
        self.assertEqual(reviewed, exact)
        self.provider.rename(self.base / "offline-provider")
        self.accept(api, reviewed)
        self.assertEqual(self.second_commit, self.open().build()[self.consumer].parsed.sources[0].transport_ref)

    def test_configured_local_discovery(self):
        api = self.setup_consumer(transport="local", configured=True)
        with self.assertRaisesRegex(TypedNodeError, "Discovery ref"):
            api.review_discovered(".", self.source_id, expected=self.rev(), discovery_ref="main")
        self.assertEqual(self.review(api), api.review_discovered(".", self.source_id, expected=self.rev()))

    def test_typed_discovery_import_conflict_and_independent_transport_edits(self):
        from contextcanon.typed_nodes import DiscoveryLocation
        self.origin = self.provider.as_posix()
        api = self.setup_consumer(configured=True)
        authority = self.consumer / NODE_FILE
        original = authority.read_bytes()
        before = artifact_files(self.open().build()[self.consumer])
        preview = api.import_discovery(".", expected=self.rev())
        self.assertEqual(original, authority.read_bytes())
        upsert_local_mapping(self.consumer, self.source_id, self.provider, self.node_path)
        with self.assertRaisesRegex(TypedNodeError, "Conflicting inline"):
            api.import_discovery(".", expected=self.rev(), revision=preview["revision"])
        self.assertEqual(original, authority.read_bytes())
        upsert_git_source(self.consumer, self.source_id, self.origin, "main", self.node_path)
        api.import_discovery(".", expected=self.rev(), revision=preview["revision"])
        authored = NodeAuthority.decode(authority.read_bytes())
        self.assertEqual(authored.discovery[0].discovery_ref, "main")
        self.assertEqual(authored.sources[0].transport_ref, self.first_commit)
        # Malformed legacy config proves the typed reader never consults it.
        (self.consumer / "contextcanon.yaml").write_bytes(b"invalid: [")
        git_review = api.review_discovered(".", self.source_id, expected=self.rev())
        self.assertEqual(git_review["provider"]["commit"], self.second_commit)
        local = replace(authored, discovery=(DiscoveryLocation(self.source_id, "local", str(self.provider),
                                                               self.node_path),))
        authority.write_bytes(local.encode())
        self.assertEqual(artifact_files(self.open().build()[self.consumer]), before)
        with self.assertRaisesRegex(TypedNodeError, "Stale"):
            self.accept(api, git_review)
        local_review = api.review_discovered(".", self.source_id, expected=self.rev())
        self.assertIsNone(local_review["provider"]["commit"])
        authority.write_bytes(authored.encode())
        self.assertEqual(artifact_files(self.open().build()[self.consumer]), before)
        authority.write_bytes(local.encode())
        self.provider.rename(self.base / "offline-provider")
        self.accept(api, local_review)
        accepted = NodeAuthority.decode(authority.read_bytes())
        self.assertEqual(accepted.sources[0].package_digest, self.second.package_digest)
        self.assertIsNone(accepted.sources[0].transport_ref)
        self.assertEqual(accepted.discovery, local.discovery)
        self.assertEqual(self.open().build()[self.consumer].source_packages[0].package_digest,
                         self.second.package_digest)

    def test_mixed_local_and_external_vector(self):
        api = self.setup_consumer(mixed=True)
        local = self.consumer / "local" / NODE_FILE
        raw = local.read_bytes()
        node = NodeAuthority.decode(raw)
        updated = replace(node, metadata=replace(node.metadata, version="2"),
                          rules=(replace(node.rules[0], statement="New local wording."),))
        self.open().edit("local", expected=ObjectRef.of(raw), content=updated.encode())
        reviewed = api.review_group(".", ("local",), expected=self.rev(),
                                    external=((self.source_id, self.node),))
        self.assertEqual(2, len(reviewed["candidates"]))
        self.provider.rename(self.base / "offline-provider")
        self.assertEqual(2, len(self.accept(api, reviewed)["bindings"]))
        compiled = self.open().build()[self.consumer]
        self.assertEqual({"New candidate rule.", "New local wording."},
                         {r.statement for r in compiled.inherited_rules})

    def test_extra_committed_package_file_is_rejected(self):
        api = self.setup_consumer()
        extra = self.node / "CONTEXT" / "unexpected.md"
        extra.parent.mkdir(exist_ok=True)
        extra.write_bytes(b"# Unexpected package content\n")
        self.git("add", ".")
        self.git("commit", "-m", "Unmanifested package file")
        with self.assertRaisesRegex(TypedNodeError, "file set differs"):
            self.review(api)
        self.assertFalse((self.control / STATE).exists())

    def test_plain_package_and_cli_review(self):
        import contextlib
        import io
        from contextcanon.cli import main
        api = self.setup_consumer(transport="package")
        manifest = self.base / "loaded.json"
        manifest.write_text(json.dumps({"schema": "contextcanon/loaded-workspaces/v1",
            "workspaces": [{"scope": "fixture", "repo": "c", "control": "ctl",
                            "store": "objects", "node_paths": ["."]}],
            "unavailable": []}), encoding="utf-8")
        rev = self.rev()
        args = ["typed", "--manifest", str(manifest), "--scope", "fixture",
                "review-external", ".", self.source_id, str(self.node),
                "--expected-sha256", rev.sha256, "--expected-size", str(rev.size)]
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = main(args)
        self.assertEqual(0, code, stderr.getvalue())
        reviewed = json.loads(stdout.getvalue())
        self.assertEqual(json.loads(json.dumps(self.review(api))), reviewed)
        self.assertEqual("package", reviewed["provider"]["policy"]["kind"])
        self.accept(api, reviewed)


if __name__ == "__main__":
    unittest.main()
