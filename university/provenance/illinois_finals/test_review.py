"""Independent checks for fixed events, cross-course screening and publication scope."""

from datetime import date
from unittest import TestCase

from ..relocations.review import NONE
from .calendar import fixed_event, instruction_days, portfolio, shared, weekly_overlap
from .choices import grouped, mask
from .fetch import flags
from .report import build, markdown
from .review import HERE, join, load, progress_rows


class IllinoisExamTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.x = build()
        cls.j = cls.x["evidence"]["joined"]

    def test_roles(self):
        row, = progress_rows()
        for r in (row, self.x["evidence"], self.x["hypothetical"]):
            self.assertEqual({k: r[k] for k in NONE}, NONE)
            self.assertEqual(r["status"], "reference_only")
        self.assertEqual(row["evidence_type"], "real_partial")
        self.assertEqual(self.x["hypothetical"]["evidence_type"], "synthetic")
        self.assertFalse(self.x["holdout_eligible"])

    def test_sources(self):
        self.assertEqual(sum(self.j["class_rows"].values()), 213)
        self.assertEqual(self.j["printed_rows"], dict(combined=8, arranged=1, conflict=7, non_combined=3))
        self.assertEqual(len(self.j["primary_by_lecture"]), 12)
        self.assertEqual(len(self.j["alternatives_by_lecture"]), 6)
        self.assertEqual(self.j["non_joined"], [["MATH/220", "ALL", "ALL", "M2", "conflict"]])
        self.assertEqual(len(self.j["guideline_check"]), 3)
        for s in self.j["guideline_check"]:
            self.assertEqual(s["predicted"], s["actual"])

    def test_conflicts(self):
        rows = self.j["comparisons"]
        self.assertEqual(len(rows), 8)
        self.assertEqual(sorted((r["section"], r["pattern_minutes"]) for r in rows if r["exam_minutes"]),
                         [("AL1", 45), ("AL2", 20)])
        for r in rows:
            self.assertFalse(r["additional_overlap"])
            if r["exam_minutes"]:
                self.assertTrue(r["avoid_grainger"])
                self.assertEqual(r["potential_repeats"], 14)

    def test_invalid_variants(self):
        for column, value in ((0, "EL1"), (1, "33431"), (2, "missing"), (3, "unknown")):
            a, b, c = load()
            b["panels"]["MATH/221"][0][column] = value
            with self.assertRaises(ValueError):
                join(a, b, c)
        with self.assertRaises(ValueError):
            fixed_event("2026-12-10 08:00-11:00", load()[2])

    def test_workload(self):
        c = self.x["evidence"]["timed_quizzes"]
        self.assertEqual((c["labels"], c["nominal_minutes_if_once_each"]), (14, 700))
        self.assertEqual(c["weekday_candidates_in_label_weeks"], 27)
        self.assertTrue(c["discrepancy"])
        self.assertEqual(c["ordinary_week_site_minutes"]["T"], 27 * 60)
        self.assertNotIn(date(2026, 9, 7), instruction_days(load()[2]))
        self.assertIsNone(c["seat_capacity"])

    def test_portfolio(self):
        self.assertEqual(shared((0, 30), (30, 40)), 0)
        for k in (1439, 1440, 1441):
            event = portfolio({"A": (0, 90), "B": (80, 110), "C": (k, k + 90)})
            self.assertEqual(event["overlap_minutes"], [["A", "B", 10]])
            self.assertEqual(bool(event["starts_under_24h"]), k < 1440)
            self.assertEqual(bool(event["starts_exactly_24h"]), k == 1440)

    def test_clock_grid(self):
        rows = [r for group in load()[0]["profiles"].values() for r in group if r[0] != "external"]
        masks = list(map(mask, rows))
        for i, r in enumerate(rows):
            for j, s in enumerate(rows[:i]):
                self.assertEqual(5 * (masks[i] & masks[j]).bit_count(), weekly_overlap(r, s))

    def test_branches(self):
        branches = self.x["hypothetical"]["branches"]
        self.assertEqual([b["disjoint_class_clocks"] for b in branches],
                         [1140738, 710906, 166643, 908520, 650664, 84860])
        for b in branches:
            self.assertEqual(len(set(b["requested"])), 6)
            self.assertEqual(b["credits_counting"], 16)
            self.assertNotIn("ASTR/100", b["requested"])
            self.assertEqual(b["fixed_exam_screens"]["overlap"], 0)
        with self.assertRaises(ValueError):
            grouped({"ASTR/100": []}, "ASTR/100")
        self.assertNotIn("cs_mentioned", flags("Restricted to Physics or Computer Science and Physics major(s)."))

    def test_markdown(self):
        self.assertEqual(markdown(self.x), (HERE / "README.md").read_text("utf8"))
