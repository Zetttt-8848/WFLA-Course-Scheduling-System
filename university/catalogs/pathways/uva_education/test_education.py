"""Run offline via python -m unittest university.catalogs.pathways.uva_education.test_education."""
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from shutil import copytree

from . import records as r, source, branches


def cells(plan):
    return [slot for term in plan["terms"] for slot in term["items"]]


class TestEducation(unittest.TestCase):
    def test_links_and_consistency(self):
        stats = r.verify()
        self.assertEqual([stats["by_metric"][k] for k in r.METRICS], [8, 7, 6, 5, 0])
        self.assertEqual(stats["slots_before_selection"], 98)
        self.assertEqual(len(set(pid for _, pid, _ in r.support())), 8)
        self.assertTrue(all(not s["source_sha256"] for s in r.sources()))
        self.assertEqual(sum(bool(s["catalogue_year"]) for s in r.sources()), 1)
        k = next(a for a in r.programs() if a["key"] == "kinesiology")
        self.assertNotEqual(k["url"], k["directory_url"])
        self.assertEqual([m for m, pid, _ in r.support() if pid == k["program_id"]], ["evidence"])

    def test_consistent_field(self):
        options = list(r.teaching_options("secondary"))
        self.assertEqual(Counter(o["field"] for o in options), {field: 4 for field in source.TRACKS})
        selected = [o for o in options if o["field"] == "mathematics"]
        for o in selected:
            self.assertEqual([s["selected"] for s in cells(o) if s["track"]],
                             ["EDIS 4450", "EDIS 4854", "EDIS 4864", "EDIS 4451", "EDIS 4874", "EDIS 4884"])
            self.assertEqual([len(t["items"]) for t in o["terms"][2:]], [5, 3])
        self.assertEqual(sum(1 for _ in r.teaching_options("secondary", still_due=[])), 4)

    def test_entry_year_and_exceptions(self):
        for p in source.TEACHING:
            o = next(r.teaching_options(p, entry_year=2, still_due=()))
            self.assertEqual(len(cells(o)), 13)
            self.assertNotIn("EDIS 2800", [s["selected"] for s in cells(o)])
            self.assertEqual(o["earlier"][0]["codes"], ["EDIS 2800"])
            self.assertIsNone(o["earlier"][0]["season"])
        with self.assertRaises(ValueError):
            next(r.teaching_options("special", entry_year=1))
        with self.assertRaises(ValueError):
            next(r.teaching_options("esl", still_due=["generic"]))

    def test_esl_options(self):
        o = list(r.teaching_options("esl"))
        self.assertEqual(Counter(len(p["terms"][0]["items"]) for p in o), {3: 6, 4: 12, 5: 6})
        self.assertEqual({s["selected"] for p in o for s in cells(p) if s["line"] == 154},
                         {"EDLF 3150", "EDLF 3170", "EDLF 3180"})
        self.assertTrue(all(x["terms"][1]["items"][0]["selected"] == "EDIS 3016" or
                            x["terms"][1]["items"][0]["season_options"] for x in o))
        self.assertEqual(len(list(r.teaching_options("esl", still_due=[]))), 2)

    def test_placement_constraints(self):
        for p in r.load_paths():
            combos = list(branches.allowed_day_sets(p, "MTWRF"))
            self.assertEqual(len(combos), 10)
            self.assertTrue(all(len(d) == (2 if p["key"] in {"esl", "secondary"} else 3) for d in combos))
            self.assertIsNone(p["conditions"]["spring_site"]["hours"])
            self.assertEqual(branches.check_window(p, abroad=[(2, "fall"), (3, "summer")]), [])
            self.assertEqual(branches.check_window(p, extra_final_courses=1, abroad=[(3, "spring")]),
                             ["final_semester_no_extra_courses", "school_based_term_study_abroad"])
            with self.assertRaises(ValueError):
                list(branches.allowed_day_sets(p, "MMT"))

    def test_admission_and_practice(self):
        rules = r.rules()
        early = rules["admission"]["early_elementary"]
        self.assertEqual(early["natural_science"]["distinct_departments"], 2)
        self.assertEqual(early["distinct"], ["mathematics", "data"])
        self.assertEqual(early["child_development"]["elementary"], ["PSYC 2700", "EDLF 3150"])
        y = rules["youth"]
        self.assertEqual(len(y["entry_examples"]["codes"]), 5)
        self.assertEqual(sum(len(e["codes"]) for e in y["optional_concentration_examples"]), 12)
        self.assertEqual(y["practice"]["approximate_hours"], 135)
        self.assertEqual(len(rules["secondary"]["content_corequisites"]), 7)

    def test_transfer_is_partial(self):
        guide = r.speech_transfer()
        choices = list(branches.speech_core_variants(guide))
        self.assertEqual(len(choices), 4)
        self.assertEqual({tuple(q["core_units"] for q in x) for x in choices},
                         {(12, 6, 0, 3), (9, 9, 0, 3), (9, 6, 3, 3), (6, 9, 3, 3)})
        self.assertEqual(choices[0][3]["core_labels"], ["EDHS 4150"])
        self.assertEqual(choices[0][3]["unfilled_to_minimum_from_core_alone"], 9)
        self.assertEqual([v["season"] for v in choices[0]], ["fall", "spring"] * 2)
        self.assertFalse(any("year" in v for v in choices[0]))
        guide["core"][-1]["transfer_semesters"] = [2]
        self.assertFalse(list(branches.speech_core_variants(guide)))

    def test_fails_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            path = copytree(r.RELEASE, Path(folder) / "data")
            rules = path / "conditions.json"
            rules.write_bytes(rules.read_bytes().replace(b"135", b"145"))
            with self.assertRaises(ValueError):
                r.verify(path)
        with self.assertRaises(ValueError):
            source._slot("secondary", 241, "* EDIS 1234: unknown area", False, {})
