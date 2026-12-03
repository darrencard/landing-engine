# Changelog

## 0.1.1 (2026-12-02)

- `record.load_at` and `record.write_at`: the same load and write for a record at an explicit path, for a skill that names its records folder itself (spec-auditor's `--landing`). `load` and `write` now call them; their behaviour is unchanged.
- `tools/sync.py`: copies the package into a skill and pins it by commit and sha256 in the skill's `VENDORED.json` (step 3 of the one-engine plan). No change to the package.

## 0.1.0 (2026-12-02)

First release: step 1 of the one-engine plan (dacard-os `plans/one-engine-python-2026-12.md`).

- `landing_engine.brief`: the landing brief parser, moved from product-engineering-update `skills/landing-brief/scripts/landing_brief.py` (v0.11.1). Same format, same messages, same tests.
- `landing_engine.record`: the loop record. One key per skill, every other key kept as found, the read order from landing-loop CONTRACT.md enforced by `upstream()`.
- `landing_engine.checks` and `landing_engine.status`: landed, watch or stalled, moved unchanged from did-it-land (v0.3.6), with its tests. `time_to_land`, ported from Throughline.
- `python3 -m landing_engine status | brief | time-to-land`, printing JSON.
- `tools/match_test.py` and MATCH-TEST.md: did-it-land and the engine give the same status for every bet in did-it-land's fixtures and the Acme record.
