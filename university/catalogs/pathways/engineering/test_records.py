from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from .cornell import chart_counts, parse
from .policies import introduction, listed_computing, cart_cases, TUFTS_RULES
from .records import CORNELL, TUFTS, VUSE, RELEASE, verify, progress_rows, read_json, read_rows
from .vanderbilt import formula, conditions


class PackageTests(TestCase):
    def test_exhaustive_states(self):
        self.assertEqual(cart_cases(), {
            "incorrect_package": 226, "seat_missing": 20, "package_only": 2, "unverified": 8
        })

    def test_modules_not_three_incompatible_full_terms(self):
        seats = dict.fromkeys(("ES 1401", "ES 1402", "ES 1403"), "seat")
        self.assertEqual(introduction(seats), "package_only")
        self.assertEqual(introduction({**seats, "ES 1404": "seat"}), "incorrect_package")
        self.assertEqual(introduction({**seats, "ES 1403": "waitlist"}), "seat_missing")
        self.assertEqual(introduction({**seats, "ES 1402": "unknown"}), "unverified")
        del seats["ES 1402"]
        self.assertEqual(introduction(seats), "incorrect_package")
        with self.assertRaises(ValueError):
            introduction({"ES 1404": "maybe"})

    def test_path_change(self):
        pilot = {"ES 1404": "seat"}
        self.assertEqual(introduction(pilot, previous="modules"), "unverified")
        self.assertEqual(introduction(pilot, previous="modules", after_two_classes=True), "late_change")
        self.assertEqual(introduction(pilot, previous="pilot", after_two_classes=True), "package_only")

    def test_tufts_cohort_keys(self):
        self.assertEqual(listed_computing(2028), ("ES2", "CS11"))
        self.assertEqual(listed_computing(2029), ("ES2", "CS10"))
        self.assertIsNone(listed_computing(None))
        self.assertEqual(TUFTS_RULES["foundations"]["entry_on_or_after"], "Fall 2026")
        with self.assertRaises(ValueError):
            listed_computing(2035)


class SourcesTest(TestCase):
    def test_complete_snapshots_and_metadata(self):
        totals = verify()
        self.assertEqual({k: v["associated_ids"] for k, v in totals.items()},
                         {CORNELL: 14, TUFTS: 16, VUSE: 8})
        self.assertEqual(totals[TUFTS]["sheet_links_by_class"]["2026"], 2)
        self.assertEqual(totals[TUFTS]["index_links"], 80)
        self.assertEqual(totals[TUFTS]["unmatched_primary_contexts"], 2)
        self.assertEqual(totals[CORNELL]["semesters"], 112)
        self.assertEqual(totals[VUSE]["rules"], 185)
        self.assertEqual(totals[VUSE]["area_rules"], 57)
        self.assertTrue(all(r["coverage"] == totals[r["school_id"]] and r.get("N") is None
                            for r in progress_rows()))

    def test_cornell_alias_and_qualifications(self):
        cs = parse("Comp-Sci-CS")
        self.assertEqual(cs["semesters"][2][2]["options"], [[["ENGRD 2110", "CS 2110"]]])
        self.assertEqual(cs["semesters"][0][1]["options"], [[["CHEM 2090"], ["CHEM 2091"]]])
        self.assertIn([22, 23, "usually_together"], cs["selected_arrows"])
        self.assertIn([34, 43, "prior_or_concurrent"], cs["selected_arrows"])
        self.assertTrue(parse("Chem-Eng-ChemE")["semesters"][3][0]["review"])
        rows = deepcopy(read_rows(RELEASE / "cornell.edu.jsonl"))
        rows[0]["selected_arrows"][0][2] = "corequisite"
        with self.assertRaises(ValueError):
            chart_counts(rows)

    def test_vanderbilt_grammar(self):
        self.assertEqual(formula("MSE 1500+1500L or CHEM 1602+1602L"),
                         [["MSE 1500", "MSE 1500L"], ["CHEM 1602", "CHEM 1602L"]])
        self.assertEqual(formula("ES 1401-1403 or ES 1404"), [["ES 1401", "ES 1402", "ES 1403"], ["ES 1404"]])
        self.assertEqual(conditions("Corequisites: MATH 2300; PHYS 1602"),
                         [["corequisite", [["MATH 2300"]], ";"], ["corequisite", [["PHYS 1602"]]]])
        self.assertEqual(conditions("Prerequisite or Corequisite: CHEM 1601")[0][0], "prior_or_concurrent")
        self.assertEqual(conditions("Senior Standing. Corequisite: BME 4950 or CHBE 4950W")[1][0], "corequisite")
        with self.assertRaises(ValueError):
            formula("1234L")

    def test_exceptions_stay_visible(self):
        report = read_json(RELEASE / "coverage.json")
        self.assertEqual(report["schools"][VUSE]["prior_edition_pages"], 1)
        details = report["vuse_checks"]
        self.assertEqual(details["Biomedical Engineering"]["term_discrepancies"], [[4, 16, 17], [8, 14, 15]])
        self.assertEqual(details["Computer Science"]["reconciliation"]["integer_hour_pairs_matching_minimum"],
                         [[17, 20], [18, 19], [19, 18]])
        self.assertEqual(details["Electrical and Computer Engineering"]["missing_area_rules"], [[3, [["ECE 4285"]]]])

    def test_portable_hash(self):
        with TemporaryDirectory() as td:
            folder = Path(td)
            for p in RELEASE.iterdir():
                (folder / p.name).write_bytes(p.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
            self.assertEqual(verify(folder), verify())
            dest = folder / "tufts.edu.jsonl"
            dest.write_bytes(dest.read_bytes().replace(b'"2029"', b'"2028"') + b" ")
            with self.assertRaises(ValueError):
                verify(folder)
