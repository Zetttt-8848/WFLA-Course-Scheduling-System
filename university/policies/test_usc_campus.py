import json
import unittest
from collections import Counter

from . import evidence_union, usc, usc_campus as campus


EXPECTED_OUTCOMES = {"observed": 219, "no_courses": 25}
EXPECTED_MIX = {"graduate_band_only": 75, "includes_undergraduate_band": 106, "undergraduate_band_only": 32, "other_or_unclassified": 6}
EXPECTED_IDS = 9630
EXPECTED_LISTINGS = 9990
EXPECTED_CLOCKS = {"tba": 2237, "blank": 53, "fixed": 7220, "day_tba": 57, "partial_tba": 63}
EXPECTED_UG = 4578
EXPECTED_INTERVALS = 4639
EXPECTED_ALIASES = {"same_ids": 188, "target_not_listed": 2}


class USCAllPrograms(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = list(campus.programs())
        cls.ids = {r["section"]: r for r in campus.identities()}
        cls.rows = list(usc.sections("campus"))

    def test_append_only_directory(self):
        initial_index, pilot = usc._index("engineering")
        idx, shards = usc._index("campus")
        self.assertEqual(initial_index, idx)
        self.assertEqual({k: shards[k] for k in pilot}, pilot)
        self.assertEqual(len(idx["programs"]), 244)
        self.assertEqual(len(set((r["school"], r["program"]) for r in self.directory)), 244)
        self.assertEqual(len(set(r["program"] for r in self.directory)), 243)
        self.assertEqual(len(set(r["school"] for r in self.directory)), 26)
        self.assertEqual(Counter(r["outcome"] for r in self.directory), EXPECTED_OUTCOMES)
        self.assertEqual(len(shards), sum(r["outcome"] == "observed" for r in self.directory))
        anatomy = [r for r in self.directory if r["program"] == "ANAT"]
        self.assertEqual({r["school"] for r in anatomy}, {"MEDK", "DNTR"})
        self.assertTrue(all(p["notice"] == "No Courses" and p["course_mix"] is None and p["listings"] == 0
                            for p in anatomy))
        observed = [r for r in self.directory if r["outcome"] == "observed"]
        self.assertEqual(Counter(r["course_mix"] for r in observed), EXPECTED_MIX)
        for p in observed:
            self.assertGreater(p["ids"], 0)
            self.assertEqual(sum(p["course_levels"].values()), p["panels"])
            self.assertIsNone(p["undergraduate_access_verified"])

    def test_missing_is_not_empty(self):
        self.assertEqual(campus._status(None, None, []), "not_reviewed")
        self.assertEqual(campus._status(None, None, [{"outcome": "timeout"}]), "attempt_failed")
        self.assertEqual(campus._status(None, {"notice": "No Courses"}, []), "no_courses")
        with self.assertRaises(ValueError):
            campus._status({"records": []}, None, [])
        idx, _ = usc._index("campus")
        facts = json.loads(campus.REVIEW.read_text("utf8"))
        event = facts["empty"][0]
        with self.assertRaises(ValueError):
            campus.check_review(facts, idx, {event["source"]})
        with self.assertRaises(ValueError):
            campus.check_review(dict(facts, empty=[dict(event, notice="")]), idx, set())
        with self.assertRaises(ValueError):
            campus.check_review(dict(facts, empty=[dict(event, personal_identifier="x")]), idx, set())

    def test_aliases_do_not_add_seats(self):
        self.assertEqual(len(self.rows), EXPECTED_LISTINGS)
        self.assertEqual(len(self.ids), EXPECTED_IDS)
        self.assertEqual(sum(r["listings"] for r in self.ids.values()), len(self.rows))
        self.assertEqual(Counter(r["clock_status"] for r in self.ids.values()), EXPECTED_CLOCKS)
        self.assertEqual(sum(r["fixed"] and r["ug_band"] for r in self.ids.values()), EXPECTED_UG)
        self.assertEqual(self.ids["30406"]["courses"], ["BME 608", "EE 608"])
        self.assertEqual(self.ids["30401"]["courses"], ["CSCI 611", "EE 546", "ISE 546"])
        self.assertTrue(all(r["room"] is r["resource_verified"] is r["seat_available"] is
                            r["common_seat_pool"] is r["eligibility_verified"] is None for r in self.ids.values()))
        aliases = list(campus.alias_checks())
        self.assertEqual(Counter(r["status"] for r in aliases), EXPECTED_ALIASES)
        for row in aliases:
            self.assertIsNone(row["separate_capacity_verified"])
            if row["status"] == "same_ids":
                self.assertEqual(sorted(row["sections"]), row["shared_sections"])
        for group in usc.program_totals("campus"):
            self.assertTrue(min(group["observations"], group["numerator"], group["denominator"]) >= 10)
            self.assertFalse(group["cross_program_sum_allowed"])
        self.assertTrue(all(not {"registered", "numerator", "instructor", "email", "name"}.intersection(r)
                            for r in self.rows))

    def test_incomplete_and_conflicting(self):
        sample = self.ids["45150"]
        self.assertEqual(self.ids["51071"]["intervals"], [dict(days=None, start=None, end=None),
                                                          dict(days="R", start="18:00", end="19:30")])
        self.assertEqual(sample["clock_status"], "partial_tba")
        self.assertFalse(sample["fixed"])
        self.assertEqual(sample["intervals"], [dict(days="T", start="12:00", end="13:50"),
                                               dict(days=None, start=None, end=None)])
        merged = campus._merge(self.rows[0]["section"], [dict(self.rows[0], identity_conflict=True)])
        self.assertIsNone(merged["section_max"])
        self.assertIsNone(merged["intervals"])
        self.assertFalse(merged["fixed"])
        rows = list(campus.meetings(ug_band=True))
        self.assertTrue(all(r["fixed"] and r["ug_band"] and r["start"] and r["end"] for r in rows))
        self.assertEqual(len({r["section"] for r in rows}), EXPECTED_UG)
        self.assertEqual(len(rows), EXPECTED_INTERVALS)
        self.assertNotIn("45150", {r["section"] for r in rows})

    def test_replay_and_baselines(self):
        data = evidence_union.load("campus")
        self.assertEqual(data, evidence_union.build("campus"))
        facts = next(row for row in data["schools"] if row["school_id"] == "usc.edu")
        self.assertEqual(facts["anchor_ids"], len(self.ids))
        self.assertEqual(facts["historical_ids"], len(self.ids))
        initial, = evidence_union.select(data, dataset="usc-engineering")
        self.assertEqual((initial["outside_anchor"], initial["common_with_anchor"]), (0, 1436))
        self.assertEqual(evidence_union.load()["edition"], "engineering")
        summary = evidence_union.summary(data)
        self.assertEqual(summary["anchors_with_time"], 41)
        self.assertEqual(summary["source_groups"], 94)
        sd, = evidence_union.select(data, school="ucsd.edu", role="anchor")
        self.assertEqual(sd["joint_clock_room_limit"], 2)
        cse, = evidence_union.select(data, dataset="dept-cse")
        self.assertEqual((cse["id_count"], cse["common_with_anchor"]), (45, 3))
        self.assertEqual(initial["coverage_role"], "earlier")
        self.assertEqual(next(usc.progress_rows())["coverage"]["sampled_programs"], 19)


if __name__ == "__main__":
    unittest.main()
