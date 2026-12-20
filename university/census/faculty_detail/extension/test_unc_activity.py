from copy import deepcopy
import unittest

from . import unc_activity as u


class TestChapelHill(unittest.TestCase):
    def setUp(self):
        self.data = u.read(u.FILE)

    def test_distinct_instructors(self):
        a, b = u.validate(self.data)
        self.assertEqual((a["unique_instructors_all_levels"], b["unique_instructors_all_levels"]), (4853, 4970))
        self.assertEqual((a["faculty_with_plans"], b["faculty_with_plans"]), (2997, 3157))
        self.assertEqual((a["annual_contact_hours_per_unique_instructor"],
                          b["annual_contact_hours_per_unique_instructor"]), (202.627859, 213.513481))
        self.assertEqual([r["status"] for r in u.progress_rows()], ["reference_only"] * 2)

    def test_nonadditivity_and_missingness(self):
        old, new = (self.data["controls"][y] for y in u.URL)
        for record, rows, gaps in [(old, 102, 23), (new, 101, 20)]:
            self.assertEqual(record["leaf_rows"], rows)
            self.assertEqual(record["leaf_dashes"], gaps)
            self.assertEqual(len(record["table4_reconciliations"]), 12)
        prior = old["table4_reconciliations"][-1]
        self.assertEqual(prior["missing_child_counts"], [0, 0, 1])
        self.assertEqual(prior["sum_observed_minus_printed"], [0, 3, 3500])
        self.assertEqual(new["table4_reconciliations"][-1]["sum_observed_minus_printed"], [0, 2, 1])
        self.assertEqual(old["workplan_percent_sum_minus_100"]["Dentistry"], -3)
        facts = self.data["facts"]["2025-26"]
        self.assertEqual(facts["narrative_differences"]["Government"],
                         {"narrative_percent": 38, "table_service_percent": 49})
        self.assertEqual(facts["government_supplement"]["estimated_hours"], 3306)
        rows = {tuple(r["path"]): r["values"] for r in facts["table4"]}
        self.assertEqual(rows["Arts & Sciences", "Natural Science & Math", "Computer Science"], [434, 25793, 19325])
        self.assertEqual(rows["Medicine", "Clinical", "Radiation Oncology"], [None, None, 233])

    def test_reject_unmatched_packet(self):
        data = deepcopy(self.data["facts"]["2025-26"])
        data["institution"][0] += 1
        with self.assertRaises(ValueError):
            u.reconcile(data)
        data = deepcopy(self.data["facts"]["2025-26"])
        data["table3"]["Arts & Sciences"][0] += 5
        with self.assertRaises(ValueError):
            u.reconcile(data)
        data = deepcopy(self.data["facts"]["2025-26"])
        data["table4"].append(data["table4"][5])
        with self.assertRaises(ValueError):
            u.reconcile(data)
