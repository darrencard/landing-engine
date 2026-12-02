#!/usr/bin/env python3
"""The match test (step 2 of the one-engine plan): did-it-land's own script and this package, on the same inputs.

For every bet in every input it compares the status word, and also the whole bet read (reason, figures, flags,
next step) with only computed_by left out. A difference prints with both values; nothing is resolved here.

Inputs, all from a did-it-land checkout (and the Acme record in a landing-loop checkout, when given):
  evals/fixtures/acme/bundle.json                the read fixture
  evals/fixtures/acme-csv/                       the CSV fixture, built into a bundle by did-it-land's from_csv.py
  examples/acme/bundle.json with --loop          the Acme sample, reading the committed loop record
  <landing-loop>/examples/acme/landing/*.json    the Acme record's committed landed.status

Usage, from the repository root:
  python3 tools/match_test.py ~/did-it-land [~/landing-loop] [--json]

did-it-land runs as its own command line in a copy of each input, so nothing in either checkout is written.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from landing_engine import status  # noqa: E402


def did_it_land(skill: Path, bundle: Path, loop_dir: Path | None) -> dict:
    """did-it-land's read, as its own command line prints it. Run on a copy, since --loop writes the record."""
    cmd = [sys.executable, str(skill / "skills/did-it-land/scripts/did_it_land.py"), "read", str(bundle), "--json"]
    if loop_dir is not None:
        cmd += ["--loop", str(loop_dir)]
    done = subprocess.run(cmd, capture_output=True, text=True, check=True)  # noqa: S603  (fixed arguments)
    return json.loads(done.stdout)


def engine(bundle: Path, loop_dir: Path | None) -> dict:
    return json.loads(json.dumps(status.read(bundle, loop_dir)))


def compare(name: str, ours: dict, theirs: dict) -> list[dict]:
    rows = []
    for a, b in zip(theirs["bets"], ours["bets"], strict=True):
        same_read = a == b
        rows.append(
            {
                "input": name,
                "bet": a["id"] or a["slug"],
                "name": a["name"],
                "did_it_land": a["status"] or "not read",
                "engine": b["status"] or "not read",
                "status_match": a["status"] == b["status"],
                "read_match": same_read,
                "differs_in": sorted(k for k in a if a.get(k) != b.get(k)),
            }
        )
    for key in ("counts", "as_of", "company", "illustrative"):
        if ours[key] != theirs[key]:
            row = {"input": name, "bet": f"(top-level {key})", "name": "", "did_it_land": str(theirs[key]), "engine": str(ours[key])}
            rows.append({**row, "status_match": False, "read_match": False, "differs_in": [key]})
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description="did-it-land against landing_engine, bet by bet.")
    ap.add_argument("did_it_land", help="a did-it-land checkout")
    ap.add_argument("landing_loop", nargs="?", help="a landing-loop checkout, for the Acme record")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    skill = Path(args.did_it_land).expanduser().resolve()
    rows: list[dict] = []
    with tempfile.TemporaryDirectory() as d:
        work = Path(d)
        # 1. The read fixture.
        shutil.copytree(skill / "evals/fixtures/acme", work / "fixture")
        b = work / "fixture/bundle.json"
        rows += compare("evals/fixtures/acme", engine(b, None), did_it_land(skill, b, None))
        # 2. The CSV fixture, built by did-it-land's own converter (the read fixture's briefs sit beside it).
        shutil.copytree(skill / "evals/fixtures/acme-csv", work / "csv")
        shutil.copytree(skill / "evals/fixtures/acme/briefs", work / "csv/briefs")
        conv = [sys.executable, str(skill / "skills/did-it-land/scripts/from_csv.py"), str(work / "csv/metrics.csv"), str(work / "csv/bets.csv")]
        conv += ["--as-of", "2026-11-26T09:00:00Z", "--company", "Acme", "--illustrative", "-o", str(work / "csv/bundle.json")]
        subprocess.run(conv, capture_output=True, text=True, check=True)  # noqa: S603  (fixed arguments)
        b = work / "csv/bundle.json"
        rows += compare("evals/fixtures/acme-csv", engine(b, None), did_it_land(skill, b, None))
        # 3. The Acme sample with its loop record. The engine reads first (it never writes), then did-it-land reads
        #    the same record before it writes its landed key, so both read the record as committed.
        shutil.copytree(skill / "examples/acme", work / "sample")
        ours = engine(work / "sample/bundle.json", work / "sample")
        theirs = did_it_land(skill, work / "sample/bundle.json", work / "sample")
        rows += compare("examples/acme (with --loop)", ours, theirs)
        # 4. The Acme record in landing-loop: its committed landed.status against the engine's read of the same bet.
        if args.landing_loop:
            loop_root = Path(args.landing_loop).expanduser().resolve() / "examples/acme"
            for p in sorted((loop_root / "landing").glob("*.json")):
                committed = json.loads(p.read_text(encoding="utf-8"))
                bet = next((x for x in ours["bets"] if x["slug"] == committed["bet"]), None)
                word = (committed.get("landed") or {}).get("status")
                rows.append(
                    {
                        "input": f"landing-loop examples/acme/landing/{p.name}",
                        "bet": committed["bet"],
                        "name": bet["name"] if bet else "",
                        "did_it_land": f"{word} (committed, {committed['landed'].get('computed_by')})",
                        "engine": (bet or {}).get("status") or "not read",
                        "status_match": bool(bet) and bet["status"] == word,
                        "read_match": None,
                        "differs_in": [],
                    }
                )
    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        print("| Input | Bet | did-it-land | engine | Status | Whole read |")
        print("|---|---|---|---|---|---|")
        for r in rows:
            whole = "n/a" if r["read_match"] is None else "same" if r["read_match"] else "differs: " + ", ".join(r["differs_in"])
            print(f"| {r['input']} | {r['bet']} {r['name']} | {r['did_it_land']} | {r['engine']} | {'match' if r['status_match'] else 'DIFFERENT'} | {whole} |")
        n = len(rows)
        print(f"\n{sum(r['status_match'] for r in rows)} of {n} status words match.")
    return 0 if all(r["status_match"] for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
