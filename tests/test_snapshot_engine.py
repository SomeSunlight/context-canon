"""I1 Snapshot Engine contract tests; no live project or network."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from contextcanon.snapshot_engine import (
    LocalObjectStore, ObjectRef, Snapshot, SnapshotEntry, SnapshotError,
    capture, restore,
)


class SnapshotEngineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.store = LocalObjectStore(self.root)

    def test_exact_bytes_deduplication_and_relocation(self):
        data = b"\x00\xff\r\n"
        a = capture(self.store, {"A.txt": data, "dir/B.bin": data})
        b = capture(self.store, {"dir/B.bin": data, "A.txt": data})
        self.assertEqual(a, b)
        self.assertEqual({"A.txt": data, "dir/B.bin": data}, restore(self.store, a))
        self.assertEqual(2, len(list((self.root / "objects").glob("*/*"))))
        # A new store instance has no in-memory index or original location.
        self.assertEqual(data, LocalObjectStore(self.root).read(ObjectRef.of(data)))

    def test_missing_read_does_not_write(self):
        with self.assertRaisesRegex(SnapshotError, "Missing object"):
            self.store.read(ObjectRef.of(b"absent"))
        self.assertEqual([], list(self.root.iterdir()))

    def test_corruption_is_never_replaced(self):
        ref = self.store.put(b"original")
        path = self.root / "objects" / ref.sha256[:2] / ref.sha256[2:]
        path.write_bytes(b"tampered")
        for operation in (lambda: self.store.read(ref),
                          lambda: self.store.put(b"original")):
            with self.assertRaisesRegex(SnapshotError, "Corrupt object"):
                operation()
        self.assertEqual(b"tampered", path.read_bytes())

    def test_missing_snapshot_member_fails_closed(self):
        ref = capture(self.store, {"data.txt": b"payload"})
        data = ObjectRef.of(b"payload")
        (self.root / "objects" / data.sha256[:2] / data.sha256[2:]).unlink()
        with self.assertRaisesRegex(SnapshotError, "Missing object"):
            restore(self.store, ref)

    def test_invalid_paths_rejected_before_any_write(self):
        for path in ("../escape", "/abs", "a//b", "a/../b", "a/./b",
                     "a\\b", "C:/outside", ""):
            with self.subTest(path=path):
                with self.assertRaises(SnapshotError):
                    capture(self.store, {path: b"no"})
        with self.assertRaises(SnapshotError):
            capture(self.store, {"a": b"file", "a/b": b"child"})
        self.assertEqual([], list(self.root.iterdir()))

    def test_strict_manifest_and_identity(self):
        ref = ObjectRef.of(b"")
        manifest = Snapshot((SnapshotEntry("a", ref),))
        self.assertEqual(manifest, Snapshot.decode(manifest.encode()))
        with self.assertRaises(SnapshotError):
            Snapshot.decode(manifest.encode() + b"\n")
        with self.assertRaises(SnapshotError):
            Snapshot((SnapshotEntry("a", ref), SnapshotEntry("a", ref)))
        with self.assertRaises(SnapshotError):
            ObjectRef("../outside", 1)
        with self.assertRaises(SnapshotError):
            ObjectRef(ref.sha256, True)

    def test_failed_publication_leaves_no_partial_object(self):
        with patch("contextcanon.snapshot_engine.os.link", side_effect=OSError("unavailable")):
            with self.assertRaisesRegex(SnapshotError, "Cannot publish"):
                self.store.put(b"payload")
        self.assertEqual([], list((self.root / "objects").glob("*/*")))
        self.assertEqual(b"payload", self.store.read(self.store.put(b"payload")))

    def test_redirected_store_path_rejected(self):
        other = self.root / "other"
        other.mkdir()
        try:
            (self.root / "objects").symlink_to(other, target_is_directory=True)
        except OSError:
            self.skipTest("Symlinks unavailable")
        with self.assertRaisesRegex(SnapshotError, "Redirected"):
            self.store.put(b"payload")
        self.assertEqual([], list(other.iterdir()))


if __name__ == "__main__":
    unittest.main()
