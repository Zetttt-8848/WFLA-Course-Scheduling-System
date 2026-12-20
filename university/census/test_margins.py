"""Regression checks for measured margins and gaps, not synthetic demand."""
import unittest

from . import margins


class TestMargins(unittest.TestCase):
    def setUp(self):
        self.records = margins.read("margins.json")
        self.sources = margins.read("margin_sources.json")

    def find(self, term, measure, scope=None):
        row, = [m for m in self.records if m["term"] == term and m["measure"] == measure
                and (scope is None or m["scope"] == scope)]
        return row

    def test_integrity_and_progress(self):
        margins.verify(self.records, self.sources)
        progress = list(margins.progress_rows())
        self.assertEqual(len(self.records), len(progress))
        self.assertEqual(len({(r["school_id"], r["term"], r["scenario_id"]) for r in progress}), len(progress))
        self.assertEqual(sum(not r["usable_as_observed_margin"] for r in self.records), 1)

    def test_mit_registrar_grades_and_gaps(self):
        for year in (2024, 2025, 2026):
            obs = margins.mit_balance(year)
            self.assertEqual(obs["primary"]["registrar_minus_programs"],
                             obs["first_year_only"] + obs["undesignated_sophomores"])
            self.assertEqual(obs["registrations_minus_people"], obs["secondary"]["registrar_total"])
        obs = margins.mit_balance(2026)
        self.assertEqual(obs["primary"]["counted_program_total"], 3329)
        self.assertEqual(obs["primary"]["repeated_registrations_removed"], 279)
        self.assertEqual(obs["secondary"]["counted_program_total"], 379)
        self.assertEqual(obs["secondary"]["registrar_minus_people"], -4087)
        self.assertIsNone(obs["secondary"]["by_class"]["Y2"]["registrar"])
        self.assertIsNone(obs["secondary"]["by_class"]["Y2"]["observed_program_rows"])
        self.assertIsNone(self.find("2026-fall", "primary_students")["rows"]["VI-3"][0])
        with self.assertRaises(ValueError):
            margins.mit_balance(2030)

    def test_faculty_are_not_additive(self):
        mit = self.find("2025-fall", "faculty_affiliations")
        self.assertEqual(mit["balance"], dict(gross=1246, shared=159, unique_professors=1087))
        self.assertEqual(mit["rows"]["Engineering"], [391, 146])
        mit["rows"]["Engineering"][1] -= 1
        with self.assertRaises(ValueError):
            margins.verify(self.records, self.sources)

    def test_illinois_reported_gap_not_backfilled(self):
        ds = self.find("2026-fall", "program_enrollments", "X + DS")
        self.assertFalse(ds["usable_as_observed_margin"])
        self.assertEqual(ds["balance"], dict(reported=1287, listed=1253, gap=34))
        ds["balance"]["gap"] = 0
        with self.assertRaises(ValueError):
            margins.verify(self.records, self.sources)

    def test_departments_and_cornell_repeated_views(self):
        data = self.find("FY2026-2027", "faculty_by_home_department")
        cs = data["rows"]["Siebel School of Computing and Data Science"]
        self.assertEqual(cs[-1], 149)
        self.assertEqual(cs[data["columns"].index("Postdoc")], 8)
        self.assertEqual(len(data["rows"]), 8)
        status = self.find("2026-fall", "entry_status")
        place = self.find("2026-fall", "study_location")
        self.assertEqual(status["balance"], place["balance"])
        self.assertEqual(place["rows"]["off_ithaca"][0], 317)
        self.assertIsNone(place["rows"]["cornell_tech"][0])
        rank = self.find("2026-fall", "faculty_rank")
        self.assertEqual(rank["rows"]["All"], [1207, 467, 16, 1284, 2974])

    def test_reject_changed_csv_dimensions(self):
        corrupted = (b"Compare Headcount,Fiscal Year,Comparison for Tooltip,Distinct count,%\n"
                     b"Professor,FY 2025-2026,Another Measure,12,100%\n")
        with self.assertRaises(ValueError):
            margins.read_groups(corrupted, "Rank/Classification")
