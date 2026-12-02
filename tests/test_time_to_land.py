"""Time to land. Carried over from Throughline lib/analysis/time-to-land.test.ts (commit 5354802); the test on
Throughline's own example model is replaced by an Acme history."""

import json
import tempfile
import unittest
from pathlib import Path

from _path import cli

# isort: split
from landing_engine.status import time_to_land

ACME = [  # Illustrative: Acme's graded moves
    {"type": "instrument", "landed": True, "cyclesToLand": 1},
    {"type": "instrument", "landed": True, "cyclesToLand": 1},
    {"type": "instrument", "landed": False},
    {"type": "pricing", "landed": True, "cyclesToLand": 4},
]


class TimeToLand(unittest.TestCase):
    def test_reads_a_history_instrument_moves_land_in_a_median_of_1_cycle(self):
        r = time_to_land(ACME, "instrument")
        self.assertIsNotNone(r)
        self.assertEqual(r.median, 1)
        self.assertEqual(r.n, 2)

    def test_computes_the_median_with_an_honest_min_to_max_range(self):
        h = [{"type": "t", "landed": True, "cyclesToLand": 1}, {"type": "t", "landed": True, "cyclesToLand": 3}, {"type": "t", "landed": True, "cyclesToLand": 2}]
        r = time_to_land(h, "t")
        self.assertEqual((r.median, r.min, r.max, r.n), (2, 1, 3, 3))

    def test_averages_the_middle_pair_on_an_even_sample(self):
        h = [{"type": "t", "landed": True, "cyclesToLand": 1}, {"type": "t", "landed": True, "cyclesToLand": 2}]
        self.assertEqual(time_to_land(h, "t").median, 1.5)

    def test_ignores_stalled_moves_and_entries_without_a_landing_time(self):
        h = [{"type": "t", "landed": False, "cyclesToLand": 9}, {"type": "t", "landed": True}, {"type": "t", "landed": True, "cyclesToLand": 2}]
        r = time_to_land(h, "t")
        self.assertEqual((r.n, r.median), (1, 2))

    def test_returns_none_with_no_landed_samples_never_a_made_up_number(self):
        self.assertIsNone(time_to_land([{"type": "t", "landed": False, "cyclesToLand": 2}], "t"))
        self.assertIsNone(time_to_land([], "t"))

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "history.json"
            p.write_text(json.dumps({"moveHistory": ACME}), encoding="utf-8")
            done = cli("time-to-land", str(p), "--type", "pricing")
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(json.loads(done.stdout), {"type": "pricing", "median": 4, "min": 4, "max": 4, "n": 1})
            self.assertEqual(json.loads(cli("time-to-land", str(p), "--type", "none").stdout), None)


if __name__ == "__main__":
    unittest.main()
