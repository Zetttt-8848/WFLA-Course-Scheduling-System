"""School role examples cannot supply personnel, hours or an acceptance rate."""

from copy import deepcopy
import json
import unittest

from .registry import CENSUS, build
from .teaching import FILE, check, markdown, progress_rows


class TeachingInputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inventory = build()
        cls.raw = json.loads((CENSUS / "institutions.json").read_text("utf8"))
        cls.notes = json.loads(FILE.read_text("utf8"))

    def test_all_units_balance_without_grants(self):
        report = check(self.inventory, self.raw, self.notes)
        self.assertEqual(FILE.with_name("TEACHING.md").read_text("utf8"), markdown(report))
        self.assertEqual(sum(report["counts"]["topic_counts"].values()), 41)
        self.assertEqual(report["counts"]["reported_teaching_assistants"], 38)
        missing = set()
        for r in report["rows"]:
            self.assertEqual(r["instructional_total"], r["instructional_full_time"] + r["instructional_part_time"])
            self.assertGreater(r["instructional_total"], r["instructional_fte"])
            if r["teaching_assistants"] is None:
                missing.add(r["school_id"])
            self.assertIsNone(r["verified_ug_instructors"])
            self.assertIsNone(r["verified_ug_hours"])
        self.assertEqual(missing, {"upenn.edu", "cmu.edu", "emory.edu"})

    def test_rejects_forged_grants_bad_scopes_and_changed_headcounts(self):
        for changes in ({"verified_ug_hours": 120}, {"scope": ""}, {"url": self.notes["bu.edu"]["url"]}):
            sample = deepcopy(self.notes)
            sample["mit.edu"].update(changes)
            with self.assertRaises(ValueError):
                check(self.inventory, self.raw, sample)
        census = deepcopy(self.raw)
        census[0]["instructional_full_time"] += 1
        with self.assertRaises(ValueError):
            check(self.inventory, census, self.notes)

    def test_no_acceptance_in_progress(self):
        rows = list(progress_rows())
        self.assertEqual({r["school_id"] for r in rows}, set(self.notes))
        for r in rows:
            self.assertEqual((r["status"], r["evidence_type"]), ("reference_only", "real_partial"))
            self.assertEqual(r["term"], "review-2026-12-27")
            self.assertTrue(all(r[k] is None for k in ("N", "K", "pass_95", "hard_violations")))


if __name__ == "__main__":
    unittest.main()
