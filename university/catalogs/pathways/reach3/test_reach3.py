from unittest import TestCase

from ...model import read_json
from . import coverage as c


class ReachThree(TestCase):
    def test_snapshot(self):
        cur = c.verify()
        old = read_json(c.baseline.SNAPSHOT)
        self.assertEqual([cur["summary"][m]["program_ids"] for m in c.METRICS], [3071, 2016, 984, 667, 365])
        delta = {a["school_id"] for a, b in zip(cur["schools"], old["schools"], strict=True) if a != b}
        self.assertEqual(delta, {"ucla.edu", "usc.edu", "vanderbilt.edu"})
        self.assertEqual(len(list(c.progress_rows())), 41)
        self.assertEqual(next(c.progress_rows())["artifact_path"], "university/catalogs/pathways/reach3/coverage.json")

    def test_no_pooled_charts(self):
        name = "Artificial Intelligence (BS)"
        def get(metric):
            return next(r for r in c.query("usc.edu", metric=metric) if r["name"] == name)
        self.assertTrue(get(c.YEAR)["sources"])
        self.assertEqual(get(c.FOUR)["sources"], [])
        self.assertIsNone(get(c.NAMED)["sources"])
        self.assertTrue(any(r["sources"] for r in c.query("ucla.edu", title="Geology", metric=c.FOUR)))
        self.assertFalse(any(r["sources"] for r in c.query("vanderbilt.edu", title="English", metric=c.NAMED)))

    def test_source_delta(self):
        for s in ("ucla.edu", "usc.edu", "vanderbilt.edu"):
            before = c.baseline.provenance()[s]["supplements"]
            after = c.provenance()[s]["supplements"]
            self.assertEqual(before, after[:-1])
            self.assertNotEqual(before, after)
        with self.assertRaises(ValueError):
            list(c.query("vanderbilt.edu", metric="bad"))
