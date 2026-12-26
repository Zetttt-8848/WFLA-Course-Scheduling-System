from copy import deepcopy
from unittest import TestCase

from . import cells, records as r


class Dornsife(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = {(p["ref"], p["page"]): p for p in r.load_paths()}

    def test_counts(self):
        s = r.verify()
        self.assertEqual([s[k] for k in ("program_ids", "paths", "rows", "coded_rows")], [93, 156, 5085, 1886])
        self.assertEqual(s["latest"]["paths"], 117)
        self.assertEqual(s["four_year_ids"], 52)
        self.assertEqual(s["four_year_ids_without_writ_gesm"], 43)
        self.assertEqual(next(r.progress_rows())["coverage"], s)

    def test_shared_and_track_specific(self):
        self.assertEqual(len({self.rows[i, 1]["program_id"] for i in range(16, 20)}), 1)
        self.assertEqual(self.rows[16, 1]["variant"], {"track": "creative_writing", "before_fall": 2023})
        self.assertEqual(self.rows[18, 1]["review"][0]["issues"], ["duplicate_option"])
        self.assertEqual(self.rows[19, 1]["variant"]["track"], "literature")
        self.assertEqual(self.rows[125, 2]["variant"]["track"], "iranian_studies")
        self.assertEqual(self.rows[13, 1]["name"], "Contemporary Latino and Latin American Studies (BA)")
        self.assertNotEqual(self.rows[40, 1]["program_id"], self.rows[38, 1]["program_id"])

    def test_term_filters(self):
        def astronomy(**filters):
            key = self.rows[38, 1]["program_id"]
            return {(x["ref"], x["page"]) for x in r.term_options(2, program_id=key, **filters)}
        self.assertEqual(astronomy(start_year=2026), {(38, 3)})
        self.assertEqual(astronomy(start_year=2025), {(38, 2)})
        self.assertEqual(astronomy(start_year=2026, edition=None, include_review=True), {(38, 1), (38, 3)})
        self.assertEqual(astronomy(start_year=2023, edition="2024-2025"), {(37, 2)})
        for args in ({"start_year": False}, {"program_id": "unknown"}, {"edition": "current"}):
            with self.assertRaises(ValueError):
                list(r.term_options(1, **args))

    def test_explicit_discrepancies(self):
        p = self.rows[38, 4]
        self.assertEqual(r.repeated_positions(p)["ASTR 400"], [[5, 3], [7, 3]])
        self.assertEqual(p["review"][0]["issues"], ["calendar_parity"])
        q = deepcopy(self.rows[38, 1])
        self.assertEqual(q["review"][0]["issues"], ["season"])
        self.assertEqual(q["terms"][4]["items"][1]["season_note"], "Spring")
        self.assertEqual(q["notes"]["physics_substitution"]["shown_seasons"][2], "Fall")
        q["review"].clear()
        with self.assertRaises(ValueError):
            r.validate_path(q)
        self.assertEqual(self.rows[64, 3]["terms"][4]["items"][3]["labels"], ["DCSI 351"])
        self.assertEqual(len(self.rows[64, 3]["review"]), 2)

    def test_nonadditive(self):
        self.assertEqual(self.rows[77, 1]["notes"]["single_with_two_positions"]["course"], "HBIO 120")
        self.assertEqual(self.rows[43, 1]["notes"]["either_or_both"]["spring"], ["BISC 194"])
        self.assertEqual(self.rows[44, 1]["notes"]["either_or_both"]["spring"], ["BISC 194", "BISC 199"])
        self.assertIn("before_csci103", self.rows[97, 1]["notes"])
        self.assertNotIn("before_csci103", self.rows[97, 2]["notes"])
        may = next(x for x in r.term_options(2, "Spring") if x["ref"] == 109)
        self.assertEqual(may["separate_sessions"][0]["labels"], ["SSCI 350"])
        self.assertTrue(all("SSCI 350" not in it["labels"] for it in may["items"]))

    def test_options(self):
        self.assertEqual(cells.parse("ENGL 300 - 499")["labels"], [])
        self.assertEqual(cells.parse("MATH 400+ Elective")["labels"], [])
        self.assertEqual(cells.parse("BISC/NEUR 199")["kind"], "shared_label")
        self.assertEqual(cells.parse("CHEM 423L or 465L (or 463L + 467L)")["groups"],
                         [["CHEM 423L"], ["CHEM 465L"], ["CHEM 463L", "CHEM 467L"]])
        self.assertEqual(cells.parse("CHEM 430 (FALL ONLY) or CHEM 432 (SPRING ONLY)")["by_option"],
                         {"CHEM 430": "Fall", "CHEM 432": "Spring"})
        self.assertEqual(cells.parse("BISC 490 or Upper Division Elective w/Lab")["kind"], "partial_options")
        self.assertEqual(cells.parse("2 TO 4 UNITS")["units"], [2, 4])
