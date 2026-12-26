from unittest import TestCase

from ...model import read_json
from . import coverage as c


class ReachFive(TestCase):
    def test_snapshot(self):
        new = c.verify()
        old = read_json(c.baseline.SNAPSHOT)
        self.assertEqual([new["summary"][m]["program_ids"] for m in c.METRICS], [3274, 2198, 1024, 687, 381])
        self.assertEqual(new["directory"]["mixing_caveats"]["tufts_index_only"], 0)
        self.assertEqual(old["directory"]["mixing_caveats"]["tufts_index_only"], 16)
        changed = {n["school_id"] for n, o in zip(new["schools"], old["schools"], strict=True) if n != o}
        self.assertEqual(changed, {"tufts.edu", "umich.edu"})
        self.assertEqual(len(list(c.progress_rows())), 41)
        self.assertEqual(next(c.progress_rows())["artifact_path"], "university/catalogs/pathways/reach5/coverage.json")

    def test_unequal_calendars(self):
        def get(school, metric):
            return {r["name"] for r in c.query(school, metric=metric) if r["sources"]}
        self.assertEqual(get("tufts.edu", c.FOUR), {"Chemistry", "Biochemistry"})
        self.assertIn("Chemical Physics", get("tufts.edu", c.YEAR))
        self.assertIn("Aerospace Engineering", get("umich.edu", c.SAMPLE))
        self.assertNotIn("Aerospace Engineering", get("umich.edu", c.YEAR))

    def test_provenance(self):
        for s in ("tufts.edu", "umich.edu"):
            old = c.baseline.provenance()[s]["supplements"]
            latest = c.provenance()[s]["supplements"]
            self.assertEqual(old, latest[:-1])
            self.assertNotEqual(old, latest)
        with self.assertRaises(ValueError):
            list(c.query("umich.edu", metric="bad"))
