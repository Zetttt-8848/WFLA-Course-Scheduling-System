from unittest import TestCase

from .parse import term_status, units
from .records import RELEASE, compare, read_pages, verify


class SamueliTest(TestCase):
    def test_denominator(self):
        stats = verify()
        self.assertEqual((stats["plan_cells"], stats["compared_cells"]), (596, 177))
        self.assertEqual(stats["posting_rows"], 297)
        self.assertEqual(stats["transfer_examples"], 6)
        self.assertEqual(stats["unit_interval_checks"], {"equal": 9, "overlap": 4, "unavailable": 1})

    def test_notices(self):
        pages = read_pages(RELEASE)
        summary, _ = compare(pages)
        deleted = [c for c in summary if c["marker"] == "deleted"]
        self.assertEqual([c["code"] for c in deleted], ["MECH&AE 157A", "MECH&AE 157A"])
        self.assertNotEqual(deleted[0]["plan"], deleted[1]["plan"])
        self.assertEqual(deleted[0]["source_row"], deleted[1]["source_row"])
        notice = next(n for p in pages for n in p.get("notices", []) if n["code"] == deleted[0]["code"])
        self.assertEqual(notice["effective"], "2025-2026")
        self.assertEqual(notice["see"], "157D/E")
        bio = next(p for p in pages if p.get("notice"))
        found = next(c for c in summary if c["plan"] == bio["at"] and c["code"] == bio["notice"]["course"])
        self.assertEqual((found["assumed_term"], found["marker"]), ("Winter", "listed"))

    def test_flags(self):
        self.assertEqual(term_status(["Fall 2025", "–", "Spring 2027?"]), ["year_review", "dash", "uncertain"])
        self.assertEqual(term_status(["", "Not Offered 2026-2027", ""]), ["not_offered"] * 3)
        self.assertEqual(term_status(["Fall (CS M148 only)", "Winter", ""]), ["cross_listing", "listed", "blank"])
        self.assertIsNone(units("0 4"))
        self.assertEqual(units("2- 4"), [2, 4])

    def test_no_implicit_course_substitution(self):
        cells = [[4, "3", ["CH ENGR 104C/104CL"], ["slash"], []],
                 [5, "3", ["CH ENGR 10", "COM SCI 31"], ["choice"], []],
                 [6, "3", ["CH ENGR 10"], [], []]]
        report, skipped = compare([
            {"role": "quarter_plan", "blocks": [{"cells": cells, "quarter": "1st Quarter"}]},
            {"role": "tentative", "at": 7, "rows": [[1, "CH ENGR 10", ["listed"] * 3]]},
            {"role": "tentative", "at": 8, "rows": [[2, "CH ENGR 10", ["listed"] * 3]]},
        ])
        self.assertEqual(report, [])
        self.assertEqual(skipped, {"compound_or_choice": 2, "multiple_postings": 1})
