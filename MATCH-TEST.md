# Match test: did-it-land against landing-engine (2 Dec 2026)

**Result: same status for every bet. 24 of 24 status words match, with no difference.** Step 2 of the one-engine plan (dacard-os `plans/one-engine-python-2026-12.md`), the gate for step 3.

| | |
|---|---|
| Bets checked | 24 reads: 8 bets in the read fixture, the same 8 built from the CSV fixture, 7 in the Acme sample read with its loop record, and the committed Acme record in landing-loop |
| Status matches | 24 of 24 |
| Status differences | 0 |
| Whole bet read (reason, figures, flags, next step, due date) | identical for all 23 bet reads; the record has no full read to compare |
| Written `landed` key | did-it-land's committed Acme record rebuilt byte for byte (with `computed_by` set to did-it-land's); landing-loop's Acme `landed` key equal |

Run on: did-it-land d4100b2 (its `skills/` folder is identical to v0.3.6 at 72015d2, the commit pinned in landing-loop's marketplace.json), landing-loop 9caa777, landing-engine 0.1.0. Python 3.12. Reproduce with `python3 tools/match_test.py <did-it-land checkout> <landing-loop checkout>`; it runs did-it-land's own command line on a copy of each input, so neither checkout is written.

| Input | Bet | did-it-land | engine | Status | Whole read |
|---|---|---|---|---|---|
| evals/fixtures/acme | B1 Quote drafting assistant | landed | landed | match | same |
| evals/fixtures/acme | B2 Invoice chasing | watch | watch | match | same |
| evals/fixtures/acme | B3 Mobile job scheduler | stalled | stalled | match | same |
| evals/fixtures/acme | B4 Payment links | watch | watch | match | same |
| evals/fixtures/acme | B5 Automatic reminders | watch | watch | match | same |
| evals/fixtures/acme | B6 SMS reminders | watch | watch | match | same |
| evals/fixtures/acme | B7 Invoice auto-match | watch | watch | match | same |
| evals/fixtures/acme | B8 Customer portal redesign | not read | not read | match | same |
| evals/fixtures/acme-csv | B1 Quote drafting assistant | landed | landed | match | same |
| evals/fixtures/acme-csv | B2 Invoice chasing | watch | watch | match | same |
| evals/fixtures/acme-csv | B3 Mobile job scheduler | stalled | stalled | match | same |
| evals/fixtures/acme-csv | B4 Payment links | watch | watch | match | same |
| evals/fixtures/acme-csv | B5 Automatic reminders | watch | watch | match | same |
| evals/fixtures/acme-csv | B6 SMS reminders | watch | watch | match | same |
| evals/fixtures/acme-csv | B7 Invoice auto-match | watch | watch | match | same |
| evals/fixtures/acme-csv | B8 Customer portal redesign | not read | not read | match | same |
| examples/acme (with --loop) | B1 Quote drafting | landed | landed | match | same |
| examples/acme (with --loop) | B2 Invoice chasing | watch | watch | match | same |
| examples/acme (with --loop) | B3 Job scheduler | stalled | stalled | match | same |
| examples/acme (with --loop) | B4 Payment links | watch | watch | match | same |
| examples/acme (with --loop) | B5 Automatic reminders | watch | watch | match | same |
| examples/acme (with --loop) | B6 SMS reminders | watch | watch | match | same |
| examples/acme (with --loop) | B7 Auto match | watch | watch | match | same |
| landing-loop record | quote-drafting Quote drafting | landed (committed, did-it-land 0.3.6) | landed | match | n/a |

24 of 24 status words match.

## For Darren to decide (none changes a status today)

1. **`computed_by`.** The engine stamps `landing-engine 0.1.0`; did-it-land stamps `did-it-land 0.3.6`. That is the only field that would change in a record. `status.read()` takes `computed_by`, so did-it-land can keep its own stamp at step 3. Keep the skill's name, or switch to the engine's?
2. **Time to land.** did-it-land computes no time to land, so the engine's `time_to_land` is Throughline's `timeToLand` (median cycles per move type, landed moves only), ported with its tests. Is that the definition you want, or should it be days from launch to the first reading past the bar?
3. **A second, simpler status rule remains.** `brief.status_for` (the Leader Report's rule, used by `brief update` and the landing-brief skill) ignores the brief's date; it only appends "the date has passed". did-it-land's rule calls it before the date only. Moving `brief update` to the full rule would change the landing-brief skill's output, which the plan's non-goals rule out.
4. **The record code is not one copy today.** All eight `scripts/loop.py` files differ (sha256 prefixes: bet-portfolio-review e3e5f44e, decision-record 8c627797, spec-auditor dcf0dd23, release-readiness 66fe627b, did-it-land 609a556a, customer-signal-digest e8a357da, postmortem a6959dcf, board-qa-prep 2d98c9c8), and cost-budget-check and eval-kit write the record from their own `landing.py`. The shared core (schema check, one key written, the rest kept, the figure shape) agrees. The engine follows did-it-land. These differences decide whether a skill's output changes when it moves at step 3:

| Behaviour | Skills | Engine |
|---|---|---|
| Where a new key goes | did-it-land, signals, postmortem, board-qa-prep: at the end. release-readiness: before the first later key. decision-record: re-sorts the whole record into the contract order | End by default; `in_order=True` gives release-readiness's rule. decision-record's full re-sort is not offered |
| Record path | spec-auditor and bet-portfolio-review write `<folder>/<bet>.json` (folder is `landing/`); the rest write `<folder>/landing/<bet>.json` | `<folder>/landing/<bet>.json` |
| No record yet | postmortem and board-qa-prep refuse; the rest create one | Creates one |
| Brief changed since the record opened | customer-signal-digest refuses to write; did-it-land flags it and holds a landed call; bet-portfolio-review adds a note | Read via did-it-land's rule (flag and hold) |
| Figure without a source | spec-auditor, postmortem, bet-portfolio-review accept it | Refused |
| Bet name with no letters | bet-portfolio-review names it `bet`; did-it-land refuses | Refused |
| What counts as a figure | postmortem: all five fields; board-qa-prep and did-it-land: value and source; eval-kit adds ledger and interval fields | Value and source |
| Atomic write | bet-portfolio-review, spec-auditor: `mkstemp` then chmod 644; the rest: a fixed `.json.tmp` | Fixed `.json.tmp` |

5. **Read order is now enforced in the status read.** The engine reads the record through `record.upstream(record, "landed")`, so a key after `landed` never reaches the read. did-it-land read the whole record but only used `brief`, `evals` and `cost`, so no output changes (tested in `tests/test_record.py`).
