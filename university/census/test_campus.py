"""Cross-table checks and deliberate corruption of the two campus supplements."""
import unittest

from . import gatech, mit
from .source import read


class CampusTest(unittest.TestCase):
    def test_mit_primary_is_not_primary_plus_secondary(self):
        years = read("mit_enrollment.json")
        mit.validate(years)
        current = years[-1]
        self.assertEqual(current["primary"]["total"], 4466)
        self.assertEqual(current["secondary"]["total"], 379)
        self.assertEqual(current["primary"]["undesignated_sophomores"], 6)
        self.assertEqual(current["primary"]["by_year"]["5"], 88)
        self.assertIsNone(current["secondary"]["by_year"]["2"])
        rows = current["primary"]["programs"]
        program, = [r for r in rows if r["code"] == "VI-14"]
        self.assertEqual(len(program["duplicate_rows"]), 1)
        self.assertEqual(program["total"], 63)
        rows.append(program)
        with self.assertRaises(ValueError):
            mit.validate(years)

    def test_mit_crosscheck_detects_compensating_change(self):
        years = read("mit_enrollment.json")
        counts = years[-1]["check"]["program_totals"]
        counts["VI-3"][0] += 1
        counts["VI-4"][0] -= 1
        with self.assertRaises(ValueError):
            mit.validate(years)

    def test_year_drift_and_non_institute_table(self):
        html = (b"<h1>Enrollment 2026-2027</h1><table><tr><td>test</td></tr></table>"
                b"<table><tr><td>Non-Institute</td></tr></table>")
        self.assertEqual(mit.parse_html(html, 2026), [["test"]])
        with self.assertRaises(ValueError):
            mit.parse_html(html, 2025)

    def test_georgia_tech_organization_is_not_an_instruction_assignment(self):
        records = read("gatech.json")
        gatech.validate(records)
        self.assertEqual(records[0]["enrollment"]["undergraduates"], 20592)
        current = records[-1]
        self.assertEqual(current["faculty"]["total"], 1466)
        self.assertEqual(current["tenure"]["totals"]["total"], 1003)
        self.assertIsNone(current["tenure"]["units"]["College of Design"]["Regents Professor"])
        by_unit = current["faculty"]["units"]["College of Computing"]["departments"]
        self.assertEqual(by_unit["Computer Science"], 35)
        by_unit["Computer Science"] += 1
        with self.assertRaises(ValueError):
            gatech.validate(records)

    def test_georgia_tech_class_and_rank_errors(self):
        for key in ["enrollment", "tenure"]:
            records = read("gatech.json")
            if key == "enrollment":
                records[0][key]["by_standing"]["Dual Enrollment"] += 1
            else:
                records[0][key]["units"]["College of Engineering"]["Professor"] -= 1
            with self.assertRaises(ValueError):
                gatech.validate(records)
