from copy import deepcopy
from unittest import TestCase

from . import audit, parse, records as r


class SilentAdvisors(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plans = {p["id"]: p for p in r.load_paths()}
        cls.checks = {p["id"]: p for p in r.checks()}

    def test_integrity(self):
        report = r.verify()
        self.assertEqual(report["index_titles"], 33)
        self.assertEqual(report["documents"], 31)
        self.assertEqual([report["terms"], report["slots"]], [257, 1676])
        self.assertEqual(report["by_duration"], {"8": 25, "9": 3, "10": 3})
        self.assertEqual(report["directory"]["sample_with_four_year_codes"], 13)
        self.assertEqual(len(list(r.programs())), 17)
        self.assertEqual(len({p["program_id"] for p in self.plans.values() if p["program_id"]}), 15)
        self.assertIsNone(self.plans["t162"]["program_id"])
        self.assertEqual(len(self.plans["t314"]["program_ids"]), 2)
        self.assertEqual(self.plans["t314"]["terms"][-1]["year"], 5)
        self.assertEqual(self.plans["t314"]["terms"][-1]["season"], "fall")
        self.assertEqual(set(r.policies()["missing"]), {"t315", "t189"})

    def test_interarts_shared_degree(self):
        joint = r.policies()["interarts"]
        self.assertEqual(len(set(joint["program_ids"])), 2)
        self.assertEqual(sum(joint["stamps_table"].values()), joint["total_min"])
        self.assertEqual(sum(joint["stamps_prose"].values()), joint["total_min"])
        self.assertEqual(joint["stamps_table"]["studio_required"]+joint["stamps_table"]["studio_elective"], 63)
        self.assertEqual(joint["stamps_prose"]["studio"], 66)
        self.assertTrue(joint["split_conflict"])
        self.assertEqual(joint["academic"]["every_fall"], "INTPERF 160")
        self.assertFalse({pid for metric, pid, u in r.support() if metric == "sample"} & set(joint["program_ids"]))

    def test_credits(self):
        totals = [q["relation"] for c in self.checks.values() for q in c["terms"]]
        self.assertEqual([totals.count(k) for k in ("equal", "overlap", "disjoint")], [250, 2, 5])
        self.assertEqual(self.checks["t207"]["terms"][0]["item_sum"], [14.5, 14.5])
        self.assertEqual(self.checks["t207"]["terms"][0]["stated"], [15.5, 15.5])
        self.assertEqual(self.checks["t383"]["scenarios"][0]["sum"], [118, 119])
        self.assertTrue(self.checks["t383"]["scenarios"][0]["below_degree_min_even_at_max"])
        self.assertEqual(self.checks["t270"]["teacher"]["methods_anomalies"],
                         {"Music Education 342": [[2, 2], [3, 3]]})

    def test_teaching(self):
        rule = r.policies()["teacher_education"]
        self.assertEqual(rule["student_teaching"]["grade_min"]["300_MUSED"], "B-")
        self.assertEqual(rule["student_teaching"]["teaching_major_gpa_min"], 2.5)
        for k in rule["instrumental"]:
            p = self.plans[k]
            for case in audit.cases(p):
                methods = [code for t in p["terms"] for cell in t["items"] if cell["line"] not in case["omit"]
                           for code in cell["codes"] if code in audit.PAIR]
                self.assertEqual(methods, [case["music_ed"]])
        self.assertEqual(len(self.checks["t318"]["scenarios"]), 4)
        self.assertEqual(len(self.checks["t270"]["scenarios"]), 1)
        self.assertEqual([v["units_envelope"] for v in r.term_options(3, "fall", key="t291")],
                         [[18, 18], [15, 15]])
        self.assertEqual(len(list(r.term_options(5, "winter", key="t314"))), 0)

    def test_acting_format_projection(self):
        fixed = self.checks["t234"]["fixed_lines"]
        self.assertEqual(len(fixed), 21)
        self.assertIn(69, fixed)
        self.assertNotIn(70, fixed)
        choices = list(r.term_options(1, "fall", key="t234"))
        self.assertEqual(len(choices), 4)
        self.assertTrue(all(("placement" in s["conditions"]) == ("Theatre 250" in s["codes"]) for s in choices))
        self.assertEqual(len({tuple(v["codes"]) for v in choices}), 4)
        self.assertTrue(all(v["units_envelope"] == [14, 14] for v in choices))

    def test_conservative_slots(self):
        slot = parse.item(1, "* Theory 137 OR Theory 139 and Theory 149 (3 credits)")
        self.assertEqual(slot["branches"], [["Theory 137"], ["Theory 139", "Theory 149"]])
        self.assertEqual(parse.item(2, "* 400-level Theory (3 credits)")["codes"], [])
        self.assertEqual(parse.item(3, "* Performance 420 (4 credits)")["codes"], [])
        self.assertEqual(parse.item(4, "* PAT 400 (0.5 credits)")["units"], [0.5, 0.5])
        self.assertRaises(ValueError, parse.item, 5, "* Unknown 201 (3 credits)")
        self.assertRaises(ValueError, parse.item, 6, "* Jazz 123")
        self.assertRaises(ValueError, parse.item, 7, "* Theory 105 (3 credits) OR Jazz 202 (2 credits)")
        self.assertRaises(ValueError, parse.item, 8, "* Dance 166 (4-3 credits)")
        self.assertRaises(ValueError, list, r.term_options(1, "spring"))

    def test_drift(self):
        p = deepcopy(self.plans["t318"])
        p["terms"][0]["season"] = "winter"
        self.assertRaises(ValueError, audit.audit, p)
        p = deepcopy(self.plans["t234"])
        del p["terms"][0]["items"][0]["term_required"]
        self.assertRaises(ValueError, audit.audit, p)
        p = deepcopy(self.plans["t291"])
        for term in p["terms"]:
            for x in term["items"]:
                x.pop("exclusive", None)
        self.assertRaises(ValueError, audit.audit, p)
