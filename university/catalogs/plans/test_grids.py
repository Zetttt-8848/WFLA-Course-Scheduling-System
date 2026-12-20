"""Offline checks against the distributed rows plus optional synthetic HTML fixtures."""
import importlib.util
import unittest

from .lookup import occurrences
from .parse import parse, reconcile
from .records import read_school, verify


class ReleaseTests(unittest.TestCase):
    def test_release(self):
        counts = verify()
        self.assertEqual(counts["directory_entries"], 1146)
        self.assertEqual(counts["inspected"] + counts["not_observed"], counts["directory_entries"])
        self.assertEqual(counts["with_plan"] + counts["no_matching_table"], counts["inspected"])

    def test_year_is_not_derived_from_semester(self):
        occurrence = next(r for r in occurrences("nyu.edu", code="CSCI-UA 2")
                          if r["program"] == "Computer Science (BA)")
        self.assertIsNone(occurrence["year"])
        self.assertEqual(occurrence["term"], "1st Semester/Term")
        occurrence = next(r for r in occurrences("unc.edu", code="COMP 211")
                          if r["program"] == "Computer Science Major, B.A.")
        self.assertIsNone(occurrence["term"])
        self.assertEqual(occurrence["year"], "Sophomore Year")

    def test_conditions_and_variants_stay_together(self):
        found = next(occurrences("illinois.edu", code="math 221"))
        self.assertEqual(found["year"], "First Year")
        self.assertEqual(found["term"], "First Semester")
        self.assertEqual(found["codes"], ["MATH 221", "MATH 220"])
        self.assertEqual(found["relation"], "or_marker")
        self.assertEqual(found["credit"], "4")
        self.assertEqual(found["unit"], "Hours")

    def test_native_credits_and_missing_credits(self):
        cs = next(occurrences("upenn.edu", code="CIS 1100"))
        self.assertEqual((cs["credit"], cs["unit"]), ("1", "Course Units"))
        cs = next(occurrences("uci.edu", code="I&C SCI 31"))
        self.assertEqual((cs["credit"], cs["unit"]), (None, None))

    def test_missing_and_blank_are_different(self):
        rows = list(read_school("illinois.edu"))
        self.assertTrue(any(t["status"] == "not_observed" for t in rows))
        self.assertFalse(any(t["status"] == "no_matching_table" for t in rows))
        self.assertTrue(any(t["status"] == "no_matching_table" for t in read_school("unc.edu")))

    def test_arithmetic_preserves_unknown(self):
        self.assertEqual(reconcile("12", ["4", "8.0"]), "equal")
        self.assertEqual(reconcile("12", ["4", "1", "8"], [1]), "equal_without_optional")
        self.assertEqual(reconcile("12", ["4", "9"]), "difference")
        self.assertEqual(reconcile("12", ["4", "7-8"]), "unavailable")
        self.assertEqual(reconcile(None, ["4", "8"]), "unavailable")
        self.assertEqual(reconcile("12", ["4", None]), "unavailable")

    def test_recommendation_is_not_inferred_authorization(self):
        matches = [x for x in occurrences("nyu.edu", code="BIOL-UA 223")
                   if x["source"].endswith("/global-public-health-science-bs/") and x["table"] == 1]
        self.assertTrue(any(x["subtotal_check"] == "difference" and
                            "recommended" in x["flags"] and "optional" not in x["flags"] for x in matches))

    def test_unresolved_subtotal_is_not_silently_repaired(self):
        mismatches = []
        for row in read_school("wisc.edu"):
            for grid in row["plans"]:
                for term in grid["periods"]:
                    if term["check"] == "difference":
                        mismatches.append((term["subtotal"], [cell[2] for cell in term["cells"]]))
        self.assertEqual(mismatches, [("14", ["3", "3", "7"])] * 2)


@unittest.skipUnless(importlib.util.find_spec("lxml"), "optional parser dependency unavailable")
class ParserTests(unittest.TestCase):
    def test_blank_term_does_not_shift_next_column(self):
        data = b"""<table class="sc_plangrid">
        <tr class="plangridyear"><th colspan="4">First Year</th></tr>
        <tr class="plangridterm"><th>Fall</th><th class="hourscol">Credits</th>
        <th>Spring</th><th class="hourscol">Credits</th></tr>
        <tr><td class="codecol">Free elective</td><td class="hourscol">3</td>
        <td class="codecol"><a class="code">A 1</a></td><td class="hourscol">3</td></tr>
        <tr><td colspan="2"></td><td class="codecol"><a class="code">A 3</a> or
        <a class="code">A 4</a></td><td class="hourscol">4</td></tr></table>"""
        table, = parse(data, "wisc.edu")
        fall, spring = table["periods"]
        self.assertEqual(fall["cells"], [[3, 1, "3", "uncoded", [], ["elective"]]])
        self.assertEqual(spring["cells"][1], [4, 3, "4", "or_marker", ["A 3", "A 4"], ["choice"]])

    def test_row_credit_is_not_duplicated(self):
        data = b"""<table class="sc_plangrid">
        <tr class="plangridterm"><th>Semester Two</th><th class="hourscol">Hours</th></tr>
        <tr><td class="codecol"><a class="code">BIO 1</a> &amp; <a class="code">BIO 1L</a></td>
        <td class="titlecol">linked pair</td><td class="hourscol">4</td></tr>
        <tr class="plangridsum"><td></td><td class="hourscol">4</td></tr></table>"""
        block = parse(data, "ufl.edu")[0]["periods"][0]
        self.assertEqual(block["cells"], [[2, 1, "4", "and_marker", ["BIO 1", "BIO 1L"], []]])
        self.assertEqual(block["check"], "equal")

    def test_placeholder_is_not_a_course(self):
        data = b"""<table class="sc_plangrid">
        <tr class="plangridyear"><th>Senior Year</th></tr>
        <tr><td class="codecol"><a class="code">XYZ ----</a></td></tr></table>"""
        block = parse(data, "unc.edu")[0]["periods"][0]
        self.assertEqual(block["cells"], [[2, 1, None, "review", [], []]])


if __name__ == "__main__":
    unittest.main()
