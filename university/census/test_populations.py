"""Offline tests on the filtered long table and follow-up CDS records."""
from __future__ import annotations

import unittest

from . import cds_extension, populations
from .source import read


class TestAdditionalReports(unittest.TestCase):
    def test_cds_followup(self):
        source = read("cds_extension_sources.json")
        rows = read("cds_extension.json")
        cds_extension.verify(rows, source)
        penn = next(row for row in rows if row["school_id"] == "upenn.edu")
        self.assertEqual(penn["b2_undergraduates"] - penn["undergraduates"], 1247)
        penn["b2_undergraduates"] = penn["undergraduates"]
        with self.assertRaises(ValueError):
            cds_extension.verify(rows, source)

    def test_penn_requires_both_rows(self):
        b = ["B1 Total degree-seeking 2 3 4 5", "B1 Total of all undergraduate degree-seeking students 14",
             "B1 Total of all graduate degree-seeking students 8", "B1 GRAND TOTAL ALL STUDENTS 22",
             "Note: degree-seeking students enrolled in traditional programs.", "B2 TOTAL 1 14 20"]
        staff = ["I1 a) Total number of instructional faculty 6 2 8"]
        values, check = cds_extension.penn(b, staff)
        self.assertEqual(values, [5, 9, 14, 8, 22, 6, 2, 8])
        self.assertEqual(check["b2_undergraduates"], 20)
        with self.assertRaises(ValueError):
            cds_extension.penn(b[:-1], staff)

    def test_sources_and_gaps(self):
        rows = list(populations.observations())
        sheets = populations.as_sheets(rows)
        self.assertEqual(len(sheets["逐校状态"]), len(read("crosswalk.json"))+1)
        self.assertEqual(len(sheets["校方统计长表"]), len(rows)+1)
        self.assertEqual(len({r["school_id"] for r in rows if r["series"].startswith("CDS")}) +
                         len(read("cds_gaps.json")), len(read("crosswalk.json")))
        self.assertFalse(any("None" in r["locator"] for r in rows))
        with self.assertRaises(ValueError):
            populations.validate(rows + [rows[0]])
        with self.assertRaises(ValueError):
            populations.validate([*rows[:-1], {**rows[-1], "url": "https://invalid.example.org/"}])

    def test_blank_and_zero(self):
        records = list(populations.observations())
        self.assertTrue(any(r["value"] == 0 and r["status"] == "校表数值" for r in records))
        blanks = [r for r in records if r["value"] is None]
        self.assertTrue(blanks)
        blanks[0]["value"] = 0
        with self.assertRaises(ValueError):
            populations.validate(records)

    def test_progress_metrics(self):
        records = list(populations.progress_rows())
        self.assertEqual(len({tuple(r[k] for k in ("school_id", "term", "scenario_id", "run_id"))
                              for r in records}), len(records))
        self.assertTrue(all(r["status"] == "reference_only" and not set(r) & {"N", "K"} for r in records))
        michigan = [r["term"] for r in records if r["school_id"] == "umich.edu"]
        self.assertEqual(michigan, [f"{year}-fall" for year in range(2022, 2026)])
