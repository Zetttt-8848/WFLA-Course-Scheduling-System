from unittest import TestCase

from ..common import digest
from . import cmu_units as m


class TestCmuUnits(TestCase):
    def test_views_are_not_additive(self):
        units = list(m.rows("units"))
        locations = list(m.rows("locations"))
        self.assertEqual(len(units), 10)
        self.assertEqual(len(locations), 20)
        self.assertEqual(sum(r["count"] is None for r in units), 2)
        self.assertEqual(sum(r["count"] for r in units if r["count"] is not None), 7744)
        self.assertEqual(sum(r["count"] for r in locations), 7744)
        self.assertEqual(next(m.progress_rows())["coverage"]["other_level_residual"], 80)
        with self.assertRaises(ValueError):
            list(m.rows("all"))

    def test_entering_cohort(self):
        rows = list(m.rows("first_time_first_year_full_time"))
        self.assertEqual(len(rows), 11)
        self.assertEqual(sum(r["count"] for r in rows if r["campus"] == "Pittsburgh"), 1807)
        self.assertEqual(sum(r["count"] for r in rows if r["campus"] == "Qatar"), 118)

    def test_nontransferable_labels(self):
        d = m.read(m.FILE)
        d["facts"]["locations"][1]["unit"] = "CMU - Qatar"
        d["sources"]["profile"]["selected_sha256"] = digest(d["facts"])
        with self.assertRaises(ValueError):
            m.validate(d)
