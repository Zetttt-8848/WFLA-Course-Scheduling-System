from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from . import grid, records as r, rules, source


class MarshallTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.summary = r.verify()
        cls.paths = {p["id"]: p for p in r.load_paths()}

    def test_totals_and_directory(self):
        self.assertEqual(len(self.paths), 18)
        self.assertEqual(self.summary["support"], {"evidence": 17, "named_list": 13, "sample": 8,
                         "sample_with_year_code": 8, "sample_with_four_year_codes": 7})
        self.assertEqual(self.summary["samples"]["terms"], 132)
        self.assertEqual(self.summary["samples"]["single_or_explicit_choice"], 372)
        self.assertEqual(next(r.progress_rows())["coverage"], self.summary)
        self.assertNotIn("Business Administration (Cinematic Arts) (BS)", {v["name"] for v in r.programs()})
        self.assertEqual({p["scope"] for p in self.paths.values()}, {source.CURRENT, source.PRIOR, "archive_year_unconfirmed"})

    def test_two_cohorts(self):
        self.assertEqual(len(list(r.term_options(1, "fall", cohort=source.CURRENT))), 5)
        self.assertEqual(len(list(r.term_options(2, "fall", cohort=source.CURRENT))), 6)
        for p in self.paths.values():
            eligible = [(s["codes"], s["units"]) for t in p["terms"] for s in t["items"] if "BUAD 489" in s["codes"]]
            if p["scope"] != source.CURRENT:
                self.assertFalse(eligible)
            elif p["tag"] not in {"REFD", "BCA"}:
                self.assertEqual(eligible, [(["BUAD 489"], None)])
            else:
                self.assertEqual(len(eligible[0][0]), 2)
        self.assertIsNone(next(t["sum_including_optional"] for t in r.term_options(2, "spring")
                              if t["id"] == "marshall-1-1"))

    def test_transfer_and_waiver_variants(self):
        self.assertEqual([t["year"] for t in self.paths["marshall-3-1"]["terms"]], [3, 3, 4, 4])
        self.assertEqual([t["year"] for t in self.paths["marshall-9-1"]["terms"]], [2, 2, 3, 3, 4, 4])
        self.assertEqual(self.paths["marshall-14-2"]["variant"], "math_125_waived")
        self.assertEqual(self.paths["marshall-14-1"]["terms"][0]["items"][0]["codes"], ["MATH 125"])
        self.assertEqual(self.paths["marshall-14-2"]["terms"][0]["items"][0]["codes"], ["ECON 351x"])
        self.assertEqual(self.paths["marshall-18-1"]["scope"], "archive_year_unconfirmed")

    def test_global_business(self):
        p = self.paths["marshall-17-1"]
        self.assertEqual([t["campus"] for t in p["terms"]][::2], ["USC", "HKUST", "Bocconi", None])
        self.assertEqual(sum(t["printed_units"] for t in p["terms"]), 135)
        self.assertEqual(r.named_years(p), {1, 2, 3})
        self.assertIsNone(r.credit_sum(p["terms"][3]["items"]))
        self.assertEqual(p["terms"][6]["items"][0]["kind"], "slash_unresolved")
        self.assertNotIn(p["id"], {v["id"] for v in r.term_options(1, "fall")})

    def test_grid_and_credits(self):
        self.assertEqual(grid.cell("BUAD 310 or 312 (4)", 1, "BUAD")["codes"], ["BUAD 310", "BUAD 312"])
        self.assertEqual(grid.cell("RED 301/BUAD 489 (1)", 1, "REFD")["kind"], "slash_unresolved")
        self.assertEqual(grid.cell("Optional Free Elective (2-4)", 1, "BCA")["units"], [2, 4])
        self.assertEqual(grid.cell("WRIT 150* (4)", 1, "ACFN")["flags"], ["unresolved_star"])
        self.assertEqual(grid.cell("WRIT 150* (4)", 1, "BUAI")["flags"], ["fixed_semester"])
        p = self.paths["marshall-16-1"]
        self.assertEqual(p["year_totals"], [33, 31, 32, 32])
        self.assertEqual(r.credit_sum([v for t in p["terms"] for v in t["items"]]), [128, 128])

    def test_internship_ambiguity(self):
        problems = list(r.issues())
        self.assertEqual(len(problems), 2)
        self.assertEqual({v["id"] for v in problems}, {"marshall-5-1", "marshall-13-1"})
        for v in problems:
            self.assertEqual((v["column"], v["slot"], v["grid_semester"], v["advising"]["term"]), (3, 5, 1, 2))
            self.assertIsNone(v["resolution"])

    def test_elective_combinations(self):
        all_rules = list(rules.emphases())
        self.assertEqual(len(all_rules), 8)
        self.assertEqual(rules.ADVISORY["declaration"]["min_completed_college_units"], 32)
        for slug in ("real-estate-finance", "risk-management"):
            candidates = list(rules.emphasis_examples(slug))
            self.assertEqual(len(candidates), 224)
            self.assertEqual(len({tuple(sorted({**v["first"], **v["second"]}.items())) for v in candidates}), 224)
            for c in candidates:
                self.assertEqual(sum(c["first"].values()) + sum(c["second"].values()), 12)
                self.assertGreaterEqual(sum(c["first"].values()), 8 if slug == "real-estate-finance" else 4)
                self.assertFalse(c["first"].keys() & c["second"].keys())
        with self.assertRaises(ValueError):
            list(rules.emphasis_examples("finance"))

    def test_acfn_choices(self):
        rows = list(rules.acfn_examples())
        self.assertEqual(len(rows), 144)
        self.assertEqual(len(Counter(tuple(r["gateway"]) for r in rows)), 4)
        self.assertTrue(all(sum(v["accounting"].values()) == 12 and sum(v["finance"].values()) == 8 and
                            v["open"]["count_units"] == 4 for v in rows))
        self.assertTrue(any(v["accounting"].get("ACCT 499") == 2 for v in rows))
        self.assertFalse(any(v["accounting"].get("ACCT 499") == 1 for v in rows))

    def test_seal(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for path in r.RELEASE.iterdir():
                (folder / path.name).write_bytes(path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
            self.assertEqual(r.verify(folder), self.summary)
            with (folder / "paths.jsonl").open("ab") as handle:
                handle.write(b" ")
            with self.assertRaises(ValueError):
                r.verify(folder)


if __name__ == "__main__":
    unittest.main()
