"""The landing brief parser. Carried over from product-engineering-update evals/test_landed.py (class LandingBrief),
on an Acme copy of the project template."""

import itertools
import json
import re
import tempfile
import unittest
from pathlib import Path

from _path import FIXTURES, cli

# isort: split
from landing_engine import brief as landing_brief

TEMPLATE = (FIXTURES / "project-template.md").read_text(encoding="utf-8")


def brief(**changes: str | None) -> str:
    """The template with parts changed (a value) or removed (None)."""
    text = TEMPLATE
    for key, value in changes.items():
        label = key.replace("_", " ").capitalize() if key != "line" else "The line"
        pattern = re.compile(rf"^- \*\*{re.escape(label)}:\*\* .*\n", re.M | re.I)
        self_line = f"- **{label}:** {value}\n" if value is not None else ""
        text = pattern.sub(lambda _m, s=self_line: s, text)
    return text


def leader_report_status_for(value, prior, target, higher_is_better):
    """The Leader Report's draft.status_for (product-engineering-update v0.11.1), written out so the rule is pinned here."""
    if target is None:
        return "watch"
    if (value >= target) if higher_is_better else (value <= target):
        return "landed"
    if prior is None:
        return "watch"
    return "watch" if ((value > prior) if higher_is_better else (value < prior)) else "stalled"


class LandingBrief(unittest.TestCase):
    def test_the_template_parses_into_its_five_parts(self) -> None:
        b = landing_brief.parse(TEMPLATE)
        self.assertEqual((b.metric, b.bar, b.unit, b.higher_is_better, b.by), ("Activation", 50.0, "%", True, "2026-12-31"))
        self.assertEqual((b.tokens_per_task, b.price_per_token), (12000.0, 0.000003))
        self.assertEqual(b.line, "model call")
        self.assertTrue(b.problem and b.non_goals and b.decides)

    def test_a_malformed_brief_is_refused_with_every_problem_named(self) -> None:
        cases = {
            "bar is missing or empty": brief(bar=None),
            'bar "about half" is not one number': brief(bar="about half"),
            'better is "up"': brief(better="up"),
            'by is "end of Q4"': brief(by="end of Q4"),
            'Start it with "fixed code" or "model call"': brief(line="a bit of both"),
            "is none, but the line is a model call": brief(tokens_per_task="none"),
            "is not one of the brief's parts": TEMPLATE + "- **Mood:** good\n",
            "is given twice": TEMPLATE + "- **Metric:** Revenue\n",
            'there is no "Landing brief" heading': "Just a description.",
            'there are 2 "Landing brief" headings': TEMPLATE + "\n" + TEMPLATE,
        }
        for why, text in cases.items():
            with self.subTest(why=why), self.assertRaises(landing_brief.BriefError) as caught:
                landing_brief.parse(text)
            self.assertIn(why, str(caught.exception))
        both = str(self.catch(brief(bar=None, metric=None)))
        self.assertIn("metric is missing", both)
        self.assertIn("bar is missing", both)

    def catch(self, text: str) -> Exception:
        try:
            landing_brief.parse(text)
        except landing_brief.BriefError as e:
            return e
        raise AssertionError("not refused")

    def test_fixed_code_may_have_no_token_budget_and_the_section_ends_at_the_next_heading(self) -> None:
        text = brief(line="fixed code. Rules only.", tokens_per_task="none", price_per_token="none") + "\n## Notes\n\nAnything goes here.\n"  # noqa: S106  (a budget, not a secret)
        b = landing_brief.parse("# Project\n\n" + text)
        self.assertEqual((b.line, b.line_note, b.tokens_per_task), ("fixed code", "Rules only.", None))

    def test_the_status_rule_is_the_update_skills_rule(self) -> None:
        values = (None, 0.0, 40.0, 50.0, 60.0)
        for value, prior, target, better in itertools.product(values[1:], values, values, (True, False)):
            self.assertEqual(landing_brief.status_for(value, prior, target, better), leader_report_status_for(value, prior, target, better))

    def test_the_drafted_update_prints_the_word_the_number_the_bar_the_date_and_who_decides(self) -> None:
        b = landing_brief.parse(TEMPLATE)
        cases = [
            ((52, 41, None), "landed", "The bar is met."),
            ((46, 41, None), "watch", "Moving the right way, not there yet."),
            ((46, None, None), "watch", "too early to call"),
            ((41, 41, None), "stalled", "flat since the last reading"),
            ((38, 41, "2027-01-04"), "stalled", "The date, 2026-12-31, has passed."),
        ]
        for (current, prior, as_of), word, phrase in cases:
            with self.subTest(word=word, phrase=phrase):
                u = landing_brief.draft_update(b, current, prior, as_of)
                self.assertEqual(u["status"], word)
                self.assertTrue(u["body"].startswith(f"**{word}**. Activation is {current}%, against a bar of 50% by 2026-12-31."))
                self.assertIn(phrase, u["body"])
                self.assertIn("Who decides the next step: Head of Product, Quoting squad.", u["body"])
                self.assertIn("not proof that this project moved it", u["body"])
                self.assertEqual(u["health"], {"landed": "onTrack", "watch": "atRisk", "stalled": "offTrack"}[word])
        cheaper = landing_brief.parse(brief(metric="Cost per task", bar="$0.30", better="lower"))
        self.assertEqual(landing_brief.draft_update(cheaper, 0.33, 0.41)["status"], "watch")
        self.assertIn("Cost per task is $0.33, against a bar of $0.30", landing_brief.draft_update(cheaper, 0.33, 0.41)["body"])

    def test_the_cli_reads_linear_json_and_refuses_cleanly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            good = Path(tmp) / "project.json"
            good.write_text(json.dumps({"project": {"name": "Quote drafting", "description": TEMPLATE}}), encoding="utf-8")
            done = cli("brief", "update", str(good), "--current", "46", "--prior", "41", "--json")
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(json.loads(done.stdout)["status"], "watch")
            self.assertIn("post it only after they confirm", done.stderr)
            checked = cli("brief", "check", str(good))
            self.assertEqual(json.loads(checked.stdout)["bar"], 50.0)
            bad = Path(tmp) / "bad.md"
            bad.write_text(brief(by="soon"), encoding="utf-8")
            done = cli("brief", "check", str(bad))
            self.assertNotEqual(done.returncode, 0)
            self.assertIn('by is "soon"', done.stderr)
            self.assertNotIn("Traceback", done.stderr)
            self.assertIn("needs --current", cli("brief", "update", str(good)).stderr)

    def test_a_broken_brief_lists_every_problem(self) -> None:
        # Carried over from did-it-land evals/test_repo.py (BriefSchema).
        with self.assertRaises(landing_brief.BriefError) as e:
            landing_brief.parse("## Landing brief\n\n- **Metric:** Activation\n- **Bar:** soon\n")
        self.assertIn("problem is missing", str(e.exception))
        self.assertIn("by is missing", str(e.exception))


if __name__ == "__main__":
    unittest.main()
