"""Offline unit checks on the relocation evidence."""

from collections import Counter
from copy import deepcopy
from itertools import combinations
from unittest import TestCase

from .extract import cmu, davis, minute, project, verify
from .report import markdown
from .review import HERE, build, load, progress_rows, summarize


class RelocationChecks(TestCase):
    def test_totals(self):
        report = build()
        a, b, c = report["rows"]
        self.assertEqual((a["moves"], a["source_rooms"], a["destination_rooms"]), (10, 4, 7))
        self.assertEqual((a["minutes"], a["peak_minutes"], a["peak_concurrent"]), (1045, 50, 4))
        self.assertEqual((b["minutes"], b["moves"], c["minutes"], c["moves"]), (410, 4, 290, 4))
        self.assertEqual(a["level_counts"], {"L": 6, "U": 4})
        self.assertEqual(b["level_counts"], {"M": 2, "S": 2})
        self.assertEqual(c["level_counts"], {"S": 4})
        self.assertEqual([r["lead_from_bulletin_minutes"] for r in report["rows"]], [-130, 1176, 1140])
        self.assertEqual([r["min_turnover_minutes"] for r in report["rows"]], [5, None, 10])
        self.assertEqual([r["turnover_sensitivity"]["10"] for r in report["rows"]], [1, 0, 0])
        self.assertEqual(markdown(report), (HERE / "README.md").read_text("utf8"))

    def test_sweep_against_direct_minute_counting(self):
        spans = [(i, j) for i in range(4) for j in range(i + 1, 6)]
        for (a, b), (c, d) in combinations(spans, 2):
            rows = [("c1", a, b, "x", "p", "L"), ("c2", c, d, "z", "q", "L")]
            calculated = project(rows, "2008-06-23T00:00", "2008-06-23")
            brute = Counter(str(int(a <= t < b) + int(c <= t < d)) for t in range(min(a, c), max(b, d)))
            self.assertEqual(calculated["concurrent_by_minute"], brute)

    def test_overlap_detection(self):
        rows = [("c1", 5, 10, "x", "p", "U"), ("c2", 9, 15, "z", "p", "L")]
        with self.assertRaises(ValueError):
            project(rows, "2008-06-23T00:00", "2008-06-23")
        rows[1] = ("c2", 10, 15, "z", "p", "L")
        self.assertEqual(project(rows, "2008-06-23T00:00", "2008-06-23")["gaps_minutes"], {"0": 1})
        rows[1] = ("c2", 10, 15, "z", "x", "L")
        with self.assertRaises(ValueError):
            project(rows, "2008-06-23T00:00", "2008-06-23")

    def test_code_boundaries(self):
        html = ("<p>Baker Hall 136A</p><tr><td>01599/01600 from 9 - 10:20 AM</td>"
                "<td>AA 1</td></tr><tr><td>01600 from 12 noon - 1 PM</td><td>BB 2</td></tr>")
        rows, exclusions = cmu(html)
        self.assertEqual([r[-1] for r in rows], ["M"])
        self.assertEqual(exclusions["graduate_only_move"], 1)
        self.assertEqual(minute("12", "pm"), 720)
        self.assertEqual(minute("12:10", "am"), 10)
        sample = ("<h3>12:10 p.m. relocation</h3><p>Courses in Chem 1</p>"
                  "<li>ABC 099, 10 a.m. to 11 a.m., to 2 Hall</li>"
                  "<li>ABC 100, 11 a.m. to 12 p.m., to Hall 2</li>")
        rows, _ = davis(sample)
        self.assertEqual([(r[4], r[5]) for r in rows], [("Hall 2", "L"), ("Hall 2", "U")])
        with self.assertRaises(ValueError):
            davis(sample.replace("100", "200"))

    def test_changed_records_rejected(self):
        part = load()["days"]["davis_0623"]
        for key, value in [("moves", 9), ("gaps_minutes", {"-1": 3}), ("labels", {"S": 10}),
                           ("concurrent_by_minute", {"1": 25}), ("url", "https://ucdavis.edu.invalid/")]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                summarize({**deepcopy(part), key: value})
        with self.assertRaises(ValueError):
            verify({key: b"<p>Unrelated page</p>" for key in load()["days"]})

    def test_no_person_counts(self):
        rows = list(progress_rows())
        self.assertEqual({r["school_id"] for r in rows}, {"cmu.edu", "ucdavis.edu"})
        self.assertEqual(sum(len(r["coverage"]["days"]) for r in rows), 3)
        for row in rows:
            self.assertEqual(row["status"], "reference_only")
            for k in ("N", "K", "affected", "recovered", "newly_unserved", "pass_95", "runtime_s"):
                self.assertIsNone(row[k])
