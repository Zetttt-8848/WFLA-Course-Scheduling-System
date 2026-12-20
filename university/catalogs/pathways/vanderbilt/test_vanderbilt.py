from unittest import TestCase

from . import records, rules
from .paths import ENTRY, slot
from .programs import BCB, labels


class VanderbiltTest(TestCase):
    def test_origins(self):
        totals = records.verify()
        self.assertEqual(totals, next(records.progress_rows())["coverage"])
        self.assertEqual((totals["linked_ids"], totals["as_majors"], totals["distinct_bodies"]), (46, 46, 33))
        self.assertEqual(totals["named_lists"], 44)

    def test_major_regions(self):
        data = {p["name"]: p for p in records.programs()}
        self.assertEqual([v["hours"] for v in data[BCB]["variants"]], [[32, 32], [40, 40]])
        self.assertEqual([v["hours"] for v in data["Physics"]["variants"]], [[31, 32], [40, 41]])
        self.assertNotIn("HIST 3000W", data["Economics"]["variants"][0]["labels"])
        self.assertIn("HIST 3000W", data["Economics and History"]["variants"][0]["labels"])
        self.assertEqual(labels("Fall 2025, PSY-PC 2110, above ECON 3035, MATH 2800 or above"), ["PSY-PC 2110"])

    def test_grouped_slots(self):
        lab = slot("BSCI 1511 & 1511L or 1512L (4)", 1)
        self.assertEqual((lab["kind"], lab["hours"]), ("lecture_and_one_lab", 4))
        self.assertEqual(lab["labels"], ["BSCI 1511", "BSCI 1511L", "BSCI 1512L"])
        route = records.term_options(1, "fall", track="biochemistry", placement=ENTRY[0])
        self.assertEqual(route["scope"], "AXLE_legacy")
        self.assertTrue(all("season" not in item for item in route["unplaced"]))
        self.assertTrue(any(item["hours"] is None for item in route["items"]))
        self.assertRaises(ValueError, records.term_options, 1, "fall", track="BS", placement=ENTRY[1])

    def test_partial_eligibility(self):
        r = records.read_json(records.RELEASE / "rules.json")[BCB]
        check = rules.unresolved_bcb
        self.assertIsNone(check("BSCI 2520", [], [], r))
        self.assertEqual(check("CHEM 3710", ["CHEM 2212"], ["BSCI 2520"], r),
                         {"bs_prerequisites": [], "bs_prior_or_concurrent": []})
        self.assertEqual(check("CHEM 3710", [], ["CHEM 2212", "BSCI 2520"], r)["bs_prerequisites"],
                         [["CHEM 2222", "CHEM 2212"]])
        self.assertEqual(check("BCB 4966", ["instructor_permission"], [], r)["bs_prerequisites"], [])
