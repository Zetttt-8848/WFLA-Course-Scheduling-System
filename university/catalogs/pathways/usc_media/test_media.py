import unittest

from . import records, rules


class MediaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plans = {p["key"]: p for p in records.load_paths()}
        cls.checks = {p["id"].removeprefix("usc-media-"): p for p in records.audits()}

    def test_release(self):
        s = records.verify()
        self.assertEqual((13, 12, 16), (s["advising_links"], s["linked_pdfs"], s["distinct_pdfs"]))
        self.assertEqual((112, 507, 456, 235), (s["positions"], s["slots_including_blank"],
                                              s["units_present"], s["mentions_checked"]))
        self.assertEqual((5, 4, 3), tuple(s["linked_ids"][k] for k in
                                          ("sample", "sample_with_year_code", "sample_with_four_year_codes")))
        self.assertEqual(5, len(list(records.programs())))

    def test_edition_orientation(self):
        old = self.plans["comm15"]
        self.assertEqual(["fall_2015_or_spring_2016", "fall_2016"], old["menu_cohorts"])
        self.assertTrue(all(i["units"] is None for t in old["terms"] for i in t["items"]))
        self.assertEqual(["fall_2025"], self.plans["comm"]["menu_cohorts"])
        self.assertEqual("fall_2021_or_later", self.plans["comm"]["printed_cohort"])
        self.assertEqual([3, 3, 4, 4], [t["year"] for t in self.plans["jour2"]["terms"]])

    def test_historical_two_year_production(self):
        self.assertTrue(all(t["year"] is None and t["season"] is None for t in self.plans["ba"]["terms"]))
        self.assertEqual([64, 64], self.checks["ba"]["units_from_printed_totals"])
        self.assertEqual(44, self.plans["ba"]["policy"]["major_total"])
        self.assertEqual([128, 128], self.checks["bfa"]["units_from_printed_totals"])
        self.assertTrue(all(t["season"] is None for t in self.plans["bfa"]["terms"]))
        self.assertEqual(6, self.plans["ba"]["terms"][1]["items"][0]["units"][0])

    def test_journalism(self):
        for key in ("jour26", "jour2"):
            self.assertTrue(self.checks[key]["practicum_pairwise_cover"])
            self.assertFalse(self.checks[key]["practicum_each_with_both_coreqs"])
        self.assertEqual("check_timing", self.checks["jour2"]["timing"][-1]["status"])
        self.assertEqual("disjoint", self.checks["jour26"]["unit_checks"][4])
        self.assertEqual([18, 18], self.plans["jour26"]["terms"][4]["slot_unit_bounds"])
        self.assertEqual([16, 16], self.plans["jour26"]["terms"][4]["printed_units"])
        self.assertEqual("overlap_only", self.checks["jour2"]["unit_checks"][2])
        self.assertEqual(6, self.plans["jour26"]["terms"][5]["items"][0]["units_by_code"]["JOUR 402"])
        self.assertEqual(2, self.plans["jour2"]["policy"]["description_reporting_menu"]["coded"]["JOUR 320"])

    def test_pra_update(self):
        old = self.plans["pra"]["policy"]
        changed = self.plans["pra26"]["policy"]
        self.assertEqual((20, 16), (old["upper_pr_or_jour_units"], changed["upper_pr_or_jour_units"]))
        self.assertEqual((["PR 351B", "PR 427"], ["PR 427"]), (old["before"]["PR 450"], changed["before"]["PR 450"]))
        self.assertEqual(["PR 351B"], [r["needed"] for r in self.checks["pra"]["timing"] if r["status"] != "present"])
        self.assertTrue(all(r["status"] == "present" for r in self.checks["pra26"]["timing"]))

    def test_joint_assignments(self):
        self.assertEqual(768, len(list(rules.variants(self.plans["comm"]))))
        self.assertEqual(768, self.checks["comm"]["shared_choice_different_term_multisets"])
        self.assertEqual(384, self.checks["comm2"]["shared_choice_different_term_multisets"])
        options = [r for r in records.term_options(3, "fall") if r["id"] == "usc-media-comm2"]
        self.assertEqual(48, len(options))
        self.assertFalse(any("COMM 200" in r["codes"] and "COMM 313" in r["codes"] for r in options))
        self.assertFalse(any(r["id"] == "usc-media-ba" for r in records.term_options(1, "spring", latest=False)))


if __name__ == "__main__":
    unittest.main()
