from unittest import TestCase

from . import records as c, rules


class Engineering(TestCase):
    def test_coverage(self):
        data = c.verify()
        self.assertEqual(data, next(c.progress_rows())["coverage"])
        self.assertEqual((data["engineering_ids"], data["sheets"], data["paths"]), (18, 21, 23))
        self.assertEqual(sum(len(p["terms"]) for p in c.load_paths()), 184)
        self.assertTrue(all(p["identity"] == "College of Engineering" for p in c.programs()))

    def test_ordinal_only(self):
        all_paths = list(c.term_options(1, include_review=True))
        self.assertEqual(len(all_paths), 23)
        self.assertEqual(len(list(c.term_options(1))), 12)
        self.assertTrue(all(t["year"] is t["season"] is None for t in all_paths))
        with self.assertRaises(ValueError):
            list(c.term_options(False))
        with self.assertRaises(ValueError):
            list(c.term_options(9))

    def test_unsupported_course_position(self):
        aero = next(t for t in c.term_options(1) if t["sheet"] == 0)
        math = next(i for i in aero["items"] if i["line"] == 4)
        self.assertEqual(math["labels"], [])
        chem = next(i for i in aero["items"] if i["line"] == 7)
        self.assertEqual(chem["options"][1], ["CHEM 210", "CHEM 211"])
        self.assertEqual(len(chem["options"][0]), 3)
        p = next(v for v in c.load_paths() if v["sheet"] == 13)
        self.assertEqual(p["unplaced_columns"], [23, 24, 26, 27])

    def test_non_additive_and_revision(self):
        paths = c.load_paths()
        climate = [p for p in paths if p["sheet"] == 7]
        self.assertEqual(len(climate), 2)
        self.assertEqual(climate[0]["program_id"], climate[1]["program_id"])
        self.assertEqual([p["terms"][7]["credits"] for p in climate], [15, 17])
        self.assertFalse(any(r["labels"] == ["CLIMATE 473"] for r in climate[0]["rows"]))
        ds = [p for p in paths if p["name"] == "Data Science"]
        self.assertEqual([p["credit_check"]["printed_sum"] for p in ds], [[131, 132], [128, 128]])
        self.assertEqual(rules.by_sheet()[11]["major_excluding_prerequisites"], 46)
        self.assertEqual(rules.by_sheet()[21]["major_excluding_prerequisites"], 42)
        self.assertEqual(next(p for p in paths if p["sheet"] == 12)["credit_check"]["row_mismatch"], [4])

    def test_prerequisites(self):
        cee = list(rules.cee())
        self.assertEqual(len(cee), 107)
        self.assertEqual(sum(r["subject"] == "CEE 428" for r in cee), 3)
        self.assertTrue(all("prior_or_concurrent" in r["flags"] for r in cee if r["subject"] == "ENGR 101"))
        self.assertEqual(next(r["all_groups"] for r in cee if r["subject"] == "CEE 428"),
                         [[["CEE 325"]], [["CEE 345"], ["CEE 366"]]])
        self.assertTrue(all(r["terms"] == ["winter"] for r in cee if r["subject"] == "CEE 402"))
        self.assertEqual(next(r["all_groups"] for r in cee if r["subject"] == "EARTH 451"),
                         [[["@permission"]]])
