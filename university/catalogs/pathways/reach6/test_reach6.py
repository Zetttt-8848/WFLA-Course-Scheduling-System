from unittest import TestCase

from ...model import read_json
from . import coverage as c


class ReachSix(TestCase):
    def test_snapshot(self):
        new = c.verify()
        old = read_json(c.baseline.SNAPSHOT)
        self.assertEqual([new["summary"][m]["program_ids"] for m in c.METRICS], [3367, 2198, 1117, 780, 433])
        self.assertEqual(new["directory"]["no_link_in_scope"], 965)
        self.assertEqual(new["directory"]["evidence_without_sample"], 2250)
        changed = {n["school_id"] for n, o in zip(new["schools"], old["schools"], strict=True) if n != o}
        self.assertEqual(changed, {"usc.edu"})
        self.assertEqual(len(list(c.progress_rows())), 41)
        self.assertEqual(next(c.progress_rows())["artifact_path"], "university/catalogs/pathways/reach6/coverage.json")

    def test_only_charts(self):
        self.assertEqual(sum(bool(x["sources"]) for x in c.query("usc.edu", metric=c.SAMPLE)), 120)
        self.assertEqual(sum(bool(x["sources"]) for x in c.query("usc.edu", metric=c.FOUR)), 68)
        self.assertTrue(all(x["sources"] is None for x in c.query("usc.edu", metric=c.NAMED)))
        self.assertEqual(c.provenance()["usc.edu"]["supplements"][:-1],
                         c.baseline.provenance()["usc.edu"]["supplements"])
