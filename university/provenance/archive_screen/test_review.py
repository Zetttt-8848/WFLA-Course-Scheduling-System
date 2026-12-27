"""Validate the cohort, cautious attribution and numerical case audits."""

from itertools import combinations
from math import comb
from unittest import TestCase

from ...baseline.replay import population
from .review import HERE, NONE, build, group_lower_bounds, load, overlap, progress_rows, screen
from .report import markdown


class ArchiveTests(TestCase):
    def test_batches(self):
        x = build()
        self.assertEqual(x["school_count"], len(population()))
        self.assertEqual((len(x["sources"]), len(x["observations"])), (20, 14))
        self.assertEqual(sum(r["retained_links"] or 0 for r in x["rows"]), 425)
        self.assertEqual(sum(bool(r["queries"]) for r in x["rows"]), len(population()) - 1)
        self.assertEqual(sum(bool(r["cases"]) for r in x["rows"]), 7)
        for row in x["rows"]:
            if row["school_id"] == "cornell.edu":
                self.assertEqual(row["queries"], [])
                self.assertIsNone(row["retained_links"])
                self.assertTrue(row["public_graph_reviewed"])
            else:
                self.assertEqual(len(row["queries"]), 3)
                self.assertIn(row["name"].replace(" - ", ", "), row["queries"][0])
                self.assertIn("site:" + row["school_id"], row["queries"][2])
                self.assertFalse(row["public_graph_reviewed"])
            self.assertFalse(row["full_request_archive_verified"])

    def test_attribution(self):
        d, log, _ = load()
        for k in ("completion", "simulated", "carta", "oulad", "auction", "ox"):
            self.assertIsNone(d["cases"][k]["school_id"])
        d["cases"]["carta"]["school_id"] = "stanford.edu"
        with self.assertRaisesRegex(ValueError, "Do not attribute"):
            screen(d, log, population())
        del log["retained_links_per_batch"]["umich.edu"]
        with self.assertRaisesRegex(ValueError, "Cohort"):
            screen(d, log, population())

    def test_harvard(self):
        d = build()["derived"]["harvard_course_comparison"]
        self.assertEqual(d["raw_2014"], dict(union=4688, only_one=1922, shared=2766))
        self.assertEqual(d["clean_2014"], dict(union=2656, only_one=1045, shared=1611))
        with self.assertRaises(ValueError):
            overlap(dict(earlier=3, later=1, both=2, earlier_only=1, later_only=0))

    def test_cohort_bound(self):
        for n in range(1, 11):
            for m in range(1, n+1):
                sizes = []
                for separators in combinations(range(1, n), m-1):
                    endpoints = (0, *separators, n)
                    sizes.append([endpoints[i+1] - endpoints[i] for i in range(m)])
                result = group_lower_bounds(n, m)
                self.assertEqual(result["minimum_largest_group"], min(map(max, sizes)))
                self.assertEqual(result["minimum_group_pairs"], min(sum(comb(p, 2) for p in g) for g in sizes))
        with self.assertRaises(ValueError):
            group_lower_bounds(5, 6)

    def test_cases(self):
        x = build()
        self.assertEqual(x["derived"]["michigan_possible_student_pairs"], 1667617876)
        self.assertEqual(x["derived"]["berkeley_course_ids_removed"], 3648)
        self.assertEqual(x["derived"]["uci_ease_conditional"],
                         dict(minimum_largest_group=25, minimum_group_pairs=4512, sample_share_tenths=428))
        self.assertEqual(x["observations"]["ease"]["values"]["printed_share_tenths"], 427)

    def test_report_and_progress(self):
        x = build()
        text = markdown(x)
        self.assertEqual(text, (HERE / "README.md").read_text("utf8"))
        for source in x["sources"].values():
            self.assertIn(source["url"], text)
        progress = list(progress_rows())
        self.assertEqual({r["school_id"] for r in progress}, {s["domain"] for s in population()})
        for row in [x, *progress, *x["rows"]]:
            self.assertEqual(row["status"], "reference_only")
            self.assertEqual(row["evidence_type"], "real_partial")
            self.assertFalse(row.get("holdout_eligible", False))
            for k in NONE:
                self.assertIsNone(row[k])
