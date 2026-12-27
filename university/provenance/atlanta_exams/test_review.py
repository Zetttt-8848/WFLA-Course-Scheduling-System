"""Calendar version, workload and conditional plan checks."""

from collections import Counter
from dataclasses import replace
from itertools import combinations, product
from unittest import TestCase

from ..relocations.review import NONE
from .matrix import HERE, compare, grouped, load, reconstruct
from .policy import Exam, alternative_plan, audit, interval
from .report import markdown
from .review import build, progress_rows, validate

DAY = "2026-12-11 "
AM = DAY + "08:00-10:50"
MID = DAY + "11:20-14:10"
PM = DAY + "14:40-17:30"
LATE = DAY + "18:00-20:50"
ALT = "2026-12-18 08:00-10:50"
ALT2 = "2026-12-18 11:20-14:10"


def course(key, n, t, kind="regular"):
    return Exam(key, "MATH " + str(n), kind, t)


class ExamTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = build()
        cls.evidence = cls.report["evidence"]

    def test_version_ambiguity(self):
        d = load()
        a, b = reconstruct(d, "april"), reconstruct(d, "september")
        diff = compare(a, b)
        self.assertEqual((diff["earlier_rows"], diff["current_rows"]), (130, 129))
        self.assertEqual((diff["current_keys"], diff["current_slots"]), (129, 21))
        self.assertEqual(list(diff["changed"]), ["TR 11:00-12:15"])
        self.assertEqual(grouped(b)["TR 11:00-12:15"], ["2026-12-15 11:20-14:10"])
        self.assertEqual(self.evidence["updated_candidates"], ["80363", "86571"])
        d["april_additional"].clear()
        with self.assertRaises(ValueError):
            validate(d)

    def test_source_partitions(self):
        e = self.evidence
        self.assertEqual((len(e["items"]), e["coverage"]["candidate_crns"]), (405, 151))
        self.assertEqual(e["earlier"]["candidate_crns"], 149)
        self.assertEqual(e["coverage"]["candidate_grad_phrases"], 16)
        self.assertEqual(len({r["ref"] for r in e["items"]}), len(e["items"]))
        self.assertTrue(all(r["final_slot"] is None for r in e["items"] if r["campus"] != "atlanta"))
        self.assertEqual(sum(e["coverage"]["statuses"].values()), 405)
        self.assertEqual(next(r for r in e["items"] if r["ref"] == "92347")["final_slot"], AM)

    def test_independent_pair_totals(self):
        slots = [r for r in self.evidence["items"] if r["final_slot"]]
        all_pairs = list(combinations(slots, 2))
        distinct = [(a, b) for a, b in all_pairs if a["course"] != b["course"]]
        simultaneous = [(a, b) for a, b in distinct if a["final_slot"] == b["final_slot"]]
        def minutes(pattern):
            days, clocks = pattern.split()
            _, start, end = interval(DAY + clocks)
            return {(d, i) for d in days for i in range(start, end)}
        masks = {r["pattern"]: minutes(r["pattern"]) for r in slots}
        disjoint = sum(masks[a["pattern"]].isdisjoint(masks[b["pattern"]]) for a, b in simultaneous)
        obtained = self.report["pair_counts"]
        self.assertEqual((len(all_pairs), len(distinct), len(simultaneous), disjoint), (11325, 10957, 589, 120))
        self.assertEqual(disjoint, obtained["same_slot_first_meetings_disjoint"])
        self.assertEqual(obtained["mixed_common_regular"], 16)

    def test_assessment_durations(self):
        observed = self.evidence["dates"]
        self.assertEqual(observed["same_published_dates"], ["2026-09-23", "2026-10-21", "2026-11-18"])
        a = observed["courses"]
        self.assertEqual((a["1552"]["total_assessment_minutes"], a["1552"]["total_window_minutes"]),
                         (240, 300))
        self.assertIsNone(a["1553"]["assessment_minutes"])
        self.assertIsNone(a["1554"]["dates"])
        self.assertEqual(a["2550"]["window"], "W 08:25-09:15")
        self.assertEqual(a["1551"]["crns"], ["86521"])

    def test_contradictory_or_ambiguous_priority(self):
        a, b = course("a", 3012, AM), course("b", 1551, AM, "common")
        self.assertEqual(audit([b, a])["routed"], ["b"])
        self.assertEqual(audit([replace(a, kind="nonstandard"), replace(b, kind="regular")])["routed"], ["a"])
        for kind in ("regular", "nonstandard"):
            events = [replace(a, kind=kind), replace(b, kind=kind)]
            self.assertEqual(audit(events)["routed"], ["b"])
        for kind in ("nonstandard", "common"):
            cases = [replace(a, kind=kind), b]
            outcome = alternative_plan(cases, {"a": [ALT], "b": [ALT]})
            self.assertEqual(outcome["state"], "review_priority")
            self.assertFalse(outcome["moves"])

    def test_keep_duration_and_no_invented_resources(self):
        events = [course("a", 3406, AM), course("b", 4317, MID), course("c", 4305, PM)]
        self.assertEqual(audit(events)["routed"], ["b"])
        self.assertEqual(alternative_plan(events, {})["state"], "no_resolution_in_supplied_alternatives")
        self.assertFalse(alternative_plan(events, {"a": [ALT]})["moves"])
        self.assertEqual(alternative_plan(events, {"b": [ALT]}, search_limit=1)["state"], "search_limit")
        with self.assertRaises(ValueError):
            alternative_plan(events, {"b": [ALT]}, blackout=[ALT])
        with self.assertRaises(ValueError):
            alternative_plan(events, {"b": [DAY + "15:00-15:45"]})
        with self.assertRaises(ValueError):
            audit(events + [events[1]])
        self.assertEqual(alternative_plan(events + [course("d", 1234, LATE)],
                                          {"b": [ALT]})["state"], "review_priority")

    def test_new_conflicts_are_rechecked(self):
        # A fourth final occupies the earlier conflict slot.
        exams = [course("a", 2111, AM), course("b", 2112, MID), course("c", 2113, PM),
                 course("d", 2213, ALT)]
        plan = alternative_plan(exams, {"b": [ALT, ALT2]})
        self.assertEqual(plan["moves"], [dict(key="b", prior=MID, candidate=ALT2)])
        self.assertEqual(plan["before"]["scheduled_minutes"], plan["after"]["scheduled_minutes"])
        self.assertTrue(plan["after"]["satisfies_time_rules"])
        self.assertIsNone(plan["staff_available"])
        self.assertIsNone(plan["room_available"])

    def test_complete_small_case_sweep(self):
        portfolio = self.report["examples"]
        triples = portfolio["triples"]
        self.assertEqual(len(triples), 10)
        self.assertEqual(portfolio["summary"]["flagged_examples"], 3)
        for trial in triples:
            raw = trial["trials"]["inputs"]
            for plan in trial["trials"]["outcomes"]:
                supplied = plan["hypothetically_approved"]
                if not supplied:
                    self.assertEqual(plan["state"], "no_resolution_in_supplied_alternatives")
                    self.assertIsNone(plan["after"])
                    continue
                # Independent enumeration by date counts and unique periods.
                valid = []
                for choices in product(*([[e["slot"]] + supplied if i == 1 else [e["slot"]]
                                          for i, e in enumerate(raw)])):
                    totals = Counter(s[:10] for s in choices)
                    if max(totals.values()) <= 2 and len(set(choices)) == 3:
                        valid.append(choices)
                self.assertEqual(len(valid), len(supplied))
                self.assertEqual(len(plan["moves"]), 1)
                self.assertEqual(plan["moves"][0]["key"], raw[1]["key"])
                self.assertEqual(plan["moves"][0]["candidate"], min(supplied))
                self.assertEqual(plan["before"]["max_minutes_one_day"], 510)
                self.assertEqual(plan["after"]["max_minutes_one_day"], 340)
                self.assertEqual(plan["after"]["scheduled_minutes"], 510)
                self.assertIsNone(plan["official_approval"])

    def test_public_boundary(self):
        (row,) = progress_rows()
        self.assertEqual(row["status"], "reference_only")
        for field in NONE:
            for item in (self.report, self.evidence, row):
                self.assertIsNone(item[field])
        self.assertFalse(self.report["holdout_eligible"])
        self.assertIsNone(self.report["examples"]["pass_95"])
        self.assertEqual(markdown(self.report), (HERE / "README.md").read_text("utf8"))
        for path in HERE.glob("*.json"):
            self.assertNotIn("@", path.read_text("utf8"))
