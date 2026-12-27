"""Validate evidence boundaries, dated reversals and distinct movement units."""

from copy import deepcopy
from unittest import TestCase

from .report import markdown
from .review import HERE, build, check, contrasts, load, progress_rows


class EventChecks(TestCase):
    def test_population_sources_and_scope(self):
        r = build()
        self.assertEqual(len(r["cases"]), 17)
        self.assertEqual((r["selected_campuses"], r["selected_urls"], r["measurements"]), (15, 30, 44))
        basic = {x["school_id"] for x in r["cases"]}
        extra = {x["school_id"] for x in r["matrix"] if x["room_movement_evidence"]}
        self.assertEqual(basic & extra, {"ucdavis.edu"})
        self.assertEqual(len(basic | extra), r["campuses_including_movements"])
        self.assertEqual(markdown(r), (HERE / "README.md").read_text("utf8"))
        for case in r["cases"]:
            self.assertTrue(all(s["url"] in markdown(r) for s in case["sources"]))

    def test_comparisons_only_within_like_units(self):
        e = load()["events"]
        result = contrasts(e)
        self.assertEqual(result["duke_share_basis_points"], 1375)
        self.assertEqual(result["weaver_announced_restart_shift_calendar_days"], 4)
        self.assertEqual(result["caltech_first_cancellation_to_mixed_return_calendar_days"], 5)
        self.assertEqual(result["bc_original_to_replacement_calendar_days"], 3)
        self.assertEqual(result["madison_notice_to_confirmation_calendar_days"], 22)
        for field, value in (("unit", "students"), ("value", 1000), ("qualifier", "about")):
            changed = deepcopy(e)
            changed["duke_west"]["measures"][2][field] = value
            with self.assertRaises(ValueError):
                contrasts(changed)

    def test_no_spurious_precision(self):
        e = load()["events"]
        self.assertEqual([m["qualifier"] for m in e["madison_vilas"]["measures"][-2:]],
                         ["about", "greater_than"])
        self.assertEqual(e["weaver"]["measures"][0]["qualifier"], "superseded")
        self.assertEqual(e["ucla_fire"]["measures"][0]["qualifier"], "planned")
        self.assertEqual(e["ucla_fire"]["measures"][1]["qualifier"], "reported")
        self.assertEqual(e["berkeley_power"]["measures"][1]["qualifier"], "conditional")

    def test_compromised_or_unqualified_inputs(self):
        for field, value in (("source", -1), ("value", True), ("qualifier", "confirmed"), ("value", 81)):
            data = load()
            data["events"]["duke_west"]["measures"][1][field] = value
            with self.assertRaises(ValueError):
                check(data)
        data = load()
        data["screened_domains"].pop()
        with self.assertRaises(ValueError):
            check(data)
        data = load()
        data["events"]["weaver"]["sources"][0]["url"] = "https://wfu.edu.example.org/"
        with self.assertRaises(ValueError):
            check(data)

    def test_ledger_boundaries(self):
        rows = list(progress_rows())
        self.assertEqual(len(rows), len({(r["school_id"], r["term"], r["scenario_id"]) for r in rows}))
        self.assertEqual(len(rows), len(load()["events"]))
        for r in rows:
            self.assertEqual((r["status"], r["evidence_type"]), ("reference_only", "real_partial"))
            for k in ("N", "K", "hard_violations", "pass_95", "affected", "recovered", "newly_unserved",
                      "runtime_s", "student_load_p95", "instructor_load_p95"):
                self.assertIsNone(r[k])
