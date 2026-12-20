import unittest
from . import records as r


class Departments(unittest.TestCase):
    def test_data(self):
        audited = r.verify()
        self.assertEqual(audited, {row["school_id"]: row["coverage"] for row in r.progress_rows()})
        self.assertEqual(sum(d["linked_directory_ids"] for d in audited.values()), 5)

    def test_duke(self):
        self.assertEqual(r.clock("12:05PM"), "12:05")
        self.assertEqual(r.clock("12:05AM"), "00:05")
        self.assertEqual(r.duke_schedule("Schedule: TTH 1:25PM - 2:40PM LSRC D106")["days"], "TR")
        self.assertIsNone(r.duke_schedule("Schedule:"))
        with self.assertRaises(ValueError):
            r.duke_schedule("Schedule: TTH 1:25PM - 2:40PM unrecognized text")
        rows = r.load_profiles()[r.D]["sections"]
        self.assertEqual([p["code"] for p in rows if not p["meeting"]], ["COMPSCI 178A", "COMPSCI 378A"])
        self.assertEqual([r.duke_type(n) for n in (99, 100, 500, 700)],
                         ["special_0_99", "undergraduate", "graduate_open_advanced", "graduate_only"])

    def test_princeton(self):
        profile = r.load_profiles()[r.P]
        self.assertEqual({x["degree"] for x in profile["programs"]}, {"B.S.E.", "A.B."})
        for term in ("Fall 2026", "Spring 2027"):
            codes = {x["code"] for x in profile["offerings"] if x["term"] == term and x["independent_or_thesis"]}
            self.assertEqual(len(codes), 5)
            self.assertIn("COS 498A" if term.startswith("Fall") else "COS 499A", codes)

    def test_virginia(self):
        rules = r.RULES[r.V]
        self.assertIn(["ECON 3020"], rules["required_one_per_group"])
        self.assertNotIn(["ECON 3020"], rules["end_semester_6"]["required_one_per_group"])
        self.assertEqual(sum(rules["concentrations"]["Financial Economics"]["stackable_half_terms"].values()), 3)

    def test_harvard(self):
        paths = r.load_profiles()[r.H]["samples"]
        self.assertEqual([p["track"] for p in paths], ["basic", "honors", "joint", "joint", "MBB"])
        self.assertEqual([row["one_of"] for p in paths for row in p["rows"] if len(row["one_of"]) > 1],
                         [["CS 50", "CS 51"]])
