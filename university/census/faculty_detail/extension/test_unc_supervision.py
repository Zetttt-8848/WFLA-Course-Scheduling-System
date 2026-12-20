from copy import deepcopy
import unittest

from . import unc_supervision as us


class TestWorkloadTables(unittest.TestCase):
    def setUp(self):
        self.doc = us.read(us.FILE)
        self.old, self.new = [self.doc["facts"][year] for year in us.PAGES]
        self.controls = self.doc["controls"]

    def test_known_denominator_mismatches(self):
        old, new = us.validate(self.doc)
        self.assertEqual((old["workplan_rows"], new["workplan_rows"]), (97, 97))
        self.assertEqual((old["teaching_rows"], new["teaching_rows"]), (102, 88))
        self.assertEqual((old["population_difference"], new["population_difference"]), (62, 202))
        self.assertEqual(self.controls["2024-25"]["section6_faculty_row_sum"], 3059)
        self.assertEqual(self.new["section6_population_text"], 2955)
        checks = self.controls["2025-26"]
        self.assertEqual(checks["table5_aggregates"][-1]["sum_minus_printed"], -4)
        self.assertEqual(checks["table3_vs_table5"][0]["path"], ["Government"])
        self.assertEqual(checks["ug_missing_top_rows"], ["Social Work"])
        self.assertEqual(checks["ug_missing_leaf_rows"], 14)
        self.assertEqual(len(list(us.progress_rows())), 2)

    def test_columns_respect_whitespace(self):
        x = us.decode([(92, "Social"), (121, "Work"), (250, "43"), (511, "14"), (545, "33%"), (707, "59")])
        self.assertEqual(x, ("Social Work", [43, None, None, None, None, 14, 33, None, 59]))
        rows = {tuple(r["path"]): r["values"] for r in self.new["teaching"]}
        self.assertEqual(rows["Social Work", ], x[1])
        self.assertEqual(rows["Law", ][:3], [56, 9, 16])
        self.assertEqual(rows["Arts & Sciences", "Natural Sciences & Math", "Computer Science"][:3], [34, 23, 68])
        self.assertEqual(rows["Medicine", "Clinical", "Anesthesiology"][:3], [79, None, None])
        self.assertEqual(rows["Medicine", "Clinical"][:3], [1072, 16, 1])

    def test_reject_shifted_values(self):
        with self.assertRaises(ValueError):
            us.decode([(35, "Law"), (255, "56"), (305, "16%")])
        rows = deepcopy(self.new["teaching"])
        rows[0]["values"][1] = rows[0]["values"][0] + 1
        with self.assertRaises(ValueError):
            us.validate_teaching(rows)
        self.doc["sources"]["2024-25"]["observed_sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            us.validate(self.doc)
