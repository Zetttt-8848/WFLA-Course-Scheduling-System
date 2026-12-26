"""Offline controls on cohort selection, paired notes, typography, exception handling and units."""
from copy import deepcopy
import itertools
from pathlib import Path
import shutil
import tempfile
import unittest

from . import records as r, source, grid, checks, rules


class Music(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paths = list(r.load_paths())
        cls.tables = list(r.sheets())
        cls.review = r.audit()

    def test_scope(self):
        totals = r.verify()
        self.assertEqual((totals["directory_ids"], totals["matched_ids"]), (16, 12))
        self.assertEqual((totals["index_tables"], totals["index_links"], totals["distinct_pdfs"]), (27, 55, 35))
        self.assertEqual(totals["catalogue_year"]["2026"]["terms"], 136)
        self.assertEqual(totals["overall"]["printed_unit_checks"], 144)
        self.assertEqual(totals["overall"]["semester_rows"], 420)
        self.assertEqual(totals["overall"]["slots"], 968)
        self.assertEqual({v["name"] for v in r.programs()}, set(source.SECTION_IDS.values()))

    def test_index_reuse(self):
        winds, = [p for p in self.paths if p["name"] == source.WIND]
        self.assertEqual(len(winds["index_titles"]), 10)
        organ, = r.load_paths(year=2025)
        self.assertIn("Organ", organ["title"])
        self.assertEqual(len(list(r.term_options(1, "fall", catalogue_year=2026))), 17)
        self.assertFalse(any(p["name"] == "Choral Music (BA)*" for p in self.paths))
        self.assertEqual(sum(p["name"] == "Jazz Studies (BM)" for p in self.paths), 3)
        self.assertEqual(sum(p["name"] == source.STRINGS for p in self.paths), 4)

    def test_placeholders_and_units(self):
        slots = [i for p in self.paths for t in p["terms"] for i in t["items"]]
        self.assertFalse(any("X" in c for i in slots for c in i["codes"] if i["kind"] in grid.NAMED))
        self.assertTrue(any(i["category"] == "MXXX 301" for i in slots))
        self.assertEqual(sum(i["units"] is None for i in slots), 14)
        self.assertEqual(sum(i["units"] == [0, 0] for i in slots), 13)
        self.assertEqual(sum("individual_instruction" in i["flags"] for i in slots), 110)

    def test_wingdings_and_legend(self):
        slots = [i for p in self.paths for t in p["terms"] for i in t["items"]]
        self.assertEqual(sum("term_movable_with_advising" in i["flags"] for i in slots), 3)
        self.assertTrue(any(i["codes"] == ["MUSC 250mgw"] for i in slots))
        self.assertFalse(any(i["codes"] == ["WRIT 340w"] for i in slots))
        self.assertEqual(sum(grid.BOLD_NOTE in i["flags"] for i in slots), 17)
        self.assertEqual(len(self.review["year_comparisons"]), 4)
        self.assertTrue(all(x["printed"] == x["projected"] for x in self.review["year_comparisons"]))

    def test_muin_reverse(self):
        music, = [m for m in self.paths if m["name"] == "Music Industry (BS)"]
        choices = list(rules.music_industry_variants(music))
        self.assertEqual(len(choices), 2)
        for case in choices:
            checks.year_checks(case)
            matches = [t["season"] for t in case["terms"]
                       for i in t["items"] if i["codes"] == ["MTEC 176"]]
            self.assertEqual(matches, [case["mtec_176_in"]])
            self.assertEqual(sum(i["category"] == "musicianship" for t in case["terms"] for i in t["items"]), 3)
        self.assertEqual(sum(i["kind"] == "paired_choice" for t in music["terms"] for i in t["items"]), 2)
        with self.assertRaises(ValueError):
            list(rules.music_industry_variants(self.paths[0]))

    def test_credit_oracle(self):
        plain = [k for k in rules.TECH if not k.endswith("ab")]
        direct = set()
        for keep in itertools.product((False, True), repeat=len(plain)):
            chosen = tuple(k for k, ok in zip(plain, keep) if ok)
            if sum(4 if k == "MTEC 275" else 2 for k in chosen) == 8:
                direct.add(chosen)
        self.assertEqual({tuple(x["codes"]) for x in rules.technology_examples()}, direct)
        self.assertEqual(len(direct), 255)
        conditional = list(rules.technology_examples(prior=[]))
        self.assertEqual(len(conditional), 35)
        self.assertTrue(all(not q["printed_prerequisites"] for q in conditional))

    def test_sheet_contrasts(self):
        self.assertEqual(self.review["warning_types"], {"single_season_mismatch": 7, "group_headers_vs_degree": 2,
                         "semester_sum_vs_degree": 1, "consecutive_years_under_biennial_note": 1})
        self.assertEqual(self.review["positions_compared_to_single_season"], 106)
        w = self.review["warnings"]
        self.assertEqual([v["code"] for v in w if v["check"].startswith("consecutive")], ["MUCM 320"])
        self.assertEqual([v["printed"] for v in w if v["check"].startswith("semester_sum")], [130])
        self.assertEqual(sorted(v["printed"] for v in w if v["check"].startswith("group")), [129, 134])
        self.assertEqual(len(self.review["literal_prerequisite_comparisons"]), 25)
        self.assertTrue(all(r["earlier_positions"] for r in self.review["literal_prerequisite_comparisons"]))

    def test_membership_limits(self):
        notes = r.annotations()
        voice, = notes["vocal_arts"]
        self.assertFalse(voice["transfer_allowed"])
        self.assertEqual(voice["codes"], ["MUEN 310", "MUEN 311", "MUEN 312"])
        comp, = [n for n in notes["composition"] if n.get("test_out")]
        self.assertEqual(comp["test_out"], {"MPKS 301": "MPKS 250ab"})
        self.assertEqual(comp["prerequisites"]["MPKS 250b"], ["MPKS 250a"])
        documents = r.metadata()
        documents["documents"][voice["file"]]["source_sha256"] = "altered"
        with self.assertRaises(ValueError):
            rules.reviewed(documents)

    def test_tampered_plan(self):
        changed = deepcopy(self.paths[0])
        changed["terms"][0]["total"] += 1
        with self.assertRaises(ValueError):
            checks.year_checks(changed)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "data"
            shutil.copytree(r.RELEASE, p)
            target = p / "plans.jsonl"
            target.write_bytes(target.read_bytes().replace(b"WRIT 150", b"WRIT 999", 1))
            with self.assertRaises(ValueError):
                r.verify(p)
            with self.assertRaises(ValueError):
                r.publish(p, p, "2026-12-26")


if __name__ == "__main__":
    unittest.main()
