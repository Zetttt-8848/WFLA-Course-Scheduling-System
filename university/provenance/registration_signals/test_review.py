"""Exercise the evidence review without network access or a student roster."""

from copy import deepcopy
import json
from unittest import TestCase

from ...baseline.replay import population
from .. import atlas
from .report import markdown
from .review import HERE, build, inspect_sources, progress_rows


class TestReview(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.notes = json.loads((HERE / "sources.json").read_text("utf8"))
        cls.review = build()

    def test_population_and_methods(self):
        rows = self.review["rows"]
        self.assertEqual([r["school_id"] for r in rows], [s["domain"] for s in population()])
        self.assertEqual(self.review["methods"], {"indexed_excerpt": 2, "official_pdf": 2, "official_page": 37})
        self.assertEqual({r["school_id"] for r in rows if r["method"] == "indexed_excerpt"},
                         {"dartmouth.edu", "unc.edu"})
        self.assertEqual(len(rows), sum(self.review["stages"].values()))
        self.assertEqual(len(rows), len({x["source_id"] for x in rows}))

    def test_no_inferred_outcomes(self):
        self.assertEqual(self.review["outcome_sources"], 2)
        self.assertEqual({k: r["terms"] for k, r in self.notes.items() if r["stage"].startswith("reported_")},
                         {"mit.edu": ["2014-fall"], "berkeley.edu": ["2024-fall", "2025-spring"]})
        self.assertEqual(self.notes["rice.edu"]["terms"], ["2027-spring"])
        self.assertEqual(self.notes["rice.edu"]["stage"], "batch_allocation")
        self.assertIsNone(self.notes["uci.edu"]["terms"])
        self.assertIsNone(self.notes["usc.edu"]["terms"])

    def test_prior_links_are_counted_once(self):
        prior = {r["url"] for r in atlas.build()["sources"]}
        current = {r["url"] for r in self.notes.values()}
        overlap = {r["school_id"]: r["url"] for r in self.review["rows"] if r["also_in_atlas"]}
        self.assertEqual(set(overlap), {"rice.edu", "jhu.edu", "nd.edu", "ufl.edu"})
        self.assertEqual(set(overlap.values()), current & prior)
        self.assertEqual(self.review["atlas_overlap"], len(current & prior))
        self.assertEqual(self.review["distinct_urls_with_atlas"], len(prior | current))

    def test_fail_closed(self):
        for field, value in [
            ("url", "https://news.mit.edu.example.org/story"), ("method", "indexed_excerpt"),
            ("terms", None), ("terms", ["2014-fall", "2014-fall"]), ("dated", "2030-03-01"),
            ("checked", "2014-12-17"), ("evidence", "Full campus coverage"), ("stage", "verified"),
            ("locator", "line\nbreak"), ("scope", ""), ("pass_95", True),
        ]:
            data = deepcopy(self.notes)
            data["mit.edu"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                inspect_sources(data)
        data = deepcopy(self.notes)
        del data["mit.edu"]
        with self.assertRaises(ValueError):
            inspect_sources(data)

    def test_progress_keeps_outcomes_empty(self):
        ledger = list(progress_rows())
        self.assertEqual([r["school_id"] for r in ledger], [s["domain"] for s in population()])
        for r in ledger:
            self.assertEqual(r["status"], "reference_only")
            self.assertEqual(r["evidence_type"], "real_partial")
            self.assertEqual(r["term"], "review-" + self.review["checked"])
            self.assertEqual(r["coverage"]["terms"], self.notes[r["school_id"]]["terms"])
            for key in ("N", "K", "pass_95", "hard_violations", "runtime_s", "student_load_p95",
                        "instructor_load_p95", "affected", "recovered", "newly_unserved"):
                self.assertIsNone(r[key])

    def test_frozen_table(self):
        table = markdown(self.review)
        self.assertEqual(table, (HERE / "README.md").read_text("utf8"))
        lines = [s for s in table.splitlines() if s.startswith("| [")]
        self.assertEqual(len(lines), len(self.notes))
        self.assertTrue(all(line.count("|") == 5 for line in lines))
        for item in self.notes.values():
            self.assertTrue(any(item["url"] in line and item["missing"] in line for line in lines))
