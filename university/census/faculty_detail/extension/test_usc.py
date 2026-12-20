from copy import deepcopy
import unittest

from . import usc


class TestUSC(unittest.TestCase):
    def setUp(self):
        self.doc = usc.read(usc.FILE)
        self.facts = self.doc["facts"]

    def test_totals_and_scopes(self):
        summary = usc.validate(self.doc)
        self.assertEqual(len(summary), 14)
        self.assertEqual(len(list(usc.progress_rows())), 14)
        self.assertEqual(self.facts["first"]["campuses"], [3648, 118])
        self.assertIsNone(self.facts["transfer"]["campuses"])
        self.assertEqual(self.facts["transfer"]["new"], 1543)
        self.assertEqual(self.facts["cs"]["Total"], 1587)
        self.assertEqual(self.facts["viterbi"]["Fall 2025"], {"ug": 2789, "graduate": 6307})
        self.assertEqual(self.doc["controls"]["chem"]["AY2020-21"], [22, 22, 33, 60, 137])
        self.assertEqual(self.doc["controls"]["chem"]["AY2019-20"][-1], 152)
        self.assertEqual(self.doc["controls"]["chem"]["AY2018-19"][-1], 179)
        self.assertEqual(self.facts["ise"], {"Industrial and Systems Engineering": 200})
        self.assertEqual(self.doc["engineering"]["ise"]["term"], "undated")

    def test_distinguish_rounded_censored_and_missing(self):
        first, transfer = (self.facts[k]["percent"] for k in ("first", "transfer"))
        self.assertEqual(first["OT"], "<1%")
        self.assertNotIn("OT", transfer)
        self.assertEqual([first["Viterbi"], transfer["Viterbi"]], ["12%", "9%"])
        for key, field in (("first", "OT"), ("transfer", "Mann")):
            copy = deepcopy(self.facts)
            copy[key]["percent"][field] = "0%"
            with self.assertRaises(ValueError):
                usc.reconcile(copy)

    def test_fail_on_unreconciled_margin(self):
        for key, field in (("first", "new"), ("cs", "CSCI")):
            copy = deepcopy(self.facts)
            copy[key][field] += 1
            with self.assertRaises(ValueError):
                usc.reconcile(copy)

    def test_manual_image_locked(self):
        with self.assertRaises(ValueError):
            usc.extract("chem_table", b"interchanged chart")
        self.doc["sources"]["chem_table"]["observed_sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            usc.validate(self.doc)
        self.facts["chem_table"]["AY2018-19"]["PT"][1] = 1
        with self.assertRaises(ValueError):
            usc.reconcile(self.facts)
