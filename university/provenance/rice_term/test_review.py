"""Synthetic aggregate rows only. All tests run without network or third-party packages."""

from copy import deepcopy
import csv
from io import StringIO
from itertools import product
import unittest

from ..relocations.review import NONE
from . import analysis, independent, review, source


def row(section=1, *, count=3, cap=5, peers=(), shared=5, total=None):
    fields = [""]*len(source.HEADER)
    fields[0] = "Fall Semester 2026"
    fields[3:7] = ["TEST", "101", f"{section:03}", str(10000+section)]
    fields[7] = "Title with comma, ignored"
    fields[10] = "SHOULD-NEVER-SURVIVE"
    fields[11] = str(cap)
    if count is not None:
        fields[12:19] = [str(count), str(count), "0", "0", "0", "0", "0"]
    if total is None:
        total = 0 if count is None else count
    if peers:
        fields[19:22] = ["A1", str(shared), str(total)]
        fields[24] = ", ".join(f"TEST 101 {v:03}" for v in peers)
        fields[25] = ", ".join(str(10000+v) for v in peers)
    limit = shared if peers else cap
    fields[22:24] = [str(total), "N/A" if limit == "Perm" else str(limit-total)]
    return fields


def decode(*rows, header=source.HEADER):
    buf = StringIO()
    csv.writer(buf).writerows([header, *rows])
    return source.parse(buf.getvalue().encode("utf-8-sig"))


class RiceAudit(unittest.TestCase):
    def test_offline_snapshot(self):
        r = review.load()["results"]
        self.assertEqual((r["totals"]["rows"], r["totals"]["ug_up"]), (4922, 30033))
        self.assertEqual(r["capacity"]["repeated_total_sum"]-r["totals"]["reported"], 10493)
        self.assertEqual(r["capacity"]["numeric"]["combined_sum"], 11987)
        self.assertEqual(r["timed"]["ug_up"]+r["unmeasured"]["ug_up"], 30033)
        self.assertEqual([r["cases"][s]["difference"] for s in ("CMOR", "COMP", "ECON")], [2, 6, 7])
        self.assertEqual(set(r["timed"]["levels"]), {"UG", "UP", "VU"})

    def test_external_clock_construction(self):
        _, _, merged = analysis.schedule()
        v = {k: val[1] for k, val in merged.items() if val is not None}
        self.assertEqual(v, independent.clock_spans(independent.meetings()))
        self.assertEqual(sum(v.values()), 362510)

    def test_progress(self):
        item, = review.progress_rows()
        self.assertEqual(item["school_id"], "rice.edu")
        self.assertEqual((item["status"], item["evidence_type"]), ("reference_only", "real_partial"))
        self.assertTrue(all(item[key] is None for key in NONE))
        self.assertFalse(item["coverage"]["complete_original_requests"])

    def test_mutation(self):
        x = review.load()
        for path, value in [(("source", "sha256"), "0"*64), (("pass_95",), True),
                            (("results", "timed", "ug_up"), 1),
                            (("results", "capacity", "numeric", "combined_sum"), 12017)]:
            changed = deepcopy(x)
            target = changed
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value
            with self.assertRaises(ValueError):
                review.validate(changed)

    def test_missing_is_distinct_from_explicit_zero(self):
        d = decode(row(count=None), row(2, count=0), row(3, count=1, cap="Perm"))
        self.assertNotIn("SHOULD-NEVER-SURVIVE", repr(d))
        self.assertIsNone(d["10001"].reported)
        self.assertEqual(d["10002"].reported, 0)
        self.assertIsNone(d["10003"].local_max)
        self.assertIsNone(d["10003"].available)
        result = analysis.section_totals(d.values())
        self.assertEqual((result["numeric"], result["blank"]), (2, 1))

    def test_level_assignment(self):
        r = row(count=10)
        r[13:19] = ["3", "2", "1", "0", "4", "0"]
        d = decode(r)
        self.assertEqual(analysis.section_totals(d.values())["ug_up"], 5)
        self.assertEqual(analysis.minutes_by_level(d, {"10001": (200, 150)}),
                         {"UG": 450, "UP": 300, "VU": 600})

    def test_repeated_group_total_does_not_fill_missing_section(self):
        d = decode(row(peers=[2], count=4, total=4), row(2, peers=[1], count=None, total=4))
        a = analysis.capacity(d)
        self.assertEqual((a["repeated_total_sum"], a["once_per_code"]), (8, 4))
        self.assertEqual(a["blank_with_positive_group_total"], 1)

    def test_signed_overage(self):
        d = decode(row(peers=[2], total=6), row(2, peers=[1], total=6))
        a = analysis.capacity(d)
        self.assertEqual(a["negative_available_rows"], 2)
        self.assertEqual(a["negative_available_groups"], 1)
        self.assertEqual(a["negative_available_magnitude"], 1)
        self.assertEqual(a["local_over"], 0)

    def test_omitted_peer_is_quarantined(self):
        d = decode(row(peers=[2, 3], total=6), row(2, peers=[1, 3], total=6))
        a = analysis.capacity(d)
        self.assertEqual(a["incomplete"][0]["missing"], ["10003"])
        self.assertEqual((a["closed"], a["numeric"]["groups"]), (0, 0))

    def test_non_numeric_group_is_excluded_from_numeric_cap_math(self):
        d = decode(row(peers=[2], cap="Perm", total=6), row(2, peers=[1], total=6))
        a = analysis.capacity(d)
        self.assertEqual((a["closed"], a["closed_non_numeric"]), (1, 1))
        self.assertEqual(a["numeric"]["combined_sum"], 0)

    def test_joint_limit_by_small_integer_enumeration(self):
        for left, right, joint in product(range(4), range(4), range(7)):
            d = decode(row(count=0, cap=left, shared=joint, peers=[2]),
                       row(2, count=0, cap=right, shared=joint, peers=[1]))
            values = [a+b for a in range(left+1) for b in range(right+1) if a+b <= joint]
            actual = analysis.capacity(d)["numeric"]
            self.assertEqual(actual["combined_sum"], max(values))
            self.assertEqual(actual["excess_if_local_only"], left+right-max(values))
            self.assertEqual(actual["excess_if_shared_only"], joint-max(values))

    def test_reject_invalid_release(self):
        with self.assertRaises(ValueError):
            decode(row(), header=list(reversed(source.HEADER)))
        with self.assertRaises(ValueError):
            decode(row(), row())
        for column, replacement in ((0, "Fall Quadmester 2026"), (6, "20001"), (14, ""),
                                    (11, "N/A"), (15, "1"), (23, "11"), (25, "10005")):
            r = row()
            r[column] = replacement
            with self.assertRaises(ValueError):
                decode(r)

    def test_reject_inconsistent_groups(self):
        for r in (row(2, peers=[1], total=4), row(2, peers=[1, 3], total=6),
                  row(2, peers=[1], total=6, shared=7), row(2)):
            with self.assertRaises(ValueError):
                analysis.capacity(decode(row(peers=[2], total=6), r))
        with self.assertRaises(ValueError):
            analysis.capacity(decode(row(peers=[2], total=8), row(2, peers=[1], total=8)))

    def test_clock_ambiguity(self):
        self.assertIsNone(analysis.weekly_minutes([]))
        self.assertIsNone(analysis.weekly_minutes([("M", "08:00", "09:00"), ("T", None, None)]))
        self.assertEqual(analysis.weekly_minutes([("MW", "09:00", "10:00"),
                                                 ("M", "09:30", "10:30")]), (180, 150))
        with self.assertRaises(ValueError):
            analysis.weekly_minutes([("M", "13:30", "13:10")])
