"""Independent row, gate and workbook checks for the access audit."""

import json
from collections import Counter
from copy import deepcopy
import unittest

from ..baseline.replay import population
from ..campus.protocol import PROOFS, scenarios
from ..policies import load_profiles
from ..policies.offerings import rooms
from .registry import HERE, allowed_url, build, progress_rows, validate
from .reports import check_index, workbook_sheets


class TestSourceCoverage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = build()
        cls.campuses = cls.report["schools"]
        cls.sources = json.loads((HERE / "sources.json").read_text("utf8"))
        cls.domains = {s["domain"] for s in population()}

    def test_exact_tied_school_set(self):
        self.assertEqual(len(self.domains), 41)
        self.assertEqual(len(self.campuses), len(self.domains))
        self.assertEqual({c["school_id"] for c in self.campuses}, self.domains)
        self.assertEqual(set(self.sources), self.domains)
        self.assertEqual(sorted(c["rank"] for c in self.campuses)[-8:], [34] * 8)
        self.assertTrue(max(c["rank"] for c in self.campuses) <= self.report["population"]["threshold"]
                        < self.report["population"]["next_rank"])
        self.assertEqual(len({c["unitid"] for c in self.campuses}), 41)
        self.assertEqual(self.report["totals"]["required_units"], 41 * len(tuple(scenarios())))

    def test_source_notes_are_unique_and_recoverable(self):
        expected = Counter(s["kind"] for group in self.sources.values() for s in group)
        self.assertEqual(expected, self.report["totals"]["by_kind"])
        self.assertEqual(sum(expected.values()), self.report["totals"]["reviewed_pages"])
        for row in self.campuses:
            indexed = {s["source_id"]: s for s in row["reviewed"]}
            self.assertEqual(len(indexed), len(row["reviewed"]))
            for kind in ("student", "schedule"):
                refs = row["references"][kind]
                self.assertTrue(refs)
                self.assertEqual([indexed[k]["url"] for k in refs],
                                 [s["url"] for s in self.sources[row["school_id"]] if s["kind"] == kind])
            self.assertTrue(all(x["school_id"] == row["school_id"] for x in indexed.values()))

    def test_no_spoofed_domains_or_tokenized_urls(self):
        for url in ("http://mit.edu", "https://mit.edu.other.edu/", "https://evilmit.edu/",
                    "https://mit.edu@other.edu/", "https://other.edu@mit.edu/",
                    "https://mit.edu/records?token=example", "https://mit.edu/#secret",
                    "https://mit.edu:443/x", "https://mit.edu/ bad"):
            with self.subTest(url=url):
                self.assertFalse(allowed_url("mit.edu", url))
        self.assertTrue(allowed_url("wustl.edu", "https://registrar.washu.edu/"))
        self.assertFalse(allowed_url("umich.edu", "https://registrar.washu.edu/"))

    def test_reject_omissions_duplicates_and_injected_results(self):
        def check(fn):
            data = deepcopy(self.sources)
            fn(data)
            with self.assertRaises(ValueError):
                validate(data, self.domains)
        check(lambda d: d.pop("mit.edu"))
        check(lambda d: d["mit.edu"].append(d["mit.edu"][0]))
        check(lambda d: d["mit.edu"].clear())
        check(lambda d: d["mit.edu"][0].update(channel="approved"))
        check(lambda d: d["mit.edu"][0].update(checked="2026-12-32"))
        check(lambda d: d["mit.edu"][0].update(title="=BAD()"))
        check(lambda d: d["mit.edu"][0].update(pass_95=True))

    def test_full_proof_gaps_never_become_acceptance(self):
        rows = list(progress_rows(self.report))
        self.assertEqual(len(rows), 41)
        self.assertEqual(self.report["totals"]["full_input_packages_in_review"], 0)
        for campus, progress in zip(self.campuses, rows, strict=True):
            self.assertEqual(set(campus["missing_full_proofs"]), set(PROOFS))
            self.assertEqual(progress["school_id"], campus["school_id"])
            self.assertEqual(progress["scenario_id"], "public_source_review")
            for row in (campus, progress):
                self.assertEqual(row["status"], "reference_only")
                self.assertEqual(row["evidence_type"], "real_partial")
                for field in ("N", "K", "hard_violations", "pass_95"):
                    self.assertIsNone(row[field])
            self.assertIsNone(progress["affected"])
            self.assertIsNone(progress["recovered"])

    def test_original_census_examples_and_room_rows(self):
        ledger = json.loads((HERE.parent / "census" / "institutions.json").read_text("utf8"))
        census = {s["school_id"]: s for s in ledger}
        profiles = load_profiles()
        totals = Counter()
        for c in self.campuses:
            domain = c["school_id"]
            for field in ("unitid", "undergraduates", "staff_year", "enrollment_year",
                          "instructional_total", "instructional_fte", "city", "state"):
                self.assertEqual(c[field], census[domain][field])
            records = list(rooms(domain))
            n_capacity = sum(x["capacity"] is not None for x in records)
            n_examples = len(profiles[domain]["observed"])
            self.assertEqual(len(records), c["room_records"])
            self.assertEqual(n_capacity, c["with_capacity"])
            self.assertEqual(n_examples, c["schedule_examples"])
            self.assertEqual(sum(s["records"] for s in c["example_references"]), n_examples)
            self.assertEqual(sum(s["records"] for s in c["room_references"]), len(records))
            self.assertEqual(sum(s["with_capacity"] for s in c["room_references"]), n_capacity)
            totals.update(room_records=len(records), with_capacity=n_capacity, schedule_examples=n_examples)
        for key, total in totals.items():
            self.assertEqual(total, self.report["totals"][key])

    def test_public_index_and_export_tables(self):
        check_index(self.report)
        sheets = workbook_sheets(self.report)
        for table in sheets.values():
            header = table[0]
            self.assertEqual(len(header), len(set(header)))
            self.assertEqual({len(r) for r in table}, {len(header)})
        self.assertTrue(all(row[-3:] == (None, None, None) for row in sheets["逐校核对"][1:]))
        self.assertEqual(len(sheets["逐校核对"]) - 1, 41)
        self.assertEqual(len(sheets["全校缺口"]) - 1, 41 * len(PROOFS))
        self.assertEqual(len(sheets["访问与限制"]) - 1, self.report["totals"]["reviewed_pages"])


if __name__ == "__main__":
    unittest.main()
