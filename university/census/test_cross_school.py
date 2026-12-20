"""Checks use published numeric tables and deliberately broken examples only."""
import unittest

from . import cds, uc
from .source import read


class TestCrossSchool(unittest.TestCase):
    def test_cds_reconciliation(self):
        rows = read("cds.json")
        sources = read("cds_sources.json")
        self.assertEqual(cds.validate(rows, sources), len(rows))
        self.assertEqual(len({r["school_id"] for r in rows}), len(rows))
        georgia = next(r for r in rows if r["school_id"] == "gatech.edu")
        fact_book = read("gatech.json")[-1]["enrollment"]
        for key in ("students_total", "undergraduates", "graduates"):
            self.assertEqual(georgia[key], fact_book[key])
        for key in ("undergraduates", "students_total", "instructional_part_time"):
            damaged = dict(rows[0])
            damaged[key] += 1
            with self.assertRaises(ValueError):
                cds.validate([damaged, *rows[1:]], sources)

    def test_pdf_layouts(self):
        totals = ["Total all undergraduates 17", "Total all graduate 4", "GRAND TOTAL ALL STUDENTS 21"]
        staff = ["A Total number of instructional faculty 6 2 8"]
        paired = ["Total Undergraduate Full-Time", "7 4 0", "Total Undergraduate Part-Time 5 1 0"]
        across = ["Total Undergraduate Students 7 4 0 5 1 0"]
        expected = [11, 6, 17, 4, 21, 6, 2, 8]
        self.assertEqual(cds.parse_rows("pair", paired, totals, staff), expected)
        self.assertEqual(cds.parse_rows("across", across, totals, staff), expected)
        with self.assertRaises(ValueError):
            cds.parse_rows("pair", paired, totals + totals, staff)
        with self.assertRaises(ValueError):
            cds.parse_rows("across", ["Total Undergraduate Students 11 6 17"], totals, staff)

    def test_comparisons_are_not_forced_equal(self):
        rows = read("uc.json")
        differences = read("uc_differences.json")
        uc.verify(rows, differences)
        for row in differences:
            if row["fall_year"] == 2024:
                self.assertEqual(row["uc_minus_comparison"]["undergraduates"], 0)
        berkeley = next(r for r in differences if r["school_id"] == "berkeley.edu"
                        and r["fall_year"] == 2025)
        self.assertEqual(berkeley["uc_minus_comparison"]["undergraduates"], -391)
        berkeley["uc_minus_comparison"]["undergraduates"] = 0
        with self.assertRaises(ValueError):
            uc.verify(rows, differences)

    def test_uc_wrong_year_or_corrupt_breakdown(self):
        rows = read("uc.json")
        rows[-1]["residency"] = rows[0]["residency"]
        with self.assertRaises(ValueError):
            uc.comparisons(rows)
        rows[-1]["residency"] = None
        rows[0]["residency"]["ca_resident"] += 1
        with self.assertRaises(ValueError):
            uc.comparisons(rows)
