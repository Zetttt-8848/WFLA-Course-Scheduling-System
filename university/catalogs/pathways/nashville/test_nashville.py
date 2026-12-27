from collections import Counter
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from urllib.parse import urlsplit

from . import records as r, review


class NashvilleTest(TestCase):
    def test_seal_and_progress_are_reference_only(self):
        check = review.verify()
        self.assertEqual((check["peabody_groups"], check["unresolved_menu_rows"]), (37, 4))
        row, = r.progress_rows()
        self.assertEqual((row["evidence_type"], row["status"]), ("real_partial", "reference_only"))
        self.assertTrue(all(row.get(k) is None for k in ("N", "K", "pass_95", "hard_violations")))
        self.assertEqual(row["coverage"]["catalog"]["clauses"], 212)
        with patch.object(r, "verify", side_effect=ValueError("tampered")):
            with self.assertRaisesRegex(ValueError, "tampered"):
                list(r.progress_rows())

    def test_modified_file_is_rejected(self):
        with TemporaryDirectory() as tmp:
            folder = copytree(r.RELEASE, Path(tmp) / "data")
            with (folder / "sources.json").open("ab") as out:
                out.write(b" ")
            with self.assertRaisesRegex(ValueError, "release checksum"):
                r.verify(folder)

    def test_public_source_inventory(self):
        inputs = r.sources()["inputs"]
        self.assertEqual({k: v.get("pages") for k, v in inputs.items()},
                         {"catalog25": 1009, "book": 75, "premed": 2, "schedule": 1, "ai": None})
        for row in inputs.values():
            url = urlsplit(row["url"])
            self.assertEqual(url.scheme, "https")
            self.assertIn(url.netloc, {"cdn.vanderbilt.edu", "computing.vanderbilt.edu"})
            self.assertRegex(row["sha256"], r"^[a-f0-9]{64}$")
        self.assertTrue(all(Path(f).suffix in (".json", ".jsonl") for f in r.FILES))

    def test_distinct_populations_and_credits(self):
        programs = list(r.programs())
        self.assertEqual(Counter(p["edition"] for p in programs),
                         {"2026-27": 6, "2025-26": 8, "fall_2027_earliest": 1})
        future, = [p for p in programs if p["future_only"]]
        self.assertEqual([m for m, pid, _ in r.support() if pid == future["program_id"]], ["evidence"])
        self.assertEqual(r.guidance()["ai"]["calculated_total"], 39)
        self.assertIsNone(r.guidance()["owen"]["program_id"])
        self.assertTrue(r.handbook()["rules"]["education"]["year_5"]["outside_scope"])
        self.assertFalse(any(y["year"] > 4 for y in review.blair_terms()))
        metric = [pid for m, pid, _ in r.support() if m == "sample_with_four_year_codes"]
        self.assertEqual((len(metric), len(set(metric))), (2, 1))

    def test_arithmetic_sequence_and_supplements(self):
        terms = list(review.blair_terms())
        self.assertEqual((len(terms), sum(t["main_slots"] for t in terms),
                          sum(t["supplemental_slots"] for t in terms)), (36, 336, 24))
        self.assertEqual(Counter(t["year_one_music_history"]["status"] for t in terms if t["year"] == 1),
                         {"other_semester": 10, "title_label_review": 4})
        self.assertEqual([(t["plan"], t["year"], t["season"], t["computed"], t["stated"])
                          for t in terms if t["arithmetic"] != "equal"],
                         [("integrated", 1, "spring", [17, 17], [16, 17]),
                          ("instrumental_teacher", 3, "spring", [14, 14], [15, 15]),
                          ("vocal_teacher", 1, "spring", [15, 15], [16, 16])])
        with self.assertRaises(ValueError):
            list(review.blair_terms("owen"))

    def test_peabody_menus_preserve_uncertainty(self):
        groups = list(review.peabody_groups())
        self.assertEqual(sum(len(g["rows"]) for g in groups), 280)
        self.assertEqual(len({c for g in groups for c in g["no_exact_heading"]}), 18)
        self.assertEqual([i for g in groups for i in g["unresolved"]],
                         [[233, 14], [233, 15], [240, 5], [248, 3]])
        self.assertEqual([i["code"] for i in r.catalog() if len(i["roles"]) > 1],
                         ["EDUC 1220", "SPED 1210"])
        with self.assertRaises(ValueError):
            list(review.peabody_groups("ai"))

    def test_hod_windows_do_not_resolve_conflicting_credits(self):
        for y in (3, 4):
            for term, prior, total in (("fall", "spring", 15), ("spring", "fall", 15), ("summer", "spring", 12)):
                row = review.hod_window(y, term)
                self.assertEqual(row["preceding_design_season"], prior)
                self.assertEqual(row["term_units"], total)
                self.assertTrue(row["approval_required"])
                self.assertFalse(row["design_credit_resolved"])
                self.assertEqual(row["design_readings"]["program"]["two_term_units"], [total + 3] * 2)
                self.assertEqual(row["design_readings"]["course"]["two_term_units"], [total] * 2)
                self.assertEqual(row["conditional_prior"]["program_before_summer_2023"], ["HOD 2400"])
        self.assertEqual(row["context"]["degree"]["college_bs"]["hours"], 120)
        self.assertIsNone(row["context"]["degree"]["program_degree_hours"])
        self.assertIsNone(row["context"]["weekly"]["seminar_included_in_hours"])
        self.assertFalse(row["context"]["optional_honors"]["required_for_capstone"])
        for args in ((2, "spring"), (5, "fall"), (3, "winter"), (3.0, "fall")):
            with self.assertRaises(ValueError):
                review.hod_window(*args)

    def test_reverse_lookup_includes_wrapped_headings_and_detects_changes(self):
        class Page:
            def get_text(self):
                return "SPEDH3308 - A\nsecond line\nCourse Description\n"
        row = {"code": "SPEDH 3308", "heading": {"page": 1, "line": 1}}
        with patch.object(r, "catalog", return_value=[row]):
            self.assertEqual(review._recheck_headings([Page()], None), 1)
            row["heading"] = None
            with self.assertRaisesRegex(ValueError, "heading lookup"):
                review._recheck_headings([Page()], None)

    def test_term_reference_is_never_eligibility(self):
        data = {t["code"]: t for t in r.inspect_term(
            ["HOD 4950", "HOD 4951", "HOD 2051", "OTHER 0000", "MUTH 2300", "CS 1104"],
            earlier=["HOD 4949", "MUTH 2200", "CS 1100"], season="summer")}
        self.assertEqual(data["HOD 2051"]["state"], "no_exact_heading")
        self.assertEqual(data["OTHER 0000"]["state"], "outside_extract")
        clauses = {tuple(c["clause"]["any_of"]): c["status"] for c in data["HOD 4950"]["clauses"]}
        self.assertEqual(clauses["HOD 4949",], "code_seen")
        self.assertEqual(clauses["HOD 4951",], "code_seen")
        self.assertEqual(clauses["HOD 4952",], "no_code_in_supplied_sets")
        self.assertEqual(clauses["HOD 2400",], "review")
        self.assertEqual(data["CS 1104"]["clauses"][0]["status"], "prior_match_review")
        self.assertIn("review", [q["status"] for q in data["MUTH 2300"]["clauses"] if q["matches"]])
        for codes in ("HOD 4950", ["HOD 4950"]):
            with self.assertRaises(ValueError):
                list(r.inspect_term(codes, season="winter" if isinstance(codes, list) else None))
