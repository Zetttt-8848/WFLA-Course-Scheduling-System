"""Annual periods and cross-report mismatches must remain distinct."""
import unittest

from . import periods, populations
from .source import read


class TestReportPeriods(unittest.TestCase):
    def test_preserve_academic_and_fiscal_years(self):
        rows = list(periods.progress_rows())
        term = {(r["school_id"], r["scenario_id"]): r["term"] for r in rows}
        self.assertEqual(len(term), 8)
        self.assertEqual(term["brown.edu", "campus_staff"], "FY2026")
        self.assertEqual(term["bc.edu", "campus_staff"], "AY2026")
        self.assertEqual(term["bc.edu", "campus_enrollment"], "2025-fall")
        self.assertEqual(term["uci.edu", "campus_enrollment"], "AY2025–26")
        self.assertEqual(term["virginia.edu", "campus_staff"], "2024-fall")

    def test_keep_bc_duplicate_registrations(self):
        items = periods.period_rows()
        verified = periods.verify(items)
        rows = verified["bc.edu", "Graduate & Professional"]
        self.assertEqual(sum(v[-1] for k, v in rows.items() if k != "Total"), 5198)
        self.assertEqual(rows["Total"][-1], 5153)
        rows["Total"] = [3770, 1428, 5198]
        with self.assertRaises(ValueError):
            periods.verify(items)

    def test_scope_coverage(self):
        rows = list(populations.observations())
        targets = {s["school_id"] for s in read("crosswalk.json")}
        for group in ("staff", "enrollment"):
            self.assertEqual({r["school_id"] for r in rows if r["group"] == group}, targets)
        self.assertTrue(all(r["metric"] == "人" for r in populations.period_rows()))
