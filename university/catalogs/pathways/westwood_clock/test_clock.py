from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from . import records as r, source, trial


def _independent(choices):
    """Minute-set oracle does not share interval tests or any metric accumulation with trial."""
    used = {day: set() for day in "MTWRF"}
    for item in choices:
        for slot in item["clocks"]:
            a, b = (int(s[:2])*60+int(s[-2:]) for s in [slot["start"], slot["end"]])
            for day in slot["days"]:
                block = set(range(a, b))
                if used[day] & block:
                    return None
                used[day].update(block)
    span = [max(s)-min(s)+1 if s else 0 for s in used.values()]
    gap = sum(span)-sum(len(s) for s in used.values())
    return max(span), gap, sum(len(s.difference(range(540, 1020))) for s in used.values())


class DepartmentClockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.published = r.verify()
        cls.cases = list(r.scenarios())
        cls.solutions = {s["id"]: s for s in r.solve()}

    def test_counts(self):
        d = self.published
        self.assertEqual(d["all"]["statuses"], {"timed": 266, "cancelled": 9, "variable": 21})
        self.assertEqual((d["template_columns"], d["templates"], d["program_ids"]), (13, 7, 5))
        self.assertEqual(len(self.cases), 8)
        self.assertEqual((d["combinations"], d["with_overlap"], d["without_observed_overlap"]), (88, 13, 75))
        self.assertEqual(d, next(r.progress_rows())["coverage"])
        self.assertEqual(sum(t["source_rows"] for t in d["by_term"].values()), 296)

    def test_parser(self):
        self.assertEqual(source.cell("Sec. 1 : 12:00 PM - 12:50 PM MWF , ignored")["start"], "12:00")
        self.assertEqual(source.cell("Sec. 2 : 4:00 PM - 4:50 PM R, ignored")["end"], "16:50")
        self.assertIsNone(source.cell("Cancelled")["section"])
        self.assertIsNone(source.cell("Sec. 1 : 12:00 AM - 12:00 AM VAR , ignored")["days"])
        with self.assertRaises(ValueError):
            source.cell("Sec. 1 : 12:00 PM - 12:00 PM MWF , ignored")
        with self.assertRaises(ValueError):
            source.cell("Sec. 1 : 10:00 AM - 11:00 AM VAR")

    def test_different_clocks_and_repetitions(self):
        opts = list(r.section_options())
        self.assertEqual((len(opts), sum(len(k["clocks"]) for k in opts)), (255, 257))
        self.assertEqual(sum(len(c["locators"]) for k in opts for c in k["clocks"]), 266)
        multi = [k for k in opts if len(k["clocks"]) > 1]
        self.assertEqual(len(multi), 2)
        self.assertEqual({s["course"] for s in multi}, {"MATH 31AL"})
        self.assertTrue(all(trial.evaluate([s])["observed_minutes"] == 200 for s in multi))
        sec, = [s for s in opts if (s["term"], s["course"], s["section"]) == ("2026-fall", "MATH 31A", "3")]
        self.assertEqual(len(sec["clocks"][0]["locators"]), 2)
        self.assertEqual(trial.evaluate([sec])["observed_minutes"], 150)

    def test_source_limits(self):
        for s in r.meetings():
            self.assertEqual(s["state"], "timed")
            self.assertTrue(s["source"].startswith("https://www.math.ucla.edu/ugrad/tentschedule-"))
            for key in ("component", "section_max", "seat_available", "room", "first", "last", "eligibility_verified"):
                self.assertIsNone(s[key])
            self.assertEqual(s["course"].startswith("COMPTNG "), s["label"].startswith("PIC "))
        self.assertEqual(len(list(trial.cs_options())), 8)
        for case in self.cases:
            self.assertIsNone(case["verified_link"])
            self.assertIsNone(case["complete_schedule"])
            for col in case["columns"]:
                self.assertTrue(case["term"].endswith(col["season"]))
            self.assertFalse(any(c["verified_link"] for layer in case["layers"] for c in layer))

    def test_all_choices_with_minute_oracle(self):
        for case in self.cases:
            expected = {}
            for combo in product(*case["layers"]):
                cost = _independent(combo)
                if cost is not None:
                    expected[tuple(c["section"] for c in combo)] = cost
            outcomes = trial.evaluate_all(case["layers"])
            self.assertEqual({tuple(row["sections"]): tuple(row[k] for k in trial.COSTS) for row in outcomes}, expected)
            retained = set()
            for key, (a, b, c) in expected.items():
                if not any(u <= a and v <= b and w <= c and u+v+w < a+b+c for u, v, w in expected.values()):
                    retained.add(key)
            self.assertEqual({tuple(row["sections"]) for row in self.solutions[case["id"]]["frontier"]}, retained)

    def test_two_clock_tradeoff(self):
        cs, = [v for v in self.solutions.values() if v["codes"] == ["COM SCI 31", "MATH 31A"]]
        self.assertEqual((cs["choices"], cs["overlap"], cs["nonoverlap"]), (32, 7, 25))
        self.assertEqual({tuple(row[k] for k in trial.COSTS) for row in cs["frontier"]},
                         {(230, 210, 0), (230, 90, 100)})
        self.assertEqual({row["observed_minutes"] for row in cs["frontier"]}, {480})
        self.assertIsNone(cs["catalog_weekly"]["outside_minutes"])
        self.assertEqual(cs["catalog_weekly"]["contact_minutes"], [600, 600])
        self.assertEqual(cs["catalog_weekly"]["units"], [8, 8])

    def test_other_edge_policy(self):
        case = next(c for c in self.cases if "COM SCI 31" in c["codes"])
        result = trial.solve(case["layers"], [0, 1440])
        self.assertEqual(result["bounds"]["edge_minutes"], [0, 0])
        self.assertEqual({row["weekly_gap"] for row in result["frontier"]}, {90})
        with self.assertRaises(ValueError):
            trial.solve(case["layers"], [1080, 720])
        with self.assertRaises(ValueError):
            trial.solve([case["layers"][0], case["layers"][0]])

    def test_frozen_inputs(self):
        with TemporaryDirectory() as d:
            folder = Path(d)
            for p in r.RELEASE.iterdir():
                (folder / p.name).write_bytes(p.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
            self.assertEqual(r.verify(folder), self.published)
            with (folder / "comparisons.jsonl").open("ab") as f:
                f.write(b" ")
            with self.assertRaises(ValueError):
                r.verify(folder)


if __name__ == "__main__":
    unittest.main()
