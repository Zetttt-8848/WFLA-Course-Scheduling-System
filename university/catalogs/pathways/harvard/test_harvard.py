from copy import deepcopy
import unittest

from . import policies, records, sources
from .recheck import inspect_table
from ...model import read_rows


class FieldsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = records.programs()
        cls.ch = {p["first"]: p for p in cls.rows}

    def test_ids(self):
        result = records.verify()
        self.assertEqual((result["directory_ids"], result["chapters"]), (50, 51))
        self.assertEqual(self.ch[163]["name"], "Human Evolutionary Biology")
        self.assertIn("Behavior", self.ch[163]["heading"])
        self.assertIsNone(self.ch[266]["program_id"])
        self.assertEqual(next(records.progress_rows())["coverage"], result)
        self.assertTrue(sources.page_url(15).endswith("#page=16"))

    def test_missingness(self):
        self.assertIsNone(self.ch[81]["series"][1]["counts"]["2025-2026"])
        self.assertIsNone(self.ch[100]["series"][0]["as_of"])
        self.assertEqual(self.ch[100]["series"][1]["missing_reason"], "new_not_applicable")
        ese = self.ch[113]["series"][2]
        self.assertIsNone(ese["counts"]["2017-2018"])
        self.assertEqual(ese["counts"]["2018-2019"], 0)
        self.assertEqual(self.ch[276]["series"][2]["page"], 279)
        self.assertEqual(len(list(records.enrollment_series())), 153)
        totals = list(records.totals(self.rows))
        self.assertEqual([s["first_plus_minus_second_plus"] for s in totals], [0, 8, 4, -4, -3, 0, 0, 0, 0, 0])
        self.assertEqual(list(totals[-1]["sums"].values()), [5582, 396, 396])
        self.assertEqual(list(records.totals([p for p in self.rows if p["program_id"]]))[-1]["sums"]["field"],
                         5572)

    def test_routes(self):
        self.assertEqual(self.ch[108]["routes"][2]["courses"], {"values": [6, 8]})
        self.assertEqual(self.ch[64]["routes"][0]["courses"], {"min": 11, "max": 14})
        joint = next(q for q in self.ch[216]["routes"] if q["route"] == "joint_primary")
        self.assertEqual(joint["credits"], {"values": [36]})
        self.assertIsNotNone(joint["flag"])
        self.assertIsNone(self.ch[153]["routes"][3]["credits"])
        for invalid in ("-3", "7-6", "3|3", "1+2", "0"):
            with self.assertRaises(ValueError):
                records.quantities(invalid)

    def test_scope_and_timing(self):
        self.assertEqual(self.ch[75]["groups"][0]["years"], [1, 2, 3])
        self.assertEqual(self.ch[173]["groups"][0]["season"], "spring")
        self.assertEqual(self.ch[100]["groups"][0]["season"], "first")
        self.assertIsNone(self.ch[100]["groups"][0]["years"])
        intro = [g for g in self.ch[227]["groups"] if g["scope"].startswith("General introduction")]
        self.assertEqual([(g["relation"], g["years"]) for g in intro],
                         [("advised", [1]), ("deadline", [2])])
        self.assertEqual(self.ch[210]["groups"][2]["select"], 2)
        self.assertEqual(self.ch[64]["groups"][0]["options"][0], ["MATH MA", "MATH MB", "MATH 1B"])
        self.assertEqual(len(list(records.rule_sets())), 239)

    def test_mit_labels(self):
        options = {r["mit"]: r for r in policies.mit_options()}
        self.assertEqual(set(options), {"6.1000", "6.1010", "6.1020", "6.390", "6.790", "15.4371"})
        self.assertIsNone(options["6.390"]["catalog_ug"])
        self.assertEqual({v["target"] for v in options["6.390"]["statistics"]}, {"CS 181", "COMPSCI 1810"})
        self.assertEqual(options["6.1020"]["catalog_ug"]["prereq"], "6.1010")
        self.assertIsNone(options["6.1020"]["fall_2026_ug"])
        self.assertEqual(options["6.1000"]["fall_2026_ug"]["course"], "6.1000")
        self.assertTrue(all(r["seats"] is None and r["harvard_credits"] is None for r in options.values()))

    def test_college_policy(self):
        self.assertEqual(policies.policy_holds(double=True, shared_credits=8), [])
        self.assertEqual(policies.policy_holds(double=True, shared_credits=9), ["shared_credit_limit"])
        self.assertEqual(policies.policy_holds(joint=True, shared_credits=9), [])
        self.assertEqual(policies.policy_holds(double=True, joint=True, degree="SB", honors_fields=2),
                         ["joint_plus_double", "SB_double", "honors_limit"])
        with self.assertRaises(ValueError):
            policies.policy_holds(double=True, shared_credits=True)

    def test_pdf_audit_synthetic(self):
        ch = next(r for r in read_rows(records.RELEASE / "tables.jsonl") if r["first"] == 276)
        header = "Number of Concentrators as of December 2025 " + " ".join("AY " + y for y in records.YEARS)
        pages = {278: header + "\n", 279: ""}
        for page, row in ch["series"]:
            pages[page] += "Label\n" + " ".join(str(n) for n in row) + "\n"
        self.assertEqual(inspect_table(ch, pages), [])
        bad = deepcopy(pages)
        bad[279] += " " + bad[279]
        self.assertTrue(inspect_table(ch, bad))
        bad = deepcopy(pages)
        bad[278] = bad[278].replace("2016", "2015")
        self.assertIn("header_order", inspect_table(ch, bad))
        bad = deepcopy(pages)
        bad[278] = bad[278].rstrip() + "279"
        self.assertTrue(inspect_table(ch, bad))


if __name__ == "__main__":
    unittest.main()
