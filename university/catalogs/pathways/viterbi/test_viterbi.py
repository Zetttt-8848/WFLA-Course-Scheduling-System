import unittest

from . import records as r
from .geometry import normalized


class Viterbi(unittest.TestCase):
    def test_coverage(self):
        report = r.verify()
        self.assertEqual(report, next(r.progress_rows())["coverage"])
        self.assertEqual(report["paths"], report["full_grids"] + report["emphasis_fragments"])
        self.assertEqual(report["cells"], 1089)
        self.assertEqual(report["unit_fields"], 1088)
        self.assertEqual(report["all_years_with_code_ids"], 15)

    def test_entry_variants(self):
        options = [t for t in r.term_options(1) if t["page"] == 39]
        self.assertEqual(len({o["program_id"] for o in options}), 1)
        self.assertEqual([t["entry_cs"] for t in options], ["103", "102"])
        self.assertEqual([c for o in options for i in o["items"] for c in i["codes"] if c.startswith("CSCI")],
                         ["CSCI 103L", "CSCI 170", "CSCI 102"])
        with self.assertRaises(ValueError):
            list(r.term_options(1, "winter"))

    def test_bme_panels(self):
        options = [t for t in r.term_options(3) if t["page"] == 28]
        self.assertEqual([t["items"][0]["codes"] for t in options],
                         [["EE 202L"], ["BME 404"], ["BISC 320L"]])
        mechanical, = [p for p in r.load_paths() if p["page"] == 28 and p["panel"] == 2]
        self.assertEqual(mechanical["terms"][0]["items"][0]["codes"], ["AME 201"])
        self.assertIsNone(mechanical["terms"][1]["season"])
        self.assertEqual([c for i in mechanical["terms"][1]["items"] for c in i["codes"]],
                         ["MATH 245", "PHYS 152L"])

    def test_color_and_suffix(self):
        tables, _ = [t for t in r.term_options(2) if t["page"] == 39]
        # A second red "6" exists in the text layer of the red cell. Only white 4 is visible.
        self.assertEqual(tables["items"][3]["units"], "4")
        self.assertEqual(normalized("MATH 226/229"), (None, ["MATH 226", "MATH 229"], "slash_review"))
        self.assertEqual(normalized("CSCI 310 or 353 or 356 or 360")[1],
                         ["CSCI 310", "CSCI 353", "CSCI 356", "CSCI 360"])

    def test_requisites(self):
        bio, = [t for t in r.term_options(4) if t["page"] == 27]
        self.assertEqual(bio["items"][2]["explicit_prereq"], ["BME 210"])
        self.assertEqual(bio["items"][2]["explicit_coreq"], ["EE 202"])
        for entry in r.term_options(1):
            for i in entry["items"]:
                self.assertNotIn("explicit_coreq", i)
