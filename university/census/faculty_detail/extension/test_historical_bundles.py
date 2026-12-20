from copy import deepcopy
import unittest

from . import historical_bundles as hb


class TestExternalHistoricalStudy(unittest.TestCase):
    def test_scope_and_gaps(self):
        data = hb.records()
        self.assertIsNone(data["school_id"])
        self.assertFalse(data["ranked_school_attribution"])
        sums = data["controls"]
        self.assertEqual(sums["table4_denominator"], 12071)
        self.assertEqual(sums["unlisted_frequency"], 9132)
        self.assertEqual(sums["visible_by_term_credits"], {"13": 2170, "15": 739, "16": 30})
        self.assertEqual(sums["table5_totals"], [8211, 3834])
        self.assertEqual(sums["table5_denominator"], 12045)
        self.assertEqual(sum(sums["table4_minus_table5"].values()), 26)
        self.assertEqual(sums["outside_table4_strata"], 765)

    def test_pair_expansion(self):
        obj = hb.records()
        pairs = obj["controls"]["pair_counts_visible_patterns_only"]
        self.assertEqual(len(pairs), 86)
        self.assertEqual(pairs["C1|ITC"], 402 + 232)
        self.assertEqual(pairs["C1|GCL"], 402 + 364 + 232 + 165)
        self.assertEqual(pairs["DE|MC"], 30)
        self.assertNotIn("ITC|ITE", pairs)
        self.assertEqual(sum(pairs.values()), sum(r["frequency"] * len(r["components"]) *
                         (len(r["components"]) - 1) // 2 for r in obj["facts"]["patterns"]))

    def test_fail_closed(self):
        doc = deepcopy(hb.records())
        doc["school_id"] = "example.edu"
        with self.assertRaises(ValueError):
            hb.validate(doc)
        facts = doc["facts"]
        facts["patterns"][0]["components"].remove("GC1")
        with self.assertRaises(ValueError):
            hb.reconcile(facts)
        with self.assertRaises(ValueError):
            hb.verify_text("Table 4. 12071 Table 5. More Than 13")
