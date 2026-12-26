from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import tempfile
import unittest

from . import proof, records, rules, source, tree


class CatalogIntegrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = {p["slug"]: p for p in records.catalog()}
        cls.prior = list(records.programs())

    def test_scope(self):
        report = records.verify()
        self.assertEqual((report["sitemap_rows"], report["sitemap_unique"], report["catalog_urls"]), (313, 310, 145))
        self.assertEqual(len(self.catalog), 145)
        self.assertEqual(len(self.prior), 143)
        self.assertEqual(report["strict_matches"], 140)
        self.assertEqual((report["directory_evidence"], report["directory_named"]), (142, 137))
        self.assertEqual(sum(bool(p["root"]) for p in self.catalog.values()), 141)
        self.assertEqual(report["direct_references"], 11633)
        self.assertEqual(report["distinct_codes"], 4142)
        self.assertEqual(report["expandable_local_groups"], 586)

    def test_no_title_or_code_alone(self):
        health = {p["code"]: p for p in self.prior if p["name"] == "Public Health BS"}
        self.assertTrue(health["0789"]["page"])
        self.assertIsNone(health["00J5"]["source"])
        self.assertNotEqual(health["00J5"]["unit_ids"], health["0789"]["unit_ids"])
        pairs = [p for p in self.prior if p["code"] == "0453"]
        self.assertEqual(len({p["program_id"] for p in pairs}), 2)
        self.assertEqual(len({p["page"]["url"] for p in pairs}), 2)
        self.assertIsNone(self.catalog["LINGUISTICSBA"]["program_id"])
        self.assertIsNone(self.catalog["ECOLOGYBEHAVIORANDEVOLUTIONBS"]["program_id"])
        self.assertEqual([x["from"] for x in rules.PUBLIC_CHECKS["biology"]["name_effective_conflict"]],
                         ["Fall 2026", "Winter 2027"])

    def test_catalog_edition_not_course_edition(self):
        labels = [v for p in self.catalog.values() for v in records.courses(p)]
        self.assertEqual(Counter(v["year"] for v in labels), {2026: 10085, 2025: 1428, 2024: 118, 2023: 1, 2022: 1})
        econ = self.catalog[rules.ECON["slug"]]
        self.assertEqual(Counter(v["year"] for v in records.courses(econ)), {2025: 23, 2026: 2})
        self.assertEqual({v["code"] for v in records.courses(econ) if v["year"] == 2026},
                         {"ECON 109D", "ECON 109DL"})
        self.assertTrue(all("/course/" + str(v["year"]) + "/" in v["course_url"] for v in labels))

    def test_reviewed_groups(self):
        cs = list(rules.cs_choices(self.catalog[rules.CS["slug"]]))
        self.assertEqual(len({tuple(p["preparation"] + p["upper"]) for p in cs}), 80)
        self.assertEqual(sum(p["additional_at_least_one_of"] == ["COM SCI 130", "COM SCI 132"] for p in cs), 40)
        self.assertTrue(all(("COM SCI 130" in p["upper"]) != bool(p["additional_at_least_one_of"]) for p in cs))
        econ = list(rules.econ_choices(self.catalog[rules.ECON["slug"]]))
        self.assertEqual(len(econ), 4)
        self.assertEqual({tuple(r["upper"][-2:]) for r in econ},
                         {("ECON 104", "ECON 104L"), ("ECON 109D", "ECON 109DL")})
        self.assertTrue(all(("MATH 31AL" in p["preparation"]) != ("MATH 31A" in p["preparation"]) for p in econ))
        self.assertEqual(len(set(rules.biology_lower())), 24)

    def test_conservative_grammar(self):
        labels = [[1, 100, "X 1"], [2, 0, "X 2"]]
        self.assertEqual(tree.select("Select one course from:", labels, [], False), ["pick", 1])
        self.assertEqual(tree.select("Complete the following two courses:", labels, [], False), ["all", 2])
        self.assertIsNone(tree.select("Complete the following three courses:", labels, [], False))
        self.assertIsNone(tree.select("Select one course from:", labels, [], True))
        self.assertIsNone(tree.select("Select one course from:", labels, [{}], False))
        self.assertIsNone(tree.select("Select one course from: with prior approval.", labels, [], False))
        self.assertIsNone(tree.select("Select one course from:", labels * 2, [], False))
        self.assertEqual(tree.select("Complete 4 units minimum from:", labels, [], False), ["min_units", 4])

    def test_series_and_bounded_output(self):
        groups = [r for p in self.catalog.values() for r in tree.walk(p["root"])]
        series = [g for g in groups if g["instruction"] == ["series", 1]]
        self.assertEqual(sum(tree.choice_count(g) is not None for g in series), 51)
        problem_group = next(g for g in series if tree.choice_count(g) is None)
        with self.assertRaises(ValueError):
            list(tree.alternatives(problem_group))
        big = max(groups, key=lambda g: tree.choice_count(g) or 0)
        self.assertGreater(tree.choice_count(big), 10000)
        with self.assertRaises(ValueError):
            list(tree.alternatives(big))

    def test_raw_field_filter(self):
        doc = {"props": {"pageProps": {"annualisedSiteConfig": {"currentYear": "2026",
                       "years": [{"label": "2026-27", "value": "current"}]},
                       "pageContent": {"title": "Synthetic", "staff": "not for export"}}}}
        page = ('<script id="__NEXT_DATA__" type="application/json">' + json.dumps(doc) + "</script>").encode()
        self.assertEqual(source.document(page, ("title",)), {"title": "Synthetic"})
        with self.assertRaises(ValueError):
            source.document(page.replace(b"2026-27", b"2025-26"), ("title",))

    def test_crlf_and_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            for path in (*proof.files(records.RELEASE), records.RELEASE / "coverage.json"):
                (base / path.name).write_bytes(path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
            self.assertEqual(records.verify(base)["directory_ids"], 143)
            part = base / "degrees-01.jsonl"
            part.write_bytes(part.read_bytes() + b"\r\n")
            with self.assertRaises(ValueError):
                records.verify(base)
