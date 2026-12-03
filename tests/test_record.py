"""The loop record. LoopRecord is carried over from did-it-land evals/test_loop_live_html.py (its Markdown and page
assertions stay in the skill); ReadOrder and OneKey are new, for the rules in landing-loop CONTRACT.md."""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from _path import FIXTURE, FIXTURES, cli

# isort: split
from landing_engine import record as loop
from landing_engine import status


def copy_fixture(d: Path) -> Path:
    shutil.copytree(FIXTURE.parent, d / "acme")
    return d / "acme" / "bundle.json"


class LoopRecord(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.bundle = copy_fixture(self.d)
        self.work = self.d / "work"

    def tearDown(self):
        self.tmp.cleanup()

    def record(self, slug):
        return json.loads(loop.path_for(self.work, slug).read_text(encoding="utf-8"))

    def run_read(self):
        result = status.read(self.bundle, self.work)
        status.write_loop(result, self.work)
        return result

    def test_new_records_for_read_bets_only(self):
        self.run_read()
        names = sorted(p.stem for p in (self.work / "landing").glob("*.json"))
        self.assertEqual(len(names), 7)
        self.assertNotIn("customer-portal-redesign", names)
        r = self.record("quote-drafting-assistant")
        self.assertEqual(r["schema"], "landing-loop/1")
        self.assertEqual(r["landed"]["status"], "landed")
        self.assertEqual(len(r["brief"]["sha256"]), 64)

    def test_every_figure_has_the_loop_shape(self):
        self.run_read()
        for p in (self.work / "landing").glob("*.json"):
            for name, f in json.loads(p.read_text(encoding="utf-8"))["landed"]["figures"].items():
                self.assertEqual(set(f), {"value", "unit", "source", "window", "as_of"}, f"{p.name} {name}")
                self.assertTrue(f["source"], f"{p.name} {name}")
                self.assertEqual(set(f["window"]), {"from", "to"})

    def test_other_keys_are_kept_exactly(self):
        self.run_read()
        p = loop.path_for(self.work, "invoice-chasing")
        r = json.loads(p.read_text(encoding="utf-8"))
        r["spec"] = {"verdict": "ready", "note": "kept as is"}
        r["portfolio"] = {"rank": 2}
        r["future_key"] = [1, 2, 3]
        p.write_text(json.dumps(r), encoding="utf-8")
        self.run_read()
        after = self.record("invoice-chasing")
        for key in ("spec", "portfolio", "future_key", "brief", "schema", "bet"):
            self.assertEqual(after[key], r[key])
        self.assertEqual(after["landed"]["status"], "watch")

    def test_evals_and_cost_are_context_and_cost_over_budget_is_flagged(self):
        self.run_read()
        p = loop.path_for(self.work, "quote-drafting-assistant")
        r = json.loads(p.read_text(encoding="utf-8"))
        src = "Illustrative eval-kit run"
        r["evals"] = {"pass_rate": loop.figure(0.91, "share", src, "2026-11-01", "2026-11-20", "2026-11-20")}
        fig = loop.figure(12000, "tokens per task", "Illustrative usage export", "2026-11-01", "2026-11-20", "2026-11-20")
        budget = loop.figure(9000, "tokens per task", "landing brief", "2026-11-01", "2026-11-20", "2026-11-20")
        share = loop.figure(0.3333, "share over budget", "cost-budget-check", "2026-11-01", "2026-11-20", "2026-11-20")
        line = {"actual": fig, "budget": budget, "against_budget": share, "budget_status": "over budget"}
        r["cost"] = {"tool": "cost-budget-check 0.3.1", "budget_status": "over budget", "lines": {"tokens_per_task": line}}
        p.write_text(json.dumps(r), encoding="utf-8")
        b = next(b for b in self.run_read()["bets"] if b["id"] == "B1")
        self.assertEqual(b["status"], "landed")  # context never changes the call
        self.assertEqual(b["context"]["evals"][0]["value"], 0.91)
        self.assertNotIn("cost", b["context"])  # cited whole by the cost check, never re-listed
        self.assertIn("over-cost-budget", {f["code"] for f in b["flags"]})
        self.assertEqual(b["cost"]["budget_status"], "over budget")
        self.assertIn("given cost is over budget", b["next_step"])
        self.assertEqual(b["cost"]["lines"][0]["share"], "33% over")

    def test_the_cost_word_is_cited_never_recomputed(self):
        # The record says within budget although the actual is above the budget: the read prints the record's word.
        self.run_read()
        p = loop.path_for(self.work, "quote-drafting-assistant")
        r = json.loads(p.read_text(encoding="utf-8"))
        fig = loop.figure(12000, "tokens per task", "Illustrative usage export", "2026-11-01", "2026-11-20", "2026-11-20")
        r["cost"] = {
            "tool": "cost-budget-check 0.3.1",
            "budget_status": "within budget",
            "lines": {"tokens_per_task": {"actual": fig, "budget": fig, "budget_status": "within budget"}},
        }
        p.write_text(json.dumps(r), encoding="utf-8")
        b = next(b for b in self.run_read()["bets"] if b["id"] == "B1")
        self.assertEqual(b["cost"]["budget_status"], "within budget")
        self.assertNotIn("over-cost-budget", {f["code"] for f in b["flags"]})
        self.assertTrue(b["next_step"].endswith("given cost is within budget."))

    def test_a_cost_key_without_a_budget_word_reads_not_checked(self):
        self.run_read()
        p = loop.path_for(self.work, "quote-drafting-assistant")
        r = json.loads(p.read_text(encoding="utf-8"))
        r["cost"] = {"tokens_per_task": loop.figure(12000, "tokens per task", "Illustrative usage export", "2026-11-01", "2026-11-20", "2026-11-20")}
        p.write_text(json.dumps(r), encoding="utf-8")
        b = next(b for b in self.run_read()["bets"] if b["id"] == "B1")
        self.assertEqual(b["cost"]["text"], "cost not checked: run cost-budget-check")
        self.assertTrue(b["next_step"].endswith("decide whether to scale the bet."))

    def test_a_brief_edited_after_the_record_opened_holds_landed(self):
        self.run_read()
        brief = self.d / "acme" / "briefs" / "quote-drafting.md"
        brief.write_text(brief.read_text(encoding="utf-8").replace("**Bar:** 40%", "**Bar:** 35%"), encoding="utf-8")
        b = next(b for b in status.read(self.bundle, self.work)["bets"] if b["id"] == "B1")
        self.assertEqual(b["status"], "watch")
        self.assertIn("brief-changed", {f["code"] for f in b["flags"]})

    def test_a_foreign_record_is_refused_and_left_alone(self):
        p = loop.path_for(self.work, "payment-links")
        p.parent.mkdir(parents=True)
        p.write_text(json.dumps({"schema": "something-else/9"}), encoding="utf-8")
        with self.assertRaises(status.BundleError):
            status.read(self.bundle, self.work)
        self.assertEqual(json.loads(p.read_text(encoding="utf-8")), {"schema": "something-else/9"})

    def test_cli_writes_records_only_when_asked(self):
        read_only = cli("status", str(self.bundle), "--loop", str(self.work))
        self.assertEqual(read_only.returncode, 0, read_only.stderr)
        self.assertFalse((self.work / "landing").exists())
        done = cli("status", str(self.bundle), "--loop", str(self.work), "--write", "--bet", "mobile-job-scheduler")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual([p.stem for p in (self.work / "landing").glob("*.json")], ["mobile-job-scheduler"])
        self.assertIn("--loop", cli("status", str(self.bundle), "--write").stderr)


class ReadOrder(unittest.TestCase):
    RECORD = {"schema": "landing-loop/1", "bet": "b", "brief": {"path": "b.md"}, **{k: {"from": k} for k in loop.ORDER}, "future_key": 1}

    def test_a_skill_reads_only_keys_before_its_own(self):
        seen = loop.upstream(self.RECORD, "landed")
        self.assertEqual(list(seen), ["schema", "bet", "brief", "portfolio", "decisions", "spec", "release", "cost", "evals"])
        self.assertEqual(list(loop.upstream(self.RECORD, "portfolio")), ["schema", "bet", "brief"])
        self.assertEqual(loop.upstream(None, "landed"), {})

    def test_a_later_key_never_reaches_the_status_read(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_fixture(Path(d))
            work = Path(d) / "work"
            status.write_loop(status.read(bundle, work), work)
            p = loop.path_for(work, "quote-drafting-assistant")
            r = json.loads(p.read_text(encoding="utf-8"))
            # evals written after landed in the file, and a later key holding an eval-shaped figure: only evals counts.
            r["signals"] = {"evals": {"pass_rate": loop.figure(0.1, "share", "later skill", None, None, "2026-11-20")}}
            r["evals"] = {"pass_rate": loop.figure(0.91, "share", "Illustrative eval-kit run", None, None, "2026-11-20")}
            p.write_text(json.dumps(r), encoding="utf-8")
            b = next(b for b in status.read(bundle, work)["bets"] if b["id"] == "B1")
            self.assertEqual(b["context"], {"evals": [{"name": "pass_rate", "value": 0.91, "unit": "share", "source": "Illustrative eval-kit run", "as_of": "2026-11-20"}]})

    def test_an_unknown_key_is_refused(self):
        with self.assertRaises(loop.RecordError):
            loop.upstream(self.RECORD, "future_key")


class OneKey(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.work = Path(self.tmp.name)
        self.brief = self.work / "briefs" / "b.md"
        self.brief.parent.mkdir()
        self.brief.write_text("## Landing brief\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_new_record_gets_schema_bet_and_a_relative_brief(self):
        loop.write(self.work, "b", "spec", {"verdict": "ready"}, self.brief)
        r = json.loads(loop.path_for(self.work, "b").read_text(encoding="utf-8"))
        self.assertEqual(list(r), ["schema", "bet", "brief", "spec"])
        self.assertEqual(r["brief"]["path"], "briefs/b.md")

    def test_writing_only_changes_its_own_key_and_keeps_the_rest_byte_for_byte(self):
        loop.write(self.work, "b", "landed", {"status": "watch"}, self.brief)
        loop.write(self.work, "b", "cost", {"budget_status": "within budget"})
        before = json.loads(loop.path_for(self.work, "b").read_text(encoding="utf-8"))
        loop.write(self.work, "b", "landed", {"status": "landed"})
        after = json.loads(loop.path_for(self.work, "b").read_text(encoding="utf-8"))
        self.assertEqual(list(after), list(before))  # an existing key is replaced where it stands
        self.assertEqual({k: v for k, v in after.items() if k != "landed"}, {k: v for k, v in before.items() if k != "landed"})
        self.assertEqual(after["landed"], {"status": "landed"})

    def test_a_new_key_goes_last_or_in_its_place_in_order(self):
        loop.write(self.work, "b", "landed", {}, self.brief)
        loop.write(self.work, "b", "cost", {})
        self.assertEqual(list(loop.load(self.work, "b"))[3:], ["landed", "cost"])
        loop.write(self.work, "b", "spec", {}, in_order=True)
        self.assertEqual(list(loop.load(self.work, "b"))[3:], ["spec", "landed", "cost"])

    def test_only_loop_keys_are_written_and_figures_need_a_source(self):
        with self.assertRaises(loop.RecordError):
            loop.write(self.work, "b", "brief", {})
        with self.assertRaises(loop.RecordError):
            loop.figure(1, "number", "", None, None, "2026-11-26")
        self.assertFalse(loop.path_for(self.work, "b").exists())

    def test_a_record_for_another_bet_is_refused(self):
        p = loop.path_for(self.work, "b")
        p.parent.mkdir(parents=True)
        p.write_text(json.dumps({"schema": "landing-loop/1", "bet": "other"}), encoding="utf-8")
        with self.assertRaises(loop.RecordError):
            loop.write(self.work, "b", "spec", {})
        self.assertEqual(json.loads(p.read_text(encoding="utf-8"))["bet"], "other")

    def test_slug(self):
        self.assertEqual(loop.slug("Quote drafting assistant"), "quote-drafting-assistant")
        with self.assertRaises(loop.RecordError):
            loop.slug("!!!")


class AcmeSample(unittest.TestCase):
    """did-it-land's committed Acme record (examples/acme, v0.3.6), rebuilt by the engine byte for byte."""

    def test_the_engine_writes_did_it_lands_record_byte_for_byte(self):
        src = FIXTURES / "acme-sample"
        with tempfile.TemporaryDirectory() as d:
            work = Path(d) / "acme"
            shutil.copytree(src, work)
            (work / "landing").mkdir()
            shutil.copy(work / "upstream" / "quote-drafting.json", work / "landing" / "quote-drafting.json")
            result = status.read(work / "bundle.json", work, computed_by="did-it-land 0.3.6")
            status.write_loop(result, work, "quote-drafting")
            self.assertEqual((work / "landing" / "quote-drafting.json").read_bytes(), (src / "expected-quote-drafting.json").read_bytes())


class WriteAt(unittest.TestCase):
    """write_at and load_at: the same rules for a record at an explicit path."""

    def test_writes_any_records_folder_and_keeps_other_keys(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "records" / "quote-drafting.json"
            loop.write_at(p, "quote-drafting", "spec", {"verdict": "pass"})
            self.assertEqual(json.loads(p.read_text(encoding="utf-8")), {"schema": "landing-loop/1", "bet": "quote-drafting", "spec": {"verdict": "pass"}})
            loop.write_at(p, "quote-drafting", "landed", {"status": "watch"})
            loop.write_at(p, "quote-drafting", "spec", {"verdict": "hold"})
            self.assertEqual(list(json.loads(p.read_text(encoding="utf-8"))), ["schema", "bet", "spec", "landed"])

    def test_refuses_a_record_for_another_bet(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "quote-drafting.json"
            p.write_text(json.dumps({"schema": "landing-loop/1", "bet": "other"}), encoding="utf-8")
            with self.assertRaises(loop.RecordError):
                loop.write_at(p, "quote-drafting", "spec", {})

    def test_write_is_write_at_on_the_landing_path(self):
        with tempfile.TemporaryDirectory() as t:
            a, b = Path(t) / "a", Path(t) / "b"
            loop.write(a, "x", "spec", {"v": 1})
            loop.write_at(loop.path_for(b, "x"), "x", "spec", {"v": 1})
            self.assertEqual(loop.path_for(a, "x").read_bytes(), loop.path_for(b, "x").read_bytes())


if __name__ == "__main__":
    unittest.main()
