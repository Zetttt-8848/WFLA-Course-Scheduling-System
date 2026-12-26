from unittest import TestCase

from ...model import read_json
from . import coverage as c


class ReachEight(TestCase):
    def test_denominator(self):
        result = c.verify()
        prior = read_json(c.baseline.SNAPSHOT)
        self.assertEqual([result["summary"][m]["program_ids"] for m in c.METRICS],
                         [3912, 2722, 1322, 983, 557])
        self.assertEqual(result["directory"]["primary"], 4332)
        self.assertEqual(result["directory"]["no_link_in_scope"], 420)
        self.assertEqual(result["directory"]["evidence_without_sample"], 2590)
        changed = {n["school_id"] for n, o in zip(result["schools"], prior["schools"], strict=True) if n != o}
        self.assertEqual(changed, {"upenn.edu", "cornell.edu", "umich.edu"})
        self.assertEqual(len(list(c.progress_rows())), 41)
        self.assertEqual(next(c.progress_rows())["artifact_path"], "university/catalogs/pathways/reach8/coverage.json")

    def test_sources(self):
        self.assertEqual(sum(bool(r["sources"]) for r in c.query("upenn.edu", metric=c.SAMPLE)), 43)
        self.assertFalse(any(r["sources"] for r in c.query("upenn.edu", title="Writing, BAAS", metric=c.SAMPLE)))
        grad, = c.query("cornell.edu", title="BANA-MS", metric=c.EVIDENCE)
        self.assertFalse(grad["sources"])
        self.assertEqual(sum(bool(r["sources"]) for r in c.query("cornell.edu", metric=c.SAMPLE)), 16)
        self.assertEqual(sum(bool(r["sources"]) for r in c.query("umich.edu", metric=c.SAMPLE)), 19)
        self.assertFalse(list(c.query("umich.edu", title="Biotechnology and Bioenvironmental Sciences")))
