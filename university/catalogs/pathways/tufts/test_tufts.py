from copy import deepcopy
from unittest import TestCase

from . import records as r


class Tufts(TestCase):
    def test_release(self):
        report = r.verify()
        self.assertEqual([report[k] for k in ("directory", "program_ids", "named_ids", "sample_ids",
                                             "coded_ids", "four_year_ids")], [83, 83, 64, 3, 3, 2])
        self.assertEqual(next(r.progress_rows())["coverage"], report)
        self.assertEqual(len(set(r.URLS.values())), 102)

    def test_shared_department(self):
        pages = {p["name"]: p["variants"] for p in r.programs()}
        self.assertEqual([v["course_count"] for v in pages["Chemistry"]], [16, 17])
        self.assertNotIn("CHEM 33", pages["Biochemistry"][0]["labels"])
        self.assertIn("CHEM 33", pages["Chemistry"][0]["labels"])
        self.assertEqual([v["course_count"] for v in pages["Biomedical Engineering"]], [10, None])
        self.assertFalse(pages["Biomedical Engineering"][1]["labels"])
        self.assertTrue(pages["Biomedical Sciences"][0]["labels"])
        self.assertFalse(r.listed(pages["Romance Studies"][0]))
        self.assertFalse(r.listed(pages["English"][0]))

    def test_pairs(self):
        self.assertEqual(r.plans.item("Chem 1/11")["kind"], "one")
        self.assertEqual(r.plans.item("Chem 31/33")["kind"], "all")
        self.assertEqual(r.plans.item("Bio 13 & 15")["kind"], "all")
        self.assertEqual(r.plans.item("Chem UL")["labels"], [])
        self.assertTrue(r.plans.item("Chem 82*")["earlier_encouraged"])
        with self.assertRaises(ValueError):
            r.plans.item("Chem 7/8")
        with self.assertRaises(ValueError):
            list(r.term_options(True, "Spring"))
        with self.assertRaises(ValueError):
            list(r.term_options(1, "Fall", program_id="not_known"))

    def test_semesters(self):
        self.assertEqual(len(list(r.term_options(3, "Spring"))), 8)
        for p in r.load_paths():
            if p["name"] == "Chemical Physics":
                self.assertNotIn(4, r.years(p))
        p = deepcopy(r.load_paths()[0])
        p["terms"][0]["year"] = 2
        with self.assertRaises(ValueError):
            r.validate_path(p)

    def test_tracks(self):
        g = r.rule_groups()
        ex = g["environment"]["examples_no_dates"]
        self.assertEqual(len(ex), 25)
        self.assertTrue(all(x["year"] is x["semester"] is None and len(x["items"]) == 5 for x in ex))
        self.assertIn(["CEE 167", "ENV 167"], [i["labels"] for x in ex for i in x["items"]])
        self.assertEqual(g["environment"]["tracks"][-1]["co_major_distribution"], [2, 3])
        self.assertEqual(g["ilcs"]["major_families"], 1)
        self.assertEqual(len(g["ilcs"]["single_language_refs"]), 6)

    def test_cohorts(self):
        g = r.rule_groups()
        self.assertEqual(g["credit_load"]["engineering"]["progress_cumulative"], [12, 24, 39, 54, 70, 86, 102, 120])
        self.assertEqual(g["credit_load"]["as_ba_bs"]["minimum_cumulative"], [9, 24, 39, 54, 69, 84, 99, 114])
        self.assertEqual([v["courses"] for v in g["applied_mathematics"]["variants"]], [13, 13, 14])
        self.assertEqual([v["courses"] for v in g["mathematics"]["variants"]], [10, 11, 10])
        self.assertEqual(g["cs_eng"]["cs_count_conflict"], [14, 15])
        self.assertIn("EC 13", g["quantitative_economics"]["plus_one_statistics"]["class_2024_to_2026"])
        self.assertNotIn("EC 13", g["quantitative_economics"]["plus_one_statistics"]["class_2027_onward"])
        self.assertEqual(g["biochemistry"]["typical_spring_time_conflict"], ["BIO 41", "CHEM 12"])
        self.assertEqual(g["biochemistry"]["conflicting_timing"]["requires"], "PHYS 2")
