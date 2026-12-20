"""Offline checks for joins, explicit periods and conservative credit handling."""
from importlib.util import find_spec
from unittest import TestCase, skipUnless

from .directory import CMU, GA, UT
from .parse import parse
from .records import RELEASE, read_pages, validate, verify


class BranchRelease(TestCase):
    def test_census(self):
        results = {k: verify(k, RELEASE / k) for k in (GA, CMU, UT)}
        self.assertEqual(sum(x["unique_pages"] for x in results.values()), 606)
        self.assertEqual(sum(x["grids"] for x in results.values()), 331)
        self.assertEqual(sum(x["entries_linked"] for x in results.values()), 241)
        self.assertEqual(results[GA]["listing_links"] - results[GA]["unique_pages"], 38)
        self.assertEqual(results[CMU]["periods"], 239)
        self.assertEqual(results[UT]["total_checks"], {"equal": 263})

    def test_duplicated_thread_pairs_link_once(self):
        rows = read_pages(RELEASE / GA)
        parents = {r["url"]: r["program_ids"] for r in rows if r["source"]["kind"] == "bachelor"}
        options = [r for r in rows if r["source"]["kind"] == "option_link"]
        self.assertEqual((len(parents), len(options)), (42, 191))
        for r in options:
            self.assertEqual(r["program_ids"], parents[r["source"]["parent"]])
        self.assertTrue(any(len(r["source"]["via"]) > 1 for r in options))

    def test_integrated_credit_disagreement_remains_visible(self):
        rows = read_pages(RELEASE / UT)
        disagreements = [r for r in rows if "difference" in r["hours_checks"]]
        self.assertEqual(len(disagreements), 1)
        row = disagreements[0]
        self.assertEqual(row["required_hours"][0][1], "150")
        self.assertEqual(row["plans"][0]["total"], "152")
        self.assertEqual(row["plans"][0]["check"], "equal")
        row["required_hours"][0][1] = "152"
        with self.assertRaisesRegex(ValueError, "header hours"):
            validate(UT, row)

    def test_ambiguous_concentrations_are_context_only(self):
        rows = read_pages(RELEASE / CMU)
        contexts = [r for r in rows if r["source"]["kind"] == "concentration_context"]
        self.assertEqual(len(contexts), 18)
        self.assertTrue(all(not r["program_ids"] and r["navigation"] for r in contexts))

    @skipUnless(find_spec("lxml"), "optional HTML parser")
    def test_cmu_column_years_and_slash(self):
        raw = b"""<html><body>2026-2027 Catalog<table class="sc_plangrid">
        <tr class="plangridyears"><th colspan="2">First-Year</th><th colspan="2">Second-Year</th></tr>
        <tr class="plangridterms"><th>Fall</th><th>Spring</th><th>Fall</th><th>Spring</th></tr>
        <tr><td>18-2xx</td><td></td><td><a class="code">42-640/24-658</a></td>
        <td><a class="code">03-010</a></td></tr></table>
        <table class="sc_courselist"><tr><td class="codecol"><a class="code">03-010</a></td></tr>
        <tr class="orclass"><td class="codecol">or <a class="code">42/86-631</a></td></tr>
        </table></body></html>"""
        p = parse(CMU, raw)
        g = p["plans"][0]
        self.assertEqual(g["wildcards"], [[3, 1, ["18-2xx"]]])
        self.assertEqual(g["periods"][1]["cells"], [])
        self.assertEqual(g["periods"][2]["year"], "Second-Year")
        self.assertEqual(g["periods"][2]["cells"][0][3:5], ["review", ["42-640/24-658"]])
        self.assertEqual(g["periods"][3]["cells"][0][3:5], ["one", ["03-010"]])
        self.assertEqual(p["tables"][0]["groups"], [["or", 1, [1, 2], False]])

    @skipUnless(find_spec("lxml"), "optional HTML parser")
    def test_unknown_edition_stops(self):
        with self.assertRaisesRegex(ValueError, "edition"):
            parse(UT, b"<html><body>2026-27 Edition Undergraduate 2024-2026</body></html>")
