from copy import deepcopy
from itertools import product
import unittest

from ..uva_register import records as timetable
from . import packing, records


class PairChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.roster = list(timetable.sections())
        cls.paths = {x["id"]: x for x in records.paths()}
        cls.trials = {x["id"]: x for x in records.trials()}
        cls.table = records.comparisons()

    def pair(self, path, minutes, link="not_applicable"):
        row, = (p for p in self.table["conditional_pairs"] if p["path"] == path and
                p["break_minutes"] == minutes and p["paired_components"] == link)
        return self.trials[row["fall"]], self.trials[row["spring"]]

    def test_all_bounds_and_sources(self):
        s = records.verify()
        self.assertEqual((15, 45, 324), (s["sources"], s["course_rules"], s["distinct_class_keys_in_domains"]))
        self.assertEqual((94, 94, 76, 76), (s["distinct_term_trials"], s["term_bounds_closed"],
                                            s["conditional_pairs"], s["pair_bounds_closed"]))
        self.assertEqual(9, len(self.table["catalog_differences_vs_department"]))

    def test_rule_separation(self):
        rules = records.rules()["catalog"]
        self.assertEqual([["CHE 4475"]], rules["CHE 4474"]["co"])
        self.assertEqual([["CHE 4474"]], rules["CHE 4475"]["co"])
        self.assertEqual([["STS 4500"]], rules["STS 4600"]["before"])
        self.assertIn("in_residence", rules["STS 4600"]["conditions"])
        self.assertEqual(["first_year_rodman"], rules["ENGR 1410"]["conditions"])
        self.assertEqual("same", next(r for r in self.paths["core_fall_1112"]["rule_evidence"]
                                      if r.get("kind") == "co" and r["course"] == "CHEM 1411")["status"])
        self.assertEqual("previous", next(r for r in self.paths["core_spring_1112"]["rule_evidence"]
                                          if r.get("kind") == "co" and r["course"] == "CHEM 1411")["status"])
        self.assertTrue(any(x["status"] == "previous_check_coreq_policy"
                            for x in self.paths["chemical_y2_core"]["rule_evidence"]))

    def test_freshman_component_shape(self):
        for row in self.table["intro_cs"]:
            code = row["course"]
            layers = row["components"]
            if code == "CS 1110":
                self.assertEqual([2, 4], [v["classes"] for v in layers])
                self.assertEqual([[[50, 50, 50]], [[75]]], [v["weekly_pattern_minutes"] for v in layers])
            if code == "CS 1111":
                self.assertEqual(0, layers[0]["classes"])
            if code == "CS 1112":
                self.assertEqual([[[75, 75, 75]]], [v["weekly_pattern_minutes"] for v in layers])
        a, b = self.pair("core_spring_1110", 10, "first_digit")
        self.assertEqual((867, 73157), (a["clock_and_pairing_tuples"], b["clock_and_pairing_tuples"]))
        self.assertEqual([175, 210], [a["packed"], b["packed"]])
        self.assertEqual((10, 15), (a["units"], b["units"]))
        self.assertTrue(all(not x["program_id"] for x in self.paths.values() if x["year"] == 1))

    def test_association_sensitivity(self):
        a, _ = self.pair("chemical_y2_expanded", 11, "first_digit")
        b, _ = self.pair("chemical_y2_expanded", 11, "any")
        self.assertEqual((3, 43), (a["clock_and_pairing_tuples"], a["upper"]))
        self.assertEqual((42, 75), (b["clock_and_pairing_tuples"], b["upper"]))

    def test_senior_lab_removal(self):
        for row in self.table["senior_lab_removals"]:
            expected = 30 if row["gap"] == 10 else (0 if row["removed"] == "16495" else 15)
            trial = self.trials[row["trial"]]
            self.assertEqual(expected, trial["upper"])
            self.assertEqual(expected, packing.replay(self.roster, trial))
        spring = self.pair("chemical_y3_core", 11)[1]
        self.assertEqual(0, spring["clock_and_pairing_tuples"])

    def test_independent_senior_grid(self):
        # Direct Cartesian product over the 78 raw choices. Weekly rows share the same fall date span.
        for gap, count, upper in ((10, 47, 45), (11, 14, 15)):
            a, b = self.pair("chemical_y4_core", gap)
            by_number = {r["class_id"]: r for r in self.roster if r["term"] == "2026_fall"}
            labs = ["16114", "16115", "16495"]
            sts = [i for i, r in by_number.items() if r["course"] == "STS 4500"]
            valid = []
            for lab, seminar in product(labs, sts):
                grid = []
                for cid in ("16916", "16917", "16055", lab, seminar):
                    m, = by_number[cid]["meetings"]
                    self.assertEqual(("2026-08-25", "2026-12-08"), (m["first"], m["last"]))
                    for day in m["days"]:
                        grid.append((day, packing.minutes(m["start"]), packing.minutes(m["end"])))
                grid.sort()
                if all(d != f or s-e >= gap for (d, _, e), (f, s, _) in zip(grid, grid[1:])):
                    valid.append((lab, seminar))
            self.assertEqual(count, len(valid))
            self.assertEqual(upper, sum(by_number[j]["capacity"] for j in {l for l, _ in valid}))
            self.assertEqual(count, a["clock_and_pairing_tuples"])
            self.assertEqual(upper, a["packed"])
            self.assertEqual(45, b["upper"])

    def test_multiplicity_not_real_seats(self):
        a = deepcopy(self.pair("chemical_y4_core", 10)[0])
        a["allocation"][0][0] = 56
        with self.assertRaises(ValueError):
            packing.replay(self.roster, a)
        spec = deepcopy(a["spec"])
        spec["courses"] = ["APMA 1110"]  # two fall sections with combined seats
        with self.assertRaises(ValueError):
            packing.solve(self.roster, spec)

    def test_dates_and_one_minute_boundary(self):
        def block(first, last, start, end):
            return [packing.clock({"first": first, "last": last, "days": "R", "start": start, "end": end})]
        x = block("2026-08-25", "2026-10-11", "13:00", "13:50")
        for s, t in (("2026-10-12", "2026-12-08"), ("2026-10-09", "2026-10-10")):
            self.assertTrue(packing.compatible(x, block(s, t, "13:00", "13:50"), 10))
        y = block("2026-10-08", "2026-10-08", "14:00", "18:00")
        self.assertTrue(packing.compatible(x, y, 10))
        self.assertFalse(packing.compatible(x, y, 11))


if __name__ == "__main__":
    unittest.main()
