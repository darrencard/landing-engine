# landing-engine

One Python package that computes the Landing Loop's shared figures: the landing brief, the loop record, and whether a bet landed. The loop skills copy it in at a pinned commit; landing-loop-runner and Throughline call its command line and read JSON.

Python 3.11 or later, standard library only, no install step. MIT licence.

## What is in it

| Module | What it does | Moved from |
|---|---|---|
| `landing_engine.brief` | Parses the landing brief (problem, definition of good, non-goals, cost budget, the line, who decides) and drafts the project update it implies | product-engineering-update `skills/landing-brief/scripts/landing_brief.py` (v0.11.1) |
| `landing_engine.record` | Reads and writes `landing/<bet>.json`: one key per skill, every other key kept as found, and a skill reads only the keys before its own | did-it-land `scripts/loop.py` (v0.3.6), plus the read order in landing-loop `CONTRACT.md` |
| `landing_engine.checks` | The checks behind a post-launch read: noise, source health, coupling, integrity | did-it-land `scripts/checks.py` (v0.3.6) |
| `landing_engine.status` | landed, watch or stalled from the brief's bar and date, and time to land | did-it-land `scripts/did_it_land.py` (v0.3.6); time to land from Throughline |

Status words are landed, watch and stalled, and only `status` sets them. The rule is did-it-land's; the TypeScript `deriveMetricStatus` it replaces ignored the brief's date.

## Command line

```bash
python3 -m landing_engine status tests/fixtures/acme/bundle.json
```

Prints the read as JSON: each bet's status, reason, figures (each with its source), flags and next step. Other commands:

- `status bundle.json --loop DIR` reads each bet's loop record for context; add `--write` to write the `landed` key.
- `brief check project.md` parses a brief or lists every problem with it.
- `brief update project.md --current 46 --prior 41 --json` drafts the project update.
- `time-to-land history.json --type instrument` gives the median cycles to land, or `null` with no landed samples.

A bad input exits non-zero with every problem named.

## Copying it into a skill

```bash
python3 tools/sync.py ~/did-it-land/skills/did-it-land
```

Copies `landing_engine/` into the skill's `scripts/landing_engine/` and pins this checkout's commit, version and each file's sha256 under `landing-engine` in the skill's `VENDORED.json`. It refuses when `landing_engine/` has uncommitted changes. The skill imports `from landing_engine import status` and its own test checks every hash.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

The tests were carried over from where each computation lived. Sample data is the invented company Acme and is marked illustrative. `tools/match_test.py` runs did-it-land's own script and this package side by side; the result is in [MATCH-TEST.md](MATCH-TEST.md).
