"""Independent subset enumeration and denominator tests."""

from itertools import combinations
from unittest import TestCase

from ..relocations.review import NONE
from .report import markdown
from .review import HERE, build, compare_demand, progress_rows, removals, scaled, writing_route


class SeminarDemandTests(TestCase):
    def setUp(self):
        self.packet = build()
        self.cases = self.packet["sources"]["cases"]

    def test_scope(self):
        rows = list(progress_rows())
        self.assertEqual(len(rows), 5)
        self.assertEqual({r["school_id"] for r in rows}, set(self.cases))
        self.assertEqual(len({r["run_id"] for r in rows}), 5)
        for d in [*rows, self.packet, self.packet["illustrative_closures"]]:
            self.assertEqual(d["status"], "reference_only")
            self.assertEqual({k: d[k] for k in NONE}, NONE)
        self.assertFalse(self.packet["holdout_eligible"])

    def test_princeton(self):
        case = self.cases["princeton.edu"]
        x = compare_demand("princeton.edu", case)
        self.assertEqual(x["reported_turnaways"], 83)
        self.assertIsNone(x["eventual_unserved"])
        high = x["conditional_all_applications_upper"]
        self.assertEqual(high, 489)
        self.assertGreater(98 * 100, high * 20)
        self.assertLessEqual(98 * 100, (high + 1) * 20)
        for field in ("first_choice_applications", "slots", "explicit_turnaways", "per_team"):
            with self.assertRaises(ValueError):
                compare_demand("princeton.edu", {**case, field: case[field] + 1})

    def test_unknown_turnaways(self):
        for school, excess in (("harvard.edu", 184), ("northwestern.edu", 25)):
            case = self.cases[school]
            d = compare_demand(school, case)
            self.assertEqual(d["excess_over_listed_capacity"], excess)
            self.assertIsNone(d["reported_turnaways"])
            self.assertIsNone(d["eventual_unserved"])
            with self.assertRaises(ValueError):
                compare_demand(school, dict(case, explicit_turnaways=excess))

    def test_routing(self):
        rule = self.cases["stanford.edu"]
        keys = ("A1", "A2", "B", "C", "D", "E", "F")
        for state, needed in (("admitted", 0), ("waitlisted", 7), ("not_admitted", 7)):
            result = writing_route(state, keys, rule)
            self.assertEqual(result["ranked_options_active"], needed)
            self.assertIsNone(result["final_assignment"])
            self.assertEqual(result["requirements"], 1)
        for bad in (keys[1:], keys + ("G",), keys[1:] + ("A2",), ("",) + keys[1:]):
            with self.assertRaises(ValueError):
                writing_route("admitted", bad, rule)

    def test_published_mismatch(self):
        data = self.packet["literature_check"]
        self.assertEqual(data["preference_base"], 289)
        a = data["reports"]["approximate"]
        self.assertEqual([a[k] for k in ("rank_residual", "seminar_residual", "occupancy_residual")],
                         [1, 1, 12])
        self.assertTrue(a["reported_matches_cohort"])
        self.assertFalse(a["reported_matches_specified"])
        self.assertEqual(scaled(283, 308), "91.9")
        self.assertEqual(scaled(283, 289), "97.9")
        self.assertEqual(scaled(289, 308), "93.8")
        self.assertEqual(scaled(1, 16), "6.3")
        self.assertIsNone(data["implemented_allocations"])

    def test_subsets_independent(self):
        rows = self.packet["illustrative_closures"]["rows"]
        self.assertEqual(sum(r["possible_subsets"] for r in rows), 2**22)
        occupancy = [0, 0, 5, 15] + [16] * 18
        for k in range(5):
            population = [sum(t) for t in combinations(occupancy, k)]
            r = rows[k]
            self.assertEqual((r["possible_subsets"], r["min_displaced"], r["max_displaced"]),
                             (len(population), min(population), max(population)))
            self.assertEqual(r["unavoidable_seat_deficit"], max(0, k * 16 - 44))
        d = self.cases["cmu.edu"]
        d["models"]["exact"]["occupancy"]["0"] += 1
        with self.assertRaises(ValueError):
            removals(d)

    def test_readme(self):
        rendered = markdown(self.packet)
        self.assertEqual(rendered, (HERE / "README.md").read_text("utf8"))
        for case in self.cases.values():
            for url in case["sources"].values():
                self.assertIn(url, rendered)
