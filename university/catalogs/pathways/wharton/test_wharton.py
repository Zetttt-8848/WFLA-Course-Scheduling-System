import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from .records import RELEASE, course_matches, linked_lists, load_paths, term_options, verify
from .rules import codes


class WhartonCurriculumTests(unittest.TestCase):
    def test_scope(self):
        totals = verify()
        self.assertEqual(totals["wharton_bs_ids"], 26)
        self.assertEqual(totals["linked_entries"], 20)
        self.assertEqual(totals["named_lists_linked_ids"], 23)
        data = load_paths()
        profiles = data["concentrations"]
        self.assertFalse(profiles[6]["links"])
        self.assertEqual(profiles[6]["rules"]["declaration_closed_after"], "Spring 2026")
        self.assertEqual(profiles[9]["rules"]["from_academic_year"], "2026-2027")
        self.assertEqual(len(profiles[16]["links"]), 4)
        self.assertEqual(len(list(linked_lists(profiles[16]))), 3)
        self.assertTrue(profiles[18]["rules"]["second_only"])
        self.assertEqual(profiles[14]["rules"]["dual_total_cu"], 8)

    def test_aliases_and_skills(self):
        self.assertEqual(codes("REAL/FNCE/BEPP 2300"), ["REAL 2300", "FNCE 2300", "BEPP 2300"])
        self.assertEqual(codes("BEPP 2200x, CIS4190/5190"), ["BEPP 2200x", "CIS 4190", "CIS 5190"])
        profiles = load_paths()["concentrations"]
        analytics = profiles[3]["rules"]
        self.assertEqual(analytics["menu"][0]["skills"], ["a", "c"])
        self.assertEqual(len(analytics["menu"]), 66)
        self.assertEqual(analytics["credit_max_one_row"][1], ["CIS 5200"])
        real = profiles[17]["rules"]["menu"]
        self.assertEqual(real[8]["pre_labels"], ["STAT 1010"])
        self.assertEqual(real[8]["cu"], 0.5)
        self.assertEqual(real[4]["labels"], ["REAL 2300", "FNCE 2300", "BEPP 2300"])

    def test_single_degree_template(self):
        data = load_paths()
        self.assertEqual(data["core"]["minimum_cu"], 37)
        f = data["core"]["fundamentals"]
        self.assertEqual(len(f["all_of"]) + len(f["one_of"]) + len(f["statistics_paths"][0]),
                         f["published_count"])
        self.assertEqual(len(term_options(1)), 2)
        self.assertEqual(term_options(1, "spring")[0]["fundamental_options"][1], ["LGST 1000", "LGST 1010"])
        self.assertNotIn("program_id", term_options(1)[0])
        self.assertEqual(term_options(3, "spring"), [])
        self.assertIsNone(term_options(4)[0]["season"])
        self.assertNotIn("coded", term_options(4)[0])
        with self.assertRaises(ValueError):
            term_options(5)

    def test_season_and_prerequisites(self):
        senior = load_paths()["core"]["senior"]
        self.assertEqual(senior["additional_pre_from_fall_2027"], "all_business_fundamentals")
        fnce = senior["options"][1]
        self.assertEqual(fnce["additional_pre_all_of_any"],
                         [["FNCE 1000", "FNCE 1008"], ["FNCE 1010", "FNCE 1018"]])
        match = {r["course"]: r for r in course_matches()}
        self.assertNotIn("shared_options", match.get("LGST 4010", {}).get("layers", []))
        self.assertNotIn("shared_options", match.get("OIDD 2010", {}).get("layers", []))
        self.assertIn("shared_options", match["MGMT 2090"]["layers"])
        self.assertIn("shared_options", next(r for r in course_matches("202710")
                                             if r["course"] == "MGMT 2150")["layers"])
        self.assertEqual(len(match["BEPP 1000"]["sections"]), 14)
        self.assertEqual(match["WH 1010"]["sections"], [])
        self.assertEqual(sum(bool(s["start"]) for r in match.values() for s in r["sections"]), 48)
        with self.assertRaises(ValueError):
            course_matches("202720")

    def test_crlf_and_change_detection(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            for p in RELEASE.iterdir():
                (folder / p.name).write_bytes(p.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
            verify(folder)
            with (folder / "core.json").open("ab") as f:
                f.write(b" ")
            with self.assertRaises(ValueError):
                verify(folder)
