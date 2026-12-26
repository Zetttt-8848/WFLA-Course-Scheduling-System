from unittest import TestCase

from ..common import digest
from . import berkeley_college as b


class TestEngineering(TestCase):
    def test_membership(self):
        p = b.panel()
        self.assertEqual((p["headcount"], p["excess"], len(p["membership"])), (4268, 60, 12))
        self.assertEqual(b.panel("graduate")["excess"], 3)
        self.assertEqual(b.faculty()["annual_headcount"]["2026"], 260)
        self.assertIsNone(b.faculty()["term_or_department_teaching_load"])
        self.assertEqual(len(list(b.progress_rows())), 3)

    def test_limits(self):
        self.assertEqual(b.bounds(["EECS", "ECE"])["union_lower"], 1373)
        conditional = b.bounds(["EECS", "ECE"], assume_exhaustive=True)
        self.assertEqual([conditional["union_lower"], conditional["union_upper"]], [1469, 1529])
        self.assertEqual(b.bounds(b.UG, assume_exhaustive=True)["union_lower"], 4268)
        for v in (["CS"], ["EECS", "EECS"], [], "ECE"):
            with self.assertRaises(ValueError):
                b.bounds(v)

    def test_synthetic_corner(self):
        p = b.panel()["membership"]
        pairs = [([k], v-60 if k in ("EECS", "ECE") else v) for k, v in p.items()]
        a = b.compare(pairs+[(["ECE", "EECS"], 60)])
        self.assertEqual(a["headcount_delta"], 0)
        self.assertFalse(any(a["membership_delta"].values()))
        self.assertEqual(a["simulated_students_with_multiple_labels"], 60)
        self.assertEqual(b.compare([([], 80)])["membership_delta"]["Undeclared"], -80)
        with self.assertRaises(ValueError):
            b.compare([(["EECS", "ECE"], 1), (["ECE", "EECS"], 3)])

    def test_no_silent_repair(self):
        d = b.read(b.FILE)
        d["facts"]["Fall 2026"]["undergraduate"]["membership"]["Mechanical Engineering"] -= 60
        d["sources"]["engineering"]["selected_sha256"] = digest(d["facts"])
        with self.assertRaises(ValueError):
            b.validate(d)
