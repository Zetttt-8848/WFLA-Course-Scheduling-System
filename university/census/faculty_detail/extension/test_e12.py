from copy import deepcopy
import unittest

from . import e12


class TestAnnualActivity(unittest.TestCase):
    def setUp(self):
        self.doc = e12.read(e12.FILE)
        self.facts = self.doc["facts"]

    def test_scope(self):
        rows = e12.validate(self.doc)
        self.assertEqual(len(rows), 41)
        self.assertEqual(sum(r["observed_cells"] for r in rows), 804)
        self.assertEqual(sum(r["complete_equations"] for r in rows), 554)
        self.assertEqual(sum(r["observed_cells"] == 21 for r in rows), 18)
        self.assertEqual(sum(r["reported_minus_estimated_fte"] != 0 for r in rows), 6)
        self.assertEqual(sum(r["fte_divisor"] == 45 for r in rows), 9)
        self.assertEqual({r["school_id"] for r in e12.progress_rows()}, set(e12.schools()))

    def test_annual_denominators(self):
        controls = self.doc["controls"]
        self.assertEqual(controls["usc.edu"]["annual_minus_fall_ug"], 2205)
        self.assertEqual(controls["usc.edu"]["credit_hours_per_annual_ug"], 28.615503)
        self.assertEqual(self.facts[e12.HEAD]["usc.edu"]["2"], 22835)
        self.assertEqual(self.facts[e12.ACT]["usc.edu"]["CDACTUA"], 653435)
        self.assertIsNone(self.facts[e12.HEAD]["caltech.edu"]["42"])
        self.assertEqual(controls["mit.edu"]["reported_minus_estimated_fte"], -277)
        self.assertEqual(self.facts[e12.ACT]["mit.edu"]["XFTEUG"], "R")
        self.assertEqual(self.facts[e12.IC]["mit.edu"]["CALSYS"], 4)
        self.assertEqual(self.facts[e12.IC]["umich.edu"]["CALSYS"], 3)

    def test_independent_aggregation_and_fte(self):
        def tables():
            return [deepcopy(self.facts[key]["usc.edu"]) for key in (e12.ACT, e12.HEAD, e12.IC)]
        for idx, name, value in [(1, "20", 1), (1, "3", None), (1, "42", 0), (0, "CDACTUA", 99),
                                  (0, "XCDACTUA", "G"), (0, "FTEUG", 1), (2, "CALSYS", 2)]:
            data = tables()
            data[idx][name] = value
            with self.assertRaises(ValueError):
                e12.reconcile("usc.edu", *data, 20630)

    def test_release_and_missing_rows(self):
        raw = b"UNITID,EFFYALEV,XEYTOTLT,EFYTOTLT\n10,2,R,120\n"
        record = e12.select(e12.HEAD, raw, {"test": 10})["test"]
        self.assertIsNone(record["42"])
        self.assertEqual(record["2"], 120)
        with self.assertRaises(ValueError):
            e12.select(e12.HEAD, raw + b"10,2,R,120\n", {"test": 10})
        with self.assertRaises(ValueError):
            e12.select(e12.HEAD, raw.replace(b",R,", b",G,"), {"test": 10})
        self.doc["sources"][e12.IC]["member"] = "ic2024.csv"
        with self.assertRaises(ValueError):
            e12.validate(self.doc)
