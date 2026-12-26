from unittest import TestCase

from . import virginia_engineering as m


class TestVirginiaEngineering(TestCase):
    def test_calendar_and_load(self):
        rows = list(m.rows())
        self.assertEqual(len(rows), 192)
        self.assertEqual(sum(v["count"] is None for v in rows), 5)
        self.assertEqual(sum(v["missing"] == "dash" for v in rows), 1)
        self.assertEqual(sum(v["complete_reconciled"] for v in rows), 177)
        stats = {r["term"]: r["coverage"] for r in m.progress_rows()}
        self.assertEqual(len(stats), 7)
        self.assertEqual(stats["AY 2024-2025"]["published_ft_sum"], 2344)
        self.assertEqual(stats["AY 2024-2025"]["published_pt_sum"], 25)
        self.assertEqual(stats["AY 2023-2024"]["conflicting_rows"], 2)
        self.assertEqual(stats["Fall 2024"]["published_sum"], 809)
        self.assertEqual(stats["Fall 2025"]["published_sum"], 1683)
        self.assertEqual(stats["Class of 2030"]["new_transfer"], 130)

    def test_no_join_by_apparent_total(self):
        a = [v for v in m.headlines() if v["source_key"] == "CS"]
        self.assertEqual([(v["term"], v["headcount"], v["annual_table_pt"]) for v in a],
                         [("Fall 2024", 809, 19)])
        self.assertEqual(sum(v["count"] for v in m.rows()
                             if v["source_key"] == "CS" and v["academic_year_start"] == 2024), 686)
        self.assertEqual(len([v for v in m.rows() if v["enrollment_year"] == 1]), 0)

    def test_reject_repairs_and_assumed_dates(self):
        for key in ("blank", "mismatch", "scope", "staff"):
            d = m.read(m.FILE)
            if key == "blank":
                d["programs"]["Civil"]["records"][0][5] = 0
            if key == "mismatch":
                d["programs"]["BME"]["records"][1][4] = 311
            if key == "scope":
                d["undeclared"]["term"] = "Fall 2026"
            if key == "staff":
                d["profile"]["faculty_teaching_undergraduates"] = 268
            with self.assertRaises(ValueError):
                m.validate(d)
