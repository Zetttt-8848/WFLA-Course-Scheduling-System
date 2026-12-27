"""Frozen-data tests and small exact set-union checks. No network or personal records."""

from collections import defaultdict
from copy import deepcopy
from itertools import product
import unittest

from . import metrics as m
from .extract import TERMS, alternate, decode, extract
from .report import markdown


class ReportReconciliation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = m.load()
        cls.fall, cls.spring = cls.report["term_reviews"]

    def test_annual_and_term_controls(self):
        self.assertEqual(markdown(self.report), (m.HERE / "README.md").read_text("utf8"))
        fields = self.report["extraction"]
        self.assertEqual(sum(fields["physical_rows"].values()), 341)
        self.assertEqual(fields["appendix_numeric_fields"], 5 * (172 + 104))
        self.assertEqual(fields["appendix_offered_labels"] + fields["appendix_in_both_terms"], 172 + 104)
        self.assertEqual(fields["course_labels_across_all_tables"], 274)
        self.assertEqual(sum(fields["page_counts"].values()), 341)
        for r, expected in [(self.fall, (172, 24869, 24917, 2238, 13409, 20, 590)),
                            (self.spring, (104, 16081, 16087, 1903, 7109, 19, 802))]:
            a = r["appendix"]
            self.assertEqual(tuple(a[k] for k in ("course_terms", "enrolled", "limit", "waitlisted",
                                                   "rejected", "rows_zero_queue_with_rejections",
                                                   "rejected_on_zero_queue_rows")), expected)
            self.assertEqual(a["fits_fullness_with_queue"], a["course_terms"])
            self.assertEqual(r["appendix_fails_fullness_threshold"], 0)
            self.assertEqual(a["people_among_reported_rejections"], [1, a["rejected"]])

    def test_discrepancies_are_retained(self):
        self.assertEqual(self.fall["below_minimum"], [{"limit": 14, "page": 15, "row": 17}])
        self.assertEqual(self.spring["below_minimum"], [])
        self.assertEqual(self.fall["division"]["summary_rows"], 171)
        self.assertEqual(self.spring["division"]["summary_rows"], 104)
        for term in (self.fall, self.spring):
            missing = [v for v in term["division"]["counts"] if v["summary"] is None]
            self.assertEqual([v["unit"] for v in missing], ["FPF Social Sciences"])
            self.assertTrue(all(v["rows"] >= 3 for v in term["division"]["sums"]))
        limits = self.report["published_controls"]
        self.assertEqual([limits["summary_pages_2_and_5"][t] - limits["screen_page_10"][t]
                          for t in TERMS], [10, 15])

    def test_supplement_counts_are_never_added_twice(self):
        for r, repeats, extra, combined, rejection_sum in [
            (self.fall, 3, 30, 202, 15799), (self.spring, 5, 29, 133, 8806),
        ]:
            self.assertEqual(r["cross_table"]["stem"]["also_in_appendix"], repeats)
            for k in ("composition", "cultures", "language"):
                self.assertEqual(r["cross_table"][k]["rows"], r["cross_table"][k]["also_in_appendix"])
            self.assertEqual(combined, r["appendix"]["course_terms"] + extra)
            self.assertEqual(r["union_of_printed_tables"]["course_terms"], combined)
            self.assertEqual(r["union_of_printed_tables"]["rejected"], rejection_sum)
        self.assertEqual(self.spring["stem"]["fits_enrollment_alone"], 34)
        self.assertEqual(self.spring["stem"]["fits_fullness_with_queue"], 16)
        self.assertEqual(self.spring["cross_table"]["stem"]["different_displayed_pct"], 5)
        self.assertEqual(self.fall["stem"]["rejected_on_below_limit_zero_queue_rows"], 988)
        self.assertEqual(self.spring["stem"]["rejected_on_below_limit_zero_queue_rows"], 820)

    def test_reference_only_and_corruptions(self):
        rows = list(m.progress_rows())
        self.assertEqual([row["term"] for row in rows], list(TERMS))
        for row in rows:
            self.assertEqual(row["status"], "reference_only")
            self.assertTrue(all(row[k] is None for k in ("N", "K", "pass_95", "hard_violations")))
        for k, v in [("term", "2026-fall"), ("pass_95", False), ("class_overlap_table", {}),
                     ("distinct_undergraduate_requesters", 13409)]:
            case = deepcopy(self.report)
            case["term_reviews"][0][k] = v
            with self.subTest(key=k), self.assertRaises(ValueError):
                m.verify(case)
        case = deepcopy(self.report)
        case["term_reviews"][0]["division"]["sums"][0]["enrolled"] += 1
        with self.assertRaisesRegex(ValueError, "Unbalanced"):
            m.verify(case)


class SetAndParserChecks(unittest.TestCase):
    def test_count_bounds_cover_exact_memberships(self):
        # Three anonymous symbols, two courses and one or two sections per course.
        universe = [frozenset(i for i in range(3) if mask & (1 << i)) for mask in range(8)]
        for copies in (1, 2):
            reachable = defaultdict(set)
            for sets in product(universe, repeat=copies * 2):
                values = (sum(map(len, sets[:copies])), sum(map(len, sets[copies:])))
                reachable[values].add(len(frozenset().union(*sets)))
            for counts, sizes in reachable.items():
                lo, hi = m.union_bounds(counts, max_classes_per_course=copies)
                self.assertEqual(lo, min(sizes))
                self.assertEqual(min(3, hi), max(sizes))
                self.assertLessEqual(m.union_bounds(counts)[0], lo)
        self.assertIsNone(m.union_bounds([]))
        self.assertEqual(m.union_bounds([0, 0]), [0, 0])
        self.assertEqual(m.union_bounds([4, 3], max_classes_per_course=2), [2, 7])
        for n in (-1, False, 1.5, None):
            with self.assertRaises(ValueError):
                m.union_bounds([n])

    def test_term_blanks_and_conflicting_copies(self):
        row = ("stem", 6, 1, "Example", "", "", "", "", "", "3", "4", "75%", "1", "2")
        records = decode([row])
        self.assertEqual([r["term"] for r in records["stem"]], ["2025-spring"])
        self.assertTrue(m.matches(records["stem"][0], include_queue=False))
        self.assertFalse(m.matches(records["stem"][0]))
        with self.assertRaises(ValueError):
            decode([row, row])
        with self.assertRaises(ValueError):
            decode([(*row[:-1], "")])
        records["appendix"] = [dict(records["stem"][0], rejected=99)]
        with self.assertRaisesRegex(ValueError, "conflicting counts"):
            m._term(records, "2025-spring", "spring")

    def test_wrong_edition_rejected_before_pdf_library_import(self):
        for parser in (extract, alternate):
            with self.assertRaisesRegex(ValueError, "reviewed 22-page"):
                parser(b"%PDF-1.7\nDifferent edition")


if __name__ == "__main__":
    unittest.main()
