from unittest import TestCase

from . import records as c


class Virginia(TestCase):
    def test_snapshot(self):
        data = c.verify()
        self.assertEqual((data["directory"], data["program_ids"], data["credit_ids"], data["named_ids"]),
                         (87, 64, 43, 54))
        self.assertEqual((data["sample_ids"], data["coded_ids"], data["four_year_ids"]), (13, 11, 8))
        self.assertEqual(next(c.progress_rows())["coverage"], data)
        self.assertEqual(c.profiles.labels("JTERM 2025 OR 3010 PHYS 3000-level DS 2026"), ["DS 2026"])

    def test_double_standards(self):
        groups = c.read_json(c.RELEASE / "rules.json")
        self.assertNotEqual(groups["human_biology"]["year3"]["table"], groups["human_biology"]["year3"]["prose"])
        self.assertEqual(len(groups["physics_bs"]["relations"]), 18)
        options = list(c.term_options(4, "spring"))
        checked = list(c.term_options(4, "spring", include_review=True))
        self.assertEqual(len(checked), len(options) + 1)
        self.assertEqual(sum(i.get("check_code_vs_title", False) for p in checked for i in p["items"]), 2)
        self.assertFalse(any(r["name"] == "Human Biology" for r in checked))
        with self.assertRaises(ValueError):
            list(c.term_options(True, "fall"))

    def test_ds_major_years(self):
        bs = next(p for p in c.load_paths() if p["ref"] == "p26b")
        self.assertEqual(c.years(bs), {2, 3, 4})
        self.assertFalse(list(c.term_options(1, "fall", program_id=bs["program_id"])))
        term, = c.term_options(2, "fall", program_id=bs["program_id"])
        self.assertEqual(term["items"][-1]["labels"], ["MATH 1210", "MATH 1310", "APMA 1090"])
        groups = c.read_json(c.RELEASE / "rules.json")["ds"]
        self.assertEqual([len(r["choices"]) for r in groups["core"]], [9, 6, 4, 4])
        self.assertFalse(groups["cross_concentration_reuse"])
        self.assertTrue(groups["collaborative"]["Global Public Health"]["instructor_permission"])

    def test_chart_separation(self):
        paths = {p["ref"]: p for p in c.load_paths()}
        self.assertEqual(c.years(paths["p13c"]), {1, 2})
        self.assertEqual(c.years(paths["p11b"]), {1, 2, 3, 4})
        self.assertEqual([t["credit_range"][0] for t in paths["p11b"]["terms"]],
                         [14, 15, 16, 15, 15, 15, 15, 15])
        self.assertEqual(paths["p13c"]["declaration_from"], "2026-08-01")
        self.assertEqual(paths["p13c"]["terms"][0]["items"][0]["credits"], 3)
        self.assertEqual(paths["p11b"]["terms"][1]["items"][2]["credits"], 4)

    def test_annual_bundles(self):
        paths = {p["ref"]: p for p in c.load_paths()}
        course = paths["p18b"]["terms"][0]["items"][1]
        self.assertEqual(course["groups"][0], ["CHEM 1410", "CHEM 1411", "CHEM 1420", "CHEM 1421"])
        self.assertEqual(course["credits_in_print_order"], [[8, 8], [11, 11]])
        self.assertTrue(paths["p18b"]["terms"][3]["items"][1]["acs_only"])
        self.assertEqual(c.years(paths["p18a"]), {1, 2, 3})
        self.assertEqual(len(paths["p36a"]["terms"][1]["items"][3]["groups"]), 4)
        self.assertFalse(any(p["basis"] == "annual" for p in c.term_options(2, "spring")))

    def test_ordinal(self):
        paths = [p for p in c.load_paths() if p["scope"] == "ordinal"]
        self.assertEqual([len(p["terms"]) for p in paths], [8, 9, 8, 9, 8, 9, 10])
        self.assertFalse(any(c.years(p) for p in paths))
        self.assertTrue(paths[1]["terms"][6]["summer_or_j_term"])
        paths[0]["terms"][0]["year"] = 1
        with self.assertRaises(ValueError):
            c.validate_path(paths[0])
