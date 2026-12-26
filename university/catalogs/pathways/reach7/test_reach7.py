from unittest import TestCase

from ...model import read_json
from . import coverage as c


class ReachSeven(TestCase):
    def test_denominator(self):
        result = c.verify()
        old = read_json(c.baseline.SNAPSHOT)
        self.assertEqual([result["summary"][m]["program_ids"] for m in c.METRICS],
                         [3581, 2420, 1278, 939, 541])
        self.assertEqual(result["directory"]["no_link_in_scope"], 751)
        self.assertEqual(result["directory"]["evidence_without_sample"], 2303)
        changed = {n["school_id"] for n, o in zip(result["schools"], old["schools"], strict=True) if n != o}
        self.assertEqual(changed, {"harvard.edu", "illinois.edu"})
        self.assertEqual(len(list(c.progress_rows())), 41)
        self.assertEqual(next(c.progress_rows())["artifact_path"], "university/catalogs/pathways/reach7/coverage.json")

    def test_alias_limits(self):
        self.assertEqual(sum(bool(d["sources"]) for d in c.query("harvard.edu", metric=c.NAMED)), 50)
        self.assertEqual(sum(bool(d["sources"]) for d in c.query("harvard.edu", metric=c.SAMPLE)), 1)
        urban = list(c.query("illinois.edu", title="Urban Planning", metric=c.SAMPLE))
        self.assertFalse(next(d["sources"] for d in urban if d["degree"] == "BS + MFA"))
        self.assertTrue(next(d["sources"] for d in urban if d["degree"] == "BS+MUP"))
