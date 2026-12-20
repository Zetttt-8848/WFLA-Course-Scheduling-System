"""Offline sum, scope, and blank checks for school-specific Fall 2025 tables."""
import unittest

from . import detail
from .source import read


class TestDetail(unittest.TestCase):
    def setUp(self):
        self.rows = read("detail.json")
        self.items = {(r["school_id"].split(".")[0], r["subject"]): r for r in self.rows}

    def test_published(self):
        detail.verify(self.rows)
        self.assertEqual(len(self.items), 7)
        self.assertEqual(sum(len(t["rows"]) for r in self.rows for t in r["panels"].values()), 173)

    def test_columbia_medical_only_and_rank(self):
        panels = self.items["columbia", "staff"]["panels"]
        self.assertEqual(len(panels["Tenure of title"]["rows"]), 4)
        self.assertEqual(panels["All faculty"]["total"], [1538, 862, 1933, 548, 4881])
        # Preserve every row and column total, while breaking the separate
        # rank-by-unit check against the published all-faculty panel.
        rows = panels["Tenured"]["rows"]
        for name, sign in (("Arts", 1), ("Humanities", -1)):
            row = rows["MORNINGSIDE ARTS & SCIENCES / " + name]
            row[0] += sign
            row[1] -= sign
        detail.validate_table(panels["Tenured"])
        with self.assertRaises(ValueError):
            detail.verify(self.rows)

    def test_sparse_ranks(self):
        panels = self.items["northwestern", "staff"]["panels"]
        self.assertIsNone(panels["Tenure-line"]["rows"]["Professor"][-2])
        self.assertEqual(panels["Tenure-line"]["total"][-2], 0)
        panel = panels["Instructional/Clinical/Research"]
        self.assertEqual(panel["rows"]["Instructor"][panel["columns"].index("FSM")], 214)
        panel["rows"]["Instructor"][0] = -1
        with self.assertRaises(ValueError):
            detail.verify(self.rows)

    def test_majors_are_a_separate_scope(self):
        row = self.items["princeton", "enrollment"]
        self.assertEqual(row["panels"]["AB_major"]["rows"]["Computer Science"], [108])
        self.assertEqual(row["panels"]["BSE_major"]["rows"]["Computer Science"], [261])
        self.assertEqual(row["differences"]["AB_upper_class_minus_majors"], 8)
        self.assertEqual(row["differences"]["BSE_upper_class_minus_majors"], 9)
        row["differences"]["BSE_upper_class_minus_majors"] = 0
        with self.assertRaises(ValueError):
            detail.verify(self.rows)

    def test_enrollment_basis(self):
        self.assertEqual(self.items["wustl", "enrollment"]["differences"]["local_minus_cds_undergraduates"], 11)
        self.assertEqual(self.items["vanderbilt", "enrollment"]["differences"]["all_minus_four_class_tables"], 89)
        self.assertEqual(self.items["columbia", "enrollment"]["panels"]["school"]["total"][0], 9489)
        self.items["wfu", "enrollment"]["basis"] = "Fall 2024"
        with self.assertRaises(ValueError):
            detail.verify(self.rows)
