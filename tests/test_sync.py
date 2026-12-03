"""tools/sync.py: the package lands in the skill unchanged, pinned by hash, and other manifest entries are kept."""

import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("sync", ROOT / "tools" / "sync.py")
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)


class Sync(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.skill = Path(self.tmp.name) / "skills" / "demo"
        (self.skill / "scripts").mkdir(parents=True)
        (self.skill / "SKILL.md").write_text("---\nname: demo\n---\n", encoding="utf-8")
        (self.skill / "VENDORED.json").write_text(json.dumps({"landing-loop": {"commit": "a" * 40, "files": {}}}), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_copies_every_module_and_pins_each_hash(self):
        entry = sync.sync(self.skill, "b" * 40)
        names = sorted(p.name for p in (ROOT / "landing_engine").glob("*.py"))
        self.assertEqual(sorted(p.name for p in (self.skill / "scripts/landing_engine").iterdir()), names)
        for rel, info in entry["files"].items():
            self.assertEqual(hashlib.sha256((self.skill / rel).read_bytes()).hexdigest(), info["sha256"])
            self.assertEqual((self.skill / rel).read_bytes(), (ROOT / info["from"]).read_bytes())

    def test_keeps_other_entries_and_records_the_commit(self):
        sync.sync(self.skill, "b" * 40)
        manifest = json.loads((self.skill / "VENDORED.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["landing-loop"]["commit"], "a" * 40)
        self.assertEqual(manifest["landing-engine"]["commit"], "b" * 40)
        self.assertEqual(manifest["landing-engine"]["version"], sync._version())

    def test_a_second_sync_removes_files_the_package_dropped(self):
        stale = self.skill / "scripts/landing_engine/old.py"
        stale.parent.mkdir(parents=True)
        stale.write_text("", encoding="utf-8")
        sync.sync(self.skill, "b" * 40)
        self.assertFalse(stale.exists())

    def test_refuses_a_folder_that_is_not_a_skill(self):
        with self.assertRaises(SystemExit):
            sync.sync(Path(self.tmp.name), "b" * 40)


if __name__ == "__main__":
    unittest.main()
