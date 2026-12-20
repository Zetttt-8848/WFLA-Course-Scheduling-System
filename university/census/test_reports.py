"""School-specific aggregations, independent of network and PDF dependencies."""
import unittest

from . import campus_reports as reports
from .source import read


class TestReports(unittest.TestCase):
    def setUp(self):
        self.reports = read("campus_reports.json")
        self.data = {row["school_id"]: row["data"] for row in self.reports}

    def test_sources_and_counts(self):
        reports.verify(self.reports)
        self.assertEqual(len(self.data), 4)
        self.reports[0]["basis"] = "2026"
        with self.assertRaises(ValueError):
            reports.verify(self.reports)

    def test_tufts_joint_appointments(self):
        data = self.data["tufts.edu"]
        self.assertEqual(sum(len(s["rows"]) for s in data["schools"].values()), 62)
        cs = data["schools"]["Engineering"]["rows"]["Computer Science"]
        self.assertEqual(cs, [11, None, 5, 1, None, 8, None, None, 25])
        self.assertEqual(data["schools"]["Arts & Sciences"]["rows"]["Economics"][-1], 29)
        self.assertEqual(data["ase_unique"][-1], 578)
        self.assertEqual(data["university_unique"][-1], 971)
        data["ase_unique"][0] += 3
        data["ase_unique"][-1] += 3
        with self.assertRaises(ValueError):
            reports.verify_tufts(data)

    def test_michigan_rank_change(self):
        data = self.data["umich.edu"]
        values = data["by_pdf_page"]
        self.assertEqual(values["regular_instructional_total"][-1], 7293)
        self.assertEqual(values["tenure_line_total"][-1], 3229)
        values["tenure_line_associate"][1] += 1
        with self.assertRaises(ValueError):
            reports.verify_michigan(data)

    def test_duke_roles(self):
        data = self.data["duke.edu"]
        self.assertEqual(data["regular_clinical"][-1], 1952)
        self.assertIsNone(data["tenured_and_tenure_track"][3])
        data["regular_clinical"][0] = 0
        with self.assertRaises(ValueError):
            reports.verify_duke(data)

    def test_northwestern_gaps_and_provisional_year(self):
        data = self.data["northwestern.edu"]
        self.assertEqual([r["local_minus_reference"] for r in data["years"]], [-118, 279, None])
        data["years"][-1]["evanston"]["McCormick Engineering"][1] += 1
        with self.assertRaises(ValueError):
            reports.verify_northwestern(data)
