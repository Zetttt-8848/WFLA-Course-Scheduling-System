"""Offline audit including an independent minute-set check of the DMP profile comparisons."""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from shutil import copytree
import tempfile
import unittest

from ...model import read_json
from . import curriculum, records as r, scenario, schedule


def _minute(value):
    h, m = value.split(":")
    return int(h)*60+int(m)


def _oracle(variant, lookup):
    loads = []
    idle = late = 0
    max_day = 0
    min_gap = 1440
    for term in variant["terms"]:
        used = defaultdict(set)
        for class_id in term["class_ids"]:
            item = lookup[term["term"], class_id]
            for block in item["meetings"]:
                occupied = set(range(_minute(block["start"]), _minute(block["end"])))
                for day in block["days"]:
                    if used[day]:
                        gap = min(abs(t-s)-1 for t in occupied for s in used[day])
                        min_gap = min(min_gap, gap)
                    used[day].update(occupied)
        loads.append(sum(len(s) for s in used.values()))
        for occupied in used.values():
            max_day = max(max_day, len(occupied))
            idle += max(occupied)-min(occupied)+1-len(occupied)
            late += sum(t >= 17*60 for t in occupied)
    return min_gap, (max(loads), max_day, idle, late)


class Mathematics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.guide = r.guide()
        cls.rows = list(r.sections())
        cls.lookup = {(x["term"], x["class_id"]): x for x in cls.rows}
        cls.result = read_json(r.RELEASE / "dmp.json")

    def test_release(self):
        stats = r.verify()
        self.assertEqual(len(self.lookup), 244)
        self.assertEqual(len({k[1] for k in self.lookup}), 242)
        self.assertEqual([x["within_subject_section_denominator"] for x in stats["terms"]], [161, 126])
        self.assertEqual([x["single_date_rows"] for x in stats["terms"]], [103, 67])
        self.assertEqual(sum(1 for _ in r.meetings()), 364)
        self.assertFalse(any("sample" in name for name, _, _ in r.support()))
        self.assertTrue(all(1000 <= int(x["course"][-4:]) < 5000 for x in self.rows))
        self.assertTrue(all(not ({"instructor", "enrolled", "student", "room"} & x.keys()) for x in self.rows))

    def test_guide_and_topics(self):
        c = self.guide["courses"]
        self.assertEqual(len(c), 32)
        self.assertEqual(len({s["course"] for s in c}), 31)
        self.assertEqual(sum(s["proof_background"] is True for s in c), 4)
        self.assertEqual(curriculum.prior_courses(c, "MATH 4330")["prior"],
                         ["MATH 1310", "MATH 1320", "MATH 2310", "MATH 3310", "MATH 3351"])
        self.assertNotIn("MATH 4310", curriculum.prior_courses(c, "MATH 4330")["prior"])
        with self.assertRaises(ValueError):
            curriculum.prior_courses(c, "MATH 4559")
        self.assertEqual(curriculum.prior_courses(c, "MATH 4559", topic="topological_data_analysis")["unlisted_rows"],
                         ["MATH 4559"])
        self.assertIn("MATH 3351", curriculum.prior_courses(c, "MATH 4559", topic="sequence_analysis")["prior"])

    def test_snapshots(self):
        checks = read_json(r.RELEASE / "checks.json")
        brief = checks["department_reconciliation"]
        self.assertEqual(brief["regular_and_night_counts"], {"same_identity_and_12h_clock": 78,
                         "lecture_equal_capacity": 58, "special_sessions_same_course_and_clock": 25})
        self.assertEqual(brief["special_sessions"]["MATH 2310"]["lecture_sections"], ["300", "400"])
        self.assertEqual([x["course"] for x in checks["concordance"] if
                          x["2026_fall"]["status"] == "not_in_snapshot"], ["MATH 4300"])
        other = self.lookup["2026_fall", "20161"]
        self.assertEqual((other["capacity"], other["combined_capacity"]), (14, 18))
        self.assertEqual({m["days"] for m in other["meetings"]}, {"M", "W"})
        self.assertEqual(other["units"], 3)
        self.assertEqual(self.lookup["2026_fall", "20160"]["units"], 4)

    def test_clock_and_dates(self):
        self.assertEqual(schedule.minute("12:15 PM"), 735)
        self.assertEqual(schedule.minute("12:15 AM"), 15)
        self.assertEqual(self.lookup["2027_spring", "10985"]["meetings"][0]["end"], "12:15")
        self.assertEqual([m["first"] for m in self.lookup["2027_spring", "21556"]["meetings"]],
                         ["2027-03-23", "2027-04-13"])
        with self.assertRaises(ValueError):
            schedule.meeting(2027, "Mar 23 · Th · 7:00 PM - 8:30 PM", 1, None)
        with self.assertRaises(ValueError):
            schedule.meeting(2027, "Tu · 7:00 PM - 8:30 PM", 1, None)
        with self.assertRaises(ValueError):
            next(r.sections("2027_fall"))

    def test_milestones_and_variants(self):
        self.assertEqual(self.guide["policy"]["dmp"]["thesis"]["year"], 4)
        self.assertFalse(self.guide["policy"]["policy"]["apma_counts_toward_prefix"])
        choices = self.result["variants"]
        self.assertEqual(len(choices), 8)
        for c in choices:
            labels = [v for t in c["terms"] for v in t["courses"]]
            self.assertEqual(len(set(labels)), 7)
            self.assertEqual(len({"MATH 4330", "MATH 4720"}.intersection(labels)), 1)
            self.assertEqual(c["no_matrix_row"], ["MATH 4840"])
            gap, values = _oracle(c, self.lookup)
            self.assertEqual(gap, 15)
            self.assertEqual(gap, c["min_gap"])
            self.assertEqual(values, tuple(c["objectives"][k] for k in ("peak_week_minutes", "peak_day_minutes",
                                        "sum_profile_idle", "sum_profile_after_1700")))

    def test_threshold(self):
        choices = self.result["variants"]
        self.assertEqual(scenario.frontier(choices, break_minutes=15)["pareto"], ["v3"])
        self.assertEqual(scenario.frontier(choices, break_minutes=16)["feasible"], [])
        with self.assertRaises(ValueError):
            scenario.frontier(choices, break_minutes=-1)
        v3 = next(v for v in choices if v["id"] == "v3")
        self.assertTrue(all(all(v3["objectives"][k] <= v["objectives"][k] for k in v["objectives"])
                            for v in choices))

    def test_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = copytree(r.RELEASE, Path(tmp) / "data")
            p = path / "guide.json"
            p.write_bytes(p.read_bytes().replace(b"MATH 3354", b"MATH 3359"))
            with self.assertRaises(ValueError):
                r.verify(path)
