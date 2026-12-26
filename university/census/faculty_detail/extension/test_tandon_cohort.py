from collections import Counter
from unittest import TestCase

from ..common import digest
from . import tandon_cohort as m


class TandonCohortTest(TestCase):
    def test_year_two_scope(self):
        rows = list(m.second_year_rows())
        self.assertEqual(len(rows), 30)
        self.assertEqual(len(list(m.progress_rows())), 5)
        self.assertEqual([r["headcount"] for r in rows if r["program_label"] == "BS Electrical Engineering"],
                         [16, 7, 20, 19, 19])
        self.assertTrue(all(r["second_fall_by_definition"] == r["entering_fall"]+1 and r["includes_summer_firsts"]
                            and r["transfers"] is r["requests"] is None for r in rows))

    def test_unchanged_denominators(self):
        rows = list(m.matched_census_rows())
        self.assertEqual(Counter(r["match"] for r in rows), {"exact_label": 20, "truncated_label": 5, "no_census_term": 5})
        self.assertEqual([(r["headcount"], r["program_census"]) for r in rows if r["entering_fall"] == 2022],
                         [(54, 251), (25, 179), (39, 224), (16, None), (19, 112), (78, 392)])
        self.assertTrue(all((r["program_census"] is None) == (r["census_url"] is None) for r in rows))

    def test_reject_recast_cohorts(self):
        for key in ("summer", "order", "transfer"):
            data = m.read(m.FILE)
            f = data["facts"]
            if key == "summer":
                f["includes_summer_firsts"] = False
            elif key == "order":
                f["program_headcounts_at_second_year"]["BS Electrical Engineering"] = [16, 20, 19, 19, 7]
            else:
                f["transfers"] = 0
            data["sources"]["dashboard"]["selected_sha256"] = digest(f)
            with self.assertRaises(ValueError):
                m.validate(data)
