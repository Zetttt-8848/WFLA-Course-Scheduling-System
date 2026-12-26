from unittest import TestCase

from ..common import digest
from . import berkeley_paths as p


class BerkeleyPaths(TestCase):
    def test_sample(self):
        plans = p.plans()
        self.assertEqual((len(plans), sum(len(r["fall_slots"]) for r in plans)), (46, 166))
        self.assertEqual(plans[19]["fall_slots"][1], {"tag": "prior_code_math_1a", "choices": [["MATH 51"]]})
        self.assertEqual(plans[18]["year"], "3.5")
        self.assertEqual(plans[18]["fall_slots"][0]["tag"], "upper_technical")
        self.assertEqual(len(list(p.progress_rows())), 1)

    def test_link(self):
        published = p.offerings()
        self.assertEqual(len(published), 18)
        self.assertEqual(published["COMPSCI 61C"]["ccns"]["LEC"], ["29121"])
        self.assertEqual(len(published["EECS 151LA"]["ccns"]["LAB"]), 3)
        variants = list(p._bundles(p.plans(), published))
        self.assertEqual(len(variants), 70)
        tables = {r["table"] for r in variants if len(r["named_courses"])-len(r["unknown_units"]) >= 2}
        self.assertEqual(len(tables), 25)
        sample, = [v for v in variants if v["table"] == 25]
        self.assertEqual(sample["known_units"], 12)
        self.assertEqual(sample["unresolved_slots"], ["lower_hss"])
        self.assertIsNone(sample["observed_students"])
        self.assertTrue(any("EECS 151LA" in r["named_courses"] for r in variants))
        self.assertTrue(all(not {"EECS 151LA", "EECS 151LB"} <= set(r["named_courses"]) for r in variants))
        self.assertTrue(any(not r["named_courses"] for r in variants))
        self.assertTrue(any("physics_5b_plus_bl" in r["unresolved_slots"] for r in variants))

    def test_fail_closed(self):
        d = p.read(p.FILE)
        d["facts"]["plans"][2]["year"] = "2"
        d["sources"]["sample"]["selected_sha256"] = digest(d["facts"])
        with self.assertRaises(ValueError):
            p.validate(d)
        with self.assertRaises(ValueError):
            p._slot("Unidentified elective")
