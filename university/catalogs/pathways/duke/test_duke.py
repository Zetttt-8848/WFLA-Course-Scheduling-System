from unittest import TestCase

from . import records
from .plans import slot


class Duke(TestCase):
    def test_linkage(self):
        stats = records.verify()
        self.assertEqual([stats[k] for k in ("directory", "program_ids", "named_ids", "four_year_ids")],
                         [56, 56, 46, 6])
        self.assertEqual(next(records.progress_rows())["coverage"], stats)

    def test_edition_boundaries(self):
        profiles = {p["name"]: p["variants"] for p in records.programs()}
        self.assertEqual([v["course_count"] for v in profiles["Psychology"]], [11, 16, 11, 16, 11, 17])
        self.assertEqual(profiles["Psychology"][-1]["note"], "opt_out_to_16")
        self.assertEqual(len(profiles["Statistical Science"]), 4)
        self.assertEqual(profiles["Environmental Sciences"][0]["course_count"], [17, 18])
        self.assertEqual(profiles["Environmental Sciences & Policy"][0]["course_count"], [14, 15])
        self.assertFalse(any(records.listed(v) for v in profiles["Biomedical Engineering"]))

    def test_class_conflict_and_abroad(self):
        year_one = list(records.term_options(1, "fall"))
        self.assertEqual(len(year_one), 6)
        self.assertFalse(any(row.get("partner") or row.get("calendar_conflict") for row in year_one))
        env, = [row for row in records.term_options(4, "spring", include_conflict=True)
                if row.get("calendar_conflict")]
        self.assertEqual((env["calendar_year"], env["class_of"]), (2028, 2029))
        frag, = [row for row in records.term_options(3, "fall", include_fragment=True)
                 if row["scope"] == "partial"]
        self.assertEqual(len(frag["items"]), 4)
        self.assertTrue(all("abroad" in i["roles"] for i in frag["items"]))
        self.assertRaises(ValueError, list, records.term_options(5, "fall"))

    def test_joint_tracks(self):
        samples = [r for r in records.term_options(1, "fall", include_joint=True)
                   if r.get("partner") == "Computer Science"]
        self.assertEqual({(r["partner_degree"], r["matriculation"]) for r in samples},
                         {(d, cohort) for d in ("BA", "BS") for cohort in ("2018-2020", "2021")})
        self.assertEqual(slot("One of CS 310, 316, 356, 351, or 350", 1)["labels"][-1], "CS 350")
        self.assertEqual(slot("LINGUIST/PSY 207", 1)["labels"], ["LINGUIST/PSY 207"])

    def test_partial_requirements(self):
        rules = records.read_json(records.RELEASE / "rules.json")
        self.assertEqual(rules["cee_bme"]["prior_or_concurrent"]["CEE 301L"], [["EGR 244L"], ["MATH 353"]])
        self.assertIn("CEE 462L", rules["cee_bme"]["blank_prerequisite"])
        self.assertEqual(rules["economics"]["required_complete_before"], "senior")
        self.assertIn(["105L", "106L"], rules["mathematics"]["calculus_1"])
