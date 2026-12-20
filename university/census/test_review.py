"""Scope checks for reviewed values, distinct from replayed primary documents."""
import unittest

from . import populations, review
from .source import read


class TestPublicReview(unittest.TestCase):
    def setUp(self):
        self.reports = read("review.json")

    def test_preserve_official_discrepancy(self):
        self.assertEqual(review.verify(self.reports), 43)
        bc = next(r for r in self.reports if r["school_id"] == "bc.edu")
        bc["panels"][0]["rows"]["Law"][1] -= 43
        with self.assertRaises(ValueError):
            review.verify(self.reports)

    def test_fte_and_headcount(self):
        parts = {r["panel"]: r for r in populations.reviewed_rows()
                 if r["school_id"] == "unc.edu" and r["unit"] == "Total" and r["field"] == "total"}
        self.assertEqual((parts["FTE"]["metric"], parts["FTE"]["value"]), ("FTE", 21443))
        self.assertEqual((parts["HC"]["metric"], parts["HC"]["value"]), ("人", 22007))
        self.assertEqual(parts["HC"]["status"], "校表核读，原件未锁定")

    def test_mistaken_lock_or_revised_year(self):
        first = self.reports[0]
        first["raw_sha256"] = "f"*64
        with self.assertRaises(ValueError):
            review.verify(self.reports)
        first["raw_sha256"] = None
        first["fall_year"] += 1
        with self.assertRaises(ValueError):
            review.verify(self.reports)

    def test_missing_demand_is_unknown(self):
        items = list(populations.observations())
        schools = {s["school_id"] for s in read("crosswalk.json")}
        self.assertEqual({r["school_id"] for r in items if r["group"] == "enrollment"}, schools)
        self.assertTrue(all(r[-4:] == ["未知"]*4 for r in populations.coverage(items)))
        self.assertTrue(all(len(set(o["coverage"]) & {"N", "K"}) == 0 and
                            o["status"] == "reference_only" for o in review.progress_rows()))
