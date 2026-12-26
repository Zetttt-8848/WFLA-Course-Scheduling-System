from unittest import TestCase

from ...model import read_json
from . import coverage as c


class ReachFour(TestCase):
    def test_snapshot(self):
        latest = c.verify()
        old = read_json(c.baseline.SNAPSHOT)
        self.assertEqual([latest["summary"][m]["program_ids"] for m in c.METRICS], [3189, 2116, 1003, 684, 379])
        changed = {n["school_id"] for n, o in zip(latest["schools"], old["schools"], strict=True) if n != o}
        self.assertEqual(changed, {"duke.edu", "virginia.edu"})
        self.assertEqual(len(list(c.progress_rows())), 41)
        self.assertEqual(next(c.progress_rows())["artifact_path"], "university/catalogs/pathways/reach4/coverage.json")

    def test_separate_time_bases(self):
        def get(title, metric):
            return next(r for r in c.query("virginia.edu", metric=metric) if r["name"] == title)["sources"]
        self.assertTrue(get("French", c.SAMPLE))
        self.assertFalse(get("French", c.YEAR))
        self.assertTrue(get("Biology", c.YEAR))
        self.assertFalse(get("Biology", c.FOUR))
        self.assertTrue(get("Chemistry", c.FOUR))
        self.assertFalse(get("South Asian Studies", c.NAMED))

    def test_sources(self):
        for s in ("virginia.edu", "duke.edu"):
            previous = c.baseline.provenance()[s]["supplements"]
            latest = c.provenance()[s]["supplements"]
            self.assertEqual(previous, latest[:-1])
            self.assertNotEqual(previous, latest)
        self.assertEqual(sum(bool(r["sources"]) for r in c.query("duke.edu", metric=c.FOUR)), 6)
        with self.assertRaises(ValueError):
            list(c.query("duke.edu", metric="bad"))
