"""Cross-campus tests use released facts and small synthetic markup only."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

from . import course_records as courses, grids, records
from .subjects import expression, parse_subjects, REVIEW
from .tables import parse, quantity


class EvidenceTests(unittest.TestCase):
    def test_all_three_manifests(self):
        current = records.verify()
        self.assertEqual((current["observed_pages"], current["tables"]), (1714, 5845))
        self.assertEqual(grids.verify()["grids"], 119)
        checks = courses.verify()
        self.assertEqual(checks["condition_fields"],
                         checks["parsed_link_expressions"] + checks["explicit_none"] + checks["for_review"])

    def test_duplicate_program_links_preserved(self):
        rows = list(records.read_school("columbia.edu"))
        self.assertEqual(len(rows), 147)
        self.assertEqual(len({i for p in rows for i in p["program_ids"]}), 182)

    def test_missing_pages_are_not_empty_degree_programs(self):
        pages = list(records.read_school("uci.edu"))
        missing = [p for p in pages if p["status"] == "not_observed"]
        self.assertEqual(len(missing), 1)
        self.assertIsNone(missing[0]["sha256"])
        yale = list(records.read_school("yale.edu"))
        self.assertTrue(all(p["context"] and not p["tables"] for p in yale))

    def test_no_fixed_year_cap(self):
        plans = records.read_school("rice.edu", grids.RELEASE)
        periods = [b for p in plans for grid in p["plans"] for b in grid["periods"]]
        self.assertIn("Sixth Year", {b["year"] for b in periods})
        self.assertTrue(any(b["year"] is None and b["term"] == "1st Semester" for b in periods))

    def test_florida_copublication_and_component_types(self):
        rows = courses.query("ufl.edu", "ABE 4008")
        self.assertGreater(len({x["source"] for x in rows}), 1)
        self.assertEqual(rows[0]["metadata"]["conditions"], [
            {"kind": "prereq", "expr": ["all", "MAP 2302", "PHY 2048"]},
            {"kind": "coreq", "expr": "EGM 3400"},
        ])

    def test_uci_overlap_is_not_alias(self):
        row = courses.query("uci.edu", "ANTHRO 10B")[0]["metadata"]
        self.assertEqual(row["same"], ["SOCIOL 10B"])
        self.assertIn("SOC SCI 10B", row["overlap"])
        self.assertEqual(row["conditions"][1], {"kind": "restriction", "expr": REVIEW, "flags": ["major"]})

    def test_windows_hashes(self):
        with tempfile.TemporaryDirectory() as temporary:
            f = Path(temporary) / "sample"
            f.write_bytes(b"a\r\nb\r\n")
            self.assertEqual(records.normalized(f), b"a\nb\n")

    def test_expression_boundary(self):
        ids = ["AS.010.101", "X 2", "Y 3"]
        self.assertEqual(expression("$0 and ($1 or $2)", ids),
                         ["all", "AS.010.101", ["any", "X 2", "Y 3"]])
        self.assertEqual(expression("$0, $1, or $2.", ids), ["any", *ids])
        for unsupported in ["$0 and $1 or $2", "$0, $1", "$0 with departmental approval", "", "($0 or $1"]:
            self.assertEqual(expression(unsupported, ids), REVIEW)
        self.assertEqual(quantity("Choose three courses from the following:"),
                         ["courses", "3", "3", "number", False])


@unittest.skipUnless(importlib.util.find_spec("lxml"), "optional lxml required for HTML parsing")
class StructuralTests(unittest.TestCase):
    def test_nested_bundle_after_or(self):
        markup = b"""<div id="requirementstextcontainer">2026-27<table class="sc_courselist">
        <tr><td class="codecol"><a class="code">SUB 101</a></td><td>X</td><td class="hourscol">3</td></tr>
        <tr class="orclass"><td class="codecol">or <a class="code">SUB 102</a> &amp;
        <a class="code">SUB 103</a></td><td>Y</td></tr></table></div>"""
        result = parse(markup)["tables"][0]
        self.assertEqual(result["rows"][1][2:4], ["all", ["SUB 102", "SUB 103"]])
        self.assertEqual(result["groups"], [["or", 1, [1, 2], True]])

    def test_qualified_menu_is_not_unconditional(self):
        markup = b"""<div>2026-2027<table class="sc_courselist">
            <tr><td>Select two courses from the following with approval:</td></tr>
            <tr><td class="codecol"><div class="blockindent"><a class="code">TEST 1</a></div></td></tr>
            <tr><td class="codecol"><div class="blockindent"><a class="code">TEST 2</a></div></td></tr>
        </table></div>"""
        result = parse(markup)["tables"][0]
        self.assertEqual(result["groups"], [["menu", 1, [2, 3], False]])

    def test_undated_page_has_no_facts(self):
        self.assertTrue(parse(b"<html>2025-2026</html>")["issues"]["edition_unverified"])

    def test_qualified_eligibility_never_becomes_simple_requirement(self):
        markup = b"""<html>2026-27<div class="courseblock">
            <span class="detail-code">TEST 3.</span><span class="detail-hours_html">1-4 Units.</span>
            <span class="detail-prereqs">Prerequisite: <a class="code">TEST 2</a> and junior standing.</span>
        </div></html>"""
        rows, issues, count = parse_subjects(markup, "uci.edu")
        self.assertEqual((count, issues), (1, {}))
        self.assertEqual(rows[0]["credits"], "1-4")
        self.assertEqual(rows[0]["conditions"][0]["expr"], REVIEW)
