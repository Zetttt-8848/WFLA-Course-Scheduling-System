from copy import deepcopy
from unittest import TestCase

from . import checks, records as r


class Pittsburgh(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = {p["id"]: p for p in r.load_paths()}
        cls.tests = {p["id"]: p for p in r.observations()["curricula"]}

    def test_denominator(self):
        report = r.verify()
        self.assertEqual(report["directory"], {"evidence": 12, "named_list": 12, "sample": 5,
                         "sample_with_year_code": 5, "sample_with_four_year_codes": 4})
        self.assertEqual(report["current_ids"], 11)
        self.assertEqual(report["historical_only_ids"], 1)
        self.assertEqual(report["plans"], 7)
        self.assertEqual(report["terms"], 56)
        self.assertEqual(report["slots"], 374)
        self.assertEqual(report["single_term_options"], 145)
        self.assertEqual(len(list(r.programs())), 12)
        self.assertEqual(len({p["program_id"] for p in self.docs.values()}), 5)
        self.assertEqual(r.sources()["supporting"]["stats"]["anchors"], {"statistics": "Statistics and Data Science"})

    def test_units_by_comparison(self):
        for key, expected in {"voice": [429, 429, 429, 423], "piano": [376, 376, 382, 382],
                              "strings": [380, 392, 380, 380], "winds": [379, 391, 379, 379]}.items():
            d = self.tests[key]["degree_comparison"]
            self.assertEqual([d[k] for k in ("minimum", "categories", "headings", "listed_sum")], expected)
        gap = self.tests["voice"]["terms"][4]
        self.assertIsNone(gap["footer"])
        self.assertEqual([gap["listed_sum"], gap["stated"]], [48, 54])
        self.assertIsNone(self.tests["irps"]["terms"][0]["listed_sum"])

    def test_current_paths(self):
        for key in ("stats_1", "stats_2"):
            choices = list(r.term_options(1, "spring", key=key))
            self.assertEqual(len(choices), 2)
            self.assertTrue(all(("15-110" in x["codes"]) != ("15-112" in x["codes"]) for x in choices))
            times = checks.statistics_order(self.docs[key])
            self.assertTrue(times["linear_algebra_before_401"])
            self.assertTrue(times["401_no_later_than_topics"])
            self.assertFalse(times["grades_verified"])
        paths = list(r.term_options(1, "spring", key="irps"))
        self.assertEqual([x["codes"] for x in paths], [["84-110", "84-226"], ["84-110", "84-275"]])
        self.assertTrue(all(x["unresolved_rows"] for x in paths))
        self.assertRaises(ValueError, list, r.term_options(1, "winter"))

    def test_music_groups_and_anomalies(self):
        first = list(r.term_options(1, "fall", key="voice"))
        self.assertEqual(len(first), 12)
        self.assertTrue(all(len(x["codes"]) == 14 for x in first))
        self.assertEqual(len({tuple(x["codes"]) for x in first}), 12)
        self.assertEqual(self.docs["strings"]["program_id"], self.docs["winds"]["program_id"])
        self.assertNotEqual(self.docs["strings"]["program_id"], self.docs["piano"]["program_id"])
        corrupted = deepcopy(self.docs["piano"])
        corrupted["terms"][0]["items"][0]["units"] += 1
        self.assertRaises(ValueError, checks.audit, corrupted)

    def test_lcal_and_unmapped(self):
        rules = r.policies()
        historical = {a["key"]: a for a in rules["historical"]}
        self.assertEqual(historical["rus"]["rules"]["year_4_one_of"], ["82-590", "82-580"])
        self.assertEqual(historical["ger"]["rules"]["season_without_year"]["82-425"], "fall")
        self.assertTrue(historical["fra"]["rules"]["foundation_rows_short_of_stated_count"])
        self.assertEqual(historical["jpn"]["rules"]["double_count_other_programs_max"], 4)
        self.assertEqual(rules["ba"]["other_programs_double_count_max"], 3)
        self.assertEqual(len(rules["matrix"]), 10)
        self.assertEqual(sum(e["track"] == "French and Francophone Studies" for e in rules["matrix"]), 0)
        self.assertFalse(rules["index_only"]["included_in_totals"])
        self.assertFalse(any("ams-major" in url for m, i, url in r.support()))
        self.assertEqual(len(rules["excluded_from_support"]), 5)

    def test_track_scope(self):
        table, = r.catalog_tables("neuro")
        self.assertEqual(table["table"], 11)
        self.assertEqual(table["rows"][1][3], ["03-362/762"])
        self.assertEqual(r.policies()["neuro"]["total_courses"], 5)
        self.assertTrue(r.policies()["neuro"]["tracks_optional"])
        self.assertRaises(ValueError, r.catalog_tables, "unlisted")
