"""Small independent enumerations and publication boundaries for the transaction audit."""

from decimal import Decimal, ROUND_HALF_UP
from itertools import product
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from .review import (HERE, NONE, audit, build, conditional_differences, course_intervals,
                     load, marginal_table, progress_rows, scaled_half_up, total_interval)
from .replay import replay
from .report import markdown


class TransactionTests(TestCase):
    def test_recover_all_small_tables(self):
        for a, b, c, d in product(range(4), repeat=4):
            if not (a + b + c + d):
                continue
            inp = dict(total=a+b+c+d, flag=a+c, student=a+b, both=a)
            self.assertEqual(marginal_table(inp), [[a, b], [c, d]])
        for n in (0, 5, 1.5, True):
            with self.assertRaises(ValueError):
                marginal_table(dict(total=5, flag=4, student=4, both=n))

    def test_outcome_differences_and_unions(self):
        a = load()["edm23"]["rows_and_distinct_courses"]
        self.assertEqual(conditional_differences(a), dict(E=2807265, D=1528199, W=938443,
                         residual=3867184, removed=1995628, courses_outside_EDW=218))
        self.assertEqual(course_intervals(a), {"D": [208, 9025], "W": [8, 9033]})
        with self.assertRaises(ValueError):
            conditional_differences({**a, "ED": [2700000, 9025]})
        with self.assertRaises(ValueError):
            conditional_differences({**a, "EDW": [4335465, 9033]})

    def test_support_bounds_attainable(self):
        for before in range(4):
            for count in range(4):
                support = {}
                for new in product(range(6), repeat=count):
                    union = len(set(new) | set(range(before)))
                    support.setdefault(union, set()).add(len(set(new)))
                for union, values in support.items():
                    new_size = [before + count, union]
                    a = dict(all=new_size, student_and_flag=new_size, E=[before, before],
                             ED=new_size, EDW=new_size)
                    self.assertEqual(course_intervals(a)["D"], [min(values), max(values)])
                    self.assertEqual(course_intervals(a)["W"], [0, 0])

    def test_integer_intervals(self):
        for n in (1, 4, 8, 70, 100, 201, 410):
            counts = {}
            for k in range(n * 2):
                r = (Decimal(k) * 100 / n).quantize(Decimal(1), rounding=ROUND_HALF_UP)
                self.assertEqual(scaled_half_up(k, n, 100), r)
                if r < 196:
                    counts.setdefault(int(r), []).append(k)
            for value, ks in counts.items():
                self.assertEqual(total_interval(value, n), [min(ks), max(ks)])
        with self.assertRaises(ValueError):
            total_interval(1, 2)

    def test_uncertain_semantics(self):
        d = audit(load())
        self.assertEqual(d["edm24_student_by_status_flag"], [[9141091, 316644], [1354828, 324156]])
        self.assertEqual(d["edm24_conditional_totals"], dict(add=[2903758, 2910049],
                         drop=[2249390, 2255681], unique=[2161302, 2167593]))
        self.assertEqual(d["edm24_minimum_difference_if_exhaustive"], 3975361)
        self.assertEqual(d["edm24_percentage_disagreement"], ["student"])
        self.assertEqual(d["edm23_stem_sum_percent"]["E"], 110)
        self.assertTrue(d["different_last_term"] and d["matching_margins"] and d["requires_clarification"])
        self.assertFalse(d["pooled"])
        for k in ("residual_reason", "distinct_applicants", "distinct_rejected",
                  "waitlist_conversions", "university_wide_rate"):
            self.assertIsNone(d[k])

    def test_source_drift(self):
        d = load()
        d["jedm25"]["student"] -= 1
        with self.assertRaises(ValueError):
            audit(d)
        with patch.object(Path, "read_bytes", return_value=b"changed"):
            with self.assertRaisesRegex(ValueError, "Paper changed"):
                replay(HERE)

    def test_release(self):
        d = build()
        text = markdown(d)
        self.assertEqual(text, (HERE / "README.md").read_text("utf8"))
        for x in d["sources"].values():
            self.assertIn(x["url"], text)
        rows = list(progress_rows())
        self.assertEqual(len({x["term"] for x in rows}), 2)
        for row in [d, *rows]:
            self.assertEqual(row["status"], "reference_only")
            self.assertEqual(row["evidence_type"], "real_partial")
            for k in NONE:
                self.assertIsNone(row[k])
        self.assertFalse(d["holdout_eligible"])
