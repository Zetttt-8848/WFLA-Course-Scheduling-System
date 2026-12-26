"""Check only institutional curriculum templates, without any student-level inputs."""
from copy import deepcopy
from pathlib import Path
from shutil import copytree
import tempfile
import unittest

from . import records, screen


class TestChemical(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy = records.rules()
        cls.charts = {c["route"]: c for c in records.load_paths()}

    def test_release(self):
        summary = records.verify()
        self.assertEqual([summary[k] for k in ("positions", "slots", "with_exact_codes", "explicit_slot_units")],
                         [30, 163, 132, 60])
        self.assertEqual(len({p["program_id"] for p in self.charts.values()}), 1)
        self.assertTrue(all(p["cohort"] is None for p in self.charts.values()))
        self.assertTrue(self.charts["pre_med_guidance"]["guidance_only"])
        self.assertEqual(sum(1 for key, _, _ in records.support() if key == "sample"), 1)
        self.assertTrue(all(p["source_sha256"] is None for p in records.sources()))

    def test_accelerated(self):
        p = self.charts["accelerated"]
        self.assertIsNone(p["document_date"])
        self.assertEqual(p["prior_block"]["printed_units"], 29)
        self.assertEqual(len(p["prior_block"]["items"]), 9)
        self.assertTrue(all(not t["year"] and not t["season"] for t in p["terms"]))
        self.assertEqual([t["printed_units"] for t in p["terms"]], [18, 17, 17, 17, 15, 15])
        item = p["terms"][4]["items"][2]
        self.assertEqual(item["choices"], [["CHE 4474", "CHE 4475"]])
        self.assertEqual(item["units"], [3, 3])
        self.assertEqual(p["terms"][2]["items"][0]["lines"], [261, 262])

    def test_alternatives(self):
        p = self.charts["general"]
        self.assertEqual(p["document_date"], "2023-11-17")
        self.assertTrue(all(t["printed_units"] is None for t in p["terms"]))
        self.assertEqual(sum(not s["units"] for t in p["terms"] for s in t["items"]), 34)
        with self.assertRaises(ValueError):
            screen.screen(p, self.policy)
        variants = list(screen.variants(p))
        self.assertEqual(len(variants), 6)
        self.assertEqual({tuple(v["terms"][2]["items"][3]["selected"]) for v in variants},
                         {("ECE 2200",), ("PHYS 2415", "PHYS 2419")})
        self.assertEqual({v["terms"][4]["items"][2]["selected"][0] for v in variants},
                         {"CHE 4561", "CHEM 3410", "CHEM 3610"})

    def test_prerequisite_editions(self):
        self.assertEqual(set(self.policy["differences"]), {"CHE 3347", "CHE 4445", "CHE 4448"})
        table = self.policy["course_rules"]
        self.assertEqual(len(table["guide_2023"]), 22)
        self.assertEqual(table["web_undated"]["CHE 3347"]["before"][0][0], "CHE 2216")
        self.assertEqual(table["guide_2023"]["CHE 3347"]["before"][0][0], "CHE 2246")
        self.assertEqual(table["guide_2023"]["CHE 4445"]["co"], [])
        self.assertEqual(table["web_undated"]["CHE 4445"]["co"], [["CHE 3322", "MAE 3140"]])
        self.assertEqual(table["guide_2023"]["CHE 4475"]["co"], [["CHE 4474"]])
        self.assertEqual(table["guide_2023"]["CHE 4474"]["co"], [["CHE 4475"]])

    def test_corequisite_sensitivity_and_hole(self):
        p = deepcopy(self.charts["accelerated"])
        a = screen.screen(p, self.policy)
        b = screen.screen(p, self.policy, co_mode="same_only")
        self.assertFalse(a["review"])
        self.assertEqual(a["checks"], {"co": 6, "before": 29, "co_earlier_credit": 2})
        self.assertEqual({x["code"] for x in b["review"]}, {"CHE 2202", "CHE 2216"})
        p["prior_block"] = None
        self.assertTrue(any(x["code"] == "CHE 2215" for x in screen.screen(p, self.policy)["review"]))
        bio = next(screen.variants(self.charts["biotechnology"]))
        self.assertEqual({r["issue"] for r in screen.screen(bio, self.policy)["review"]},
                         {"special_topic_requires_review", "standing_or_permission_unconfirmed"})

    def test_chemistry_replacement(self):
        routes = list(screen.chemistry_routes(self.policy))
        self.assertEqual(len(routes), 6)
        for q in routes:
            self.assertEqual(sum(q["credits"].values()), 17)
            self.assertNotEqual("CHEM 1410" in q["credits"], "CHEM 1810" in q["credits"])
        self.assertEqual(self.policy["chemistry"]["ap_chemistry_labs"], ["CHEM 1411", "CHEM 1421"])

    def test_grade_count_policy(self):
        def result(a, b):
            return screen.progression(self.policy, low_pass_count=a, fail_count=b)
        self.assertEqual(result(1, 0)["status"], "warning")
        self.assertTrue(result(1, 1)["new_core_blocked_by_probation"])
        self.assertTrue(result(2, 0)["new_core_blocked_by_probation"])
        self.assertTrue(result(0, 1)["retake_required"])
        self.assertEqual(result(0, 2)["status"], "review_multiple_failures")
        with self.assertRaises(ValueError):
            result(11, 0)

    def test_wrong_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = copytree(records.RELEASE, Path(tmp) / "data")
            p = folder / "conditions.json"
            p.write_bytes(p.read_bytes().replace(b"CHE 2246", b"CHE 2216"))
            with self.assertRaises(ValueError):
                records.verify(folder)
