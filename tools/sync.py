#!/usr/bin/env python3
"""Copy landing_engine/ into a skill at this checkout's commit, and pin every file by hash in the skill's manifest.

Usage, from this repository's root:
  python3 tools/sync.py <skill folder>            e.g. ~/did-it-land/skills/did-it-land

It replaces <skill folder>/scripts/landing_engine/ with this checkout's landing_engine/*.py and writes the
"landing-engine" entry of <skill folder>/VENDORED.json: repository, commit, version, rule, and each file's source
path and sha256. Other entries in the manifest are kept as found. The skill's own test checks every hash.

It refuses when landing_engine/ has uncommitted changes, so the pinned commit is always the code that was copied.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "landing_engine"
REPOSITORY = "https://github.com/darrencard/landing-engine"
KEY = "landing-engine"
RULE = "Copied unchanged by landing-engine tools/sync.py. Never edit these files here; run the sync again from a newer commit."
DEST = "scripts/landing_engine"


def _git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=True).stdout.strip()  # noqa: S603, S607  (fixed arguments)


def _version() -> str:
    for line in (PACKAGE / "__init__.py").read_text(encoding="utf-8").splitlines():
        if line.startswith("__version__"):
            return line.split("=", 1)[1].strip().strip('"')
    raise SystemExit("sync: no __version__ in landing_engine/__init__.py.")


def sync(skill: Path, commit: str) -> dict:
    """Copy the package into skill/scripts/landing_engine and return the manifest entry. Writes the manifest."""
    if not (skill / "SKILL.md").is_file():
        raise SystemExit(f"sync: {skill} has no SKILL.md. Pass the skill folder, e.g. <repo>/skills/<name>.")
    dest = skill / DEST
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    files = {}
    for src in sorted(PACKAGE.glob("*.py")):
        shutil.copyfile(src, dest / src.name)
        files[f"{DEST}/{src.name}"] = {"from": f"landing_engine/{src.name}", "sha256": hashlib.sha256(src.read_bytes()).hexdigest()}
    entry = {"repository": REPOSITORY, "commit": commit, "version": _version(), "rule": RULE, "files": files}
    manifest_path = skill / "VENDORED.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    manifest[KEY] = entry
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return entry


def main() -> int:
    ap = argparse.ArgumentParser(description="Copy landing_engine/ into a skill and pin it by hash in the skill's VENDORED.json.")
    ap.add_argument("skill", help="the skill folder, holding SKILL.md and scripts/")
    args = ap.parse_args()
    if _git("status", "--porcelain", "--", "landing_engine"):
        raise SystemExit("sync: landing_engine/ has uncommitted changes. Commit them first, so the pin names the code copied.")
    entry = sync(Path(args.skill).expanduser().resolve(), _git("rev-parse", "HEAD"))
    print(f"sync: copied {len(entry['files'])} files at {entry['commit'][:7]} (landing-engine {entry['version']}) into {args.skill}/{DEST}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
