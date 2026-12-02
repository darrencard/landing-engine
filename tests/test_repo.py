"""House rules for every file: wording, the standard library only, no network code, versions that agree."""

import ast
import json
import re
import sys
import tomllib
import unittest

from _path import ROOT

# isort: split
import landing_engine

PACKAGE = ROOT / "landing_engine"
TEXT = [p for p in ROOT.rglob("*") if p.is_file() and p.suffix in {".md", ".py", ".json", ".toml", ".yml", ".txt"} and not {".git", ".ruff_cache"} & set(p.parts)]
BANNED = re.compile(r"\b(AI-powered|unlock|supercharge|seamless|robust|get started)\b", re.I)
NETWORK = {"socket", "urllib", "http", "requests", "subprocess", "pickle", "ctypes", "ssl", "ftplib", "smtplib"}


class Wording(unittest.TestCase):
    def test_no_em_or_en_dashes(self):
        for p in TEXT:
            text = p.read_text(encoding="utf-8")
            self.assertNotIn(chr(0x2014), text, p)
            self.assertNotIn(chr(0x2013), text, p)

    def test_no_banned_words(self):
        for p in TEXT:
            if p.name == "test_repo.py":
                continue
            m = BANNED.search(p.read_text(encoding="utf-8"))
            self.assertIsNone(m, f"{p}: {m and m.group(0)}")

    def test_fixtures_are_marked_illustrative(self):
        bundle = json.loads((ROOT / "tests/fixtures/acme/bundle.json").read_text(encoding="utf-8"))
        self.assertTrue(bundle["illustrative"])
        self.assertEqual(bundle["company"], "Acme")
        for m in bundle["metrics"].values():
            self.assertTrue(m["source"].startswith("Illustrative"))
        for p in (ROOT / "tests/fixtures").rglob("*.md"):
            self.assertIn("Illustrative", p.read_text(encoding="utf-8"), p)


class StandardLibraryOnly(unittest.TestCase):
    def test_the_package_imports_only_the_standard_library_and_itself(self):
        for p in PACKAGE.glob("*.py"):
            for node in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
                names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module] if isinstance(node, ast.ImportFrom) and node.level == 0 else []
                for name in names:
                    top = name.split(".")[0]
                    self.assertTrue(top == "__future__" or top in sys.stdlib_module_names, f"{p.name}: {name}")
                    self.assertNotIn(top, NETWORK, f"{p.name}: {name}")

    def test_no_eval_exec_or_shell(self):
        for p in PACKAGE.glob("*.py"):
            self.assertIsNone(re.search(r"\b(eval|exec|__import__)\(|os\.system", p.read_text(encoding="utf-8")), p.name)


class Versions(unittest.TestCase):
    def test_versions_agree(self):
        project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
        self.assertEqual(project["version"], landing_engine.__version__)
        self.assertEqual(project["dependencies"], [])
        self.assertIn(f"## {landing_engine.__version__}", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))

    def test_the_version_check_comes_first(self):
        text = (PACKAGE / "__init__.py").read_text(encoding="utf-8")
        self.assertIn("needs Python 3.11 or later; try python3.12", text)
        self.assertLess(text.index("if sys.version_info < (3, 11)"), text.index("__version__ ="))


if __name__ == "__main__":
    unittest.main()
