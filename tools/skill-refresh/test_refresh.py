"""Offline regression tests. Run with python -I tools/skill-refresh/test_refresh.py."""

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    "refresh", Path(__file__).with_name("refresh.py")
)
r = importlib.util.module_from_spec(spec)
sys.dont_write_bytecode = True
spec.loader.exec_module(r)


class RefreshTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name).resolve()
        ctx = patch.multiple(
            r,
            HOME=home,
            STATE=home / ".agents/billcraft-portable",
            ROOT=home / "project",
        )
        ctx.start()
        self.addCleanup(ctx.stop)
        self.name = "dart-add-unit-test/SKILL.md"
        self.targets = [
            home / d / self.name for d in (".agents/skills", ".claude/skills")
        ]

    def sync(self, data, status="fresh"):
        report = {"warnings": [], "protected": []}
        r.activate({"dart": ("rev", {self.name: data}, status)}, report)
        return report

    def test_upgrade_and_local_edit(self):
        custom = r.ROOT / ".agents/skills/billcraft-ui/SKILL.md"
        r.atomic(custom, b"mine")
        self.assertEqual(self.sync(b"v1")["updated"], 2)
        self.assertEqual(self.sync(b"v1")["updated"], 0)
        self.targets[0].write_bytes(b"changed")
        self.assertEqual(len(self.sync(b"v2")["protected"]), 1)
        self.assertEqual([p.read_bytes() for p in self.targets], [b"changed", b"v2"])
        self.assertEqual(custom.read_bytes(), b"mine")
        self.assertEqual(self.sync(b"old", "cached")["updated"], 0)
        self.assertEqual(self.targets[1].read_bytes(), b"v2")

    def test_foreign_installation(self):
        r.atomic(self.targets[0], b"custom")
        self.assertEqual(len(self.sync(b"upstream")["protected"]), 1)
        self.assertEqual(self.targets[0].read_bytes(), b"custom")
        with self.assertRaises(ValueError):
            r.confined(r.ROOT / "file")

    def test_rollback(self):
        self.sync(b"one")
        write = r.atomic

        def fail(path, data):
            if path == self.targets[1]:
                raise OSError("interrupted")
            write(path, data)

        with patch.object(r, "atomic", fail), self.assertRaises(OSError):
            self.sync(b"two")
        self.assertEqual([p.read_bytes() for p in self.targets], [b"one", b"one"])

    def test_metadata(self):
        doc = b"---\nname: demo\ndescription: test\n---\n" + b"Example " + b"x" * 100
        r.validate("demo", doc + b" `!`")
        for bad in [
            doc + b" !`command`",
            doc.replace(b"name:", b"hooks: {}\nname:"),
            doc.replace(b"demo", b"other"),
        ]:
            with self.assertRaises(ValueError):
                r.validate("demo", bad)


if __name__ == "__main__":
    unittest.main()
