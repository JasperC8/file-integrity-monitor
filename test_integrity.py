import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import integrity as app


class Tests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "sample"
        self.root.mkdir()
        self.snapshot = Path(temp.name) / "snapshot.json"

    def test_demo(self):
        self.assertEqual(app.demo(), {"scanned": 3, "unchanged": 1, "added": ["new.txt"],
                                     "modified": ["settings.txt"], "deleted": ["old.txt"]})

    def test_empty(self):
        self.assertEqual(app.scan(self.root), {})

    def test_nested_binary(self):
        (self.root / "sub").mkdir()
        (self.root / "sub" / "x").write_bytes(b"\xff\x00")
        self.assertEqual(len(app.scan(self.root)["sub/x"]), 64)

    def test_unchanged(self):
        (self.root / "x").write_bytes(b"abc")
        app.baseline(self.root, self.snapshot)
        self.assertEqual(app.check(self.root, self.snapshot)["unchanged"], 1)

    def test_same_length_edit(self):
        path = self.root / "x"
        path.write_bytes(b"abc")
        app.baseline(self.root, self.snapshot)
        path.write_bytes(b"abd")
        self.assertEqual(app.check(self.root, self.snapshot)["modified"], ["x"])

    def test_sorted_additions(self):
        self.assertEqual(app.compare({}, {"z": 1, "a": 2})["added"], ["a", "z"])

    def test_deletion(self):
        self.assertEqual(app.compare({"a": 1}, {})["deleted"], ["a"])

    def test_no_overwrite(self):
        app.baseline(self.root, self.snapshot)
        with self.assertRaises(FileExistsError):
            app.baseline(self.root, self.snapshot)

    def test_external_baseline(self):
        with self.assertRaises(ValueError):
            app.baseline(self.root, self.root / "baseline.json")

    def test_wrong_directory(self):
        app.baseline(self.root, self.snapshot)
        with self.assertRaises(ValueError):
            app.check(self.root.parent, self.snapshot)

    def test_bad_snapshot(self):
        self.snapshot.write_text("{}", encoding="utf-8")
        with self.assertRaises(ValueError):
            app.check(self.root, self.snapshot)

    def test_missing_root(self):
        with self.assertRaises(ValueError):
            app.scan(self.root / "missing")


if __name__ == "__main__":
    unittest.main()
