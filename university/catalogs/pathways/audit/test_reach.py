"""Test evidence boundaries without any network requests."""
from unittest import TestCase

from .reach import HERE, read_json, results, schools, year_number


class CoverageAudit(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = results()
        cls.data = {s["school_id"]: s for s in cls.report["institutions"]}

    def test_aggregate(self):
        self.assertEqual(self.report, read_json(HERE / "coverage.json"))
        self.assertEqual(self.report["summary"]["directory_entries"], 4332)
        self.assertEqual(self.report["summary"]["expanded_unit"], 4178)
        self.assertTrue(all(p["modeled_programs"] is p["tested_programs"] is None for p in self.data.values()))

    def test_published_scope(self):
        self.assertEqual([k for k, p in self.data.items() if p["published"] and
                          p["published"]["comparable_to_primary_entries"]], ["harvard.edu", "caltech.edu"])
        self.assertEqual(self.data["princeton.edu"]["published"]["matching_count"], 37)
        self.assertEqual(self.data["princeton.edu"]["directory_entries"], 38)
        self.assertEqual(self.data["cmu.edu"]["published"]["matching_count"], 156)
        self.assertIsNone(self.data["mit.edu"]["published"]["matching_count"])

    def test_unknown_is_not_zero(self):
        self.assertIsNone(self.data["princeton.edu"]["linked_programs"])
        self.assertIsNone(self.data["mit.edu"]["linked_programs"]["plan"])
        self.assertEqual(self.data["gatech.edu"]["linked_programs"]["plan"], 0)
        self.assertEqual(self.data["yale.edu"]["linked_programs"]["list_codes"], 0)

    def test_period_labels_are_not_years(self):
        self.assertIsNone(year_number("Semester 5"))
        self.assertIsNone(year_number("Summer"))
        self.assertEqual(year_number("Fourth year (for project)"), 4)
        self.assertEqual(year_number("Sophomore"), 2)
        self.assertEqual(year_number("Year 6"), 6)
        self.assertEqual(self.data["nyu.edu"]["linked_programs"]["year_codes"], 0)
        self.assertEqual(self.data["nyu.edu"]["linked_programs"]["plan_codes"], 174)

    def test_one_page_is_weaker_than_one_grid(self):
        sample = self.data["illinois.edu"]["linked_programs"]
        self.assertEqual((sample["all_four_page"], sample["all_four_grid"]), (1, 0))

    def test_shared_page_and_repeat_url(self):
        school = next(s for s in schools() if s.school == "mit.edu")
        school.load()
        rows = list(school.query("list_codes"))
        self.assertEqual(len({r["url"] for r in rows}), 54)
        self.assertEqual(len({r["program_id"] for r in rows}), 55)
        with self.assertRaisesRegex(ValueError, "conflicting snapshots"):
            school.add({"url": rows[0]["url"], "sha256": "f" * 64, "accessed": "2026-12-20"}, [])
