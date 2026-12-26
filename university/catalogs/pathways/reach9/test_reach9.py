from unittest import TestCase

from ...model import read_json
from . import coverage as c


class ReachNine(TestCase):
    def test_denominator(self):
        current = c.verify()
        before = read_json(c.baseline.SNAPSHOT)
        self.assertEqual([current["summary"][m]["program_ids"] for m in c.METRICS],
                         [4101, 2916, 1339, 998, 559])
        self.assertEqual(current["directory"]["primary"], 4332)
        self.assertEqual(current["directory"]["no_link_in_scope"], 231)
        self.assertEqual(current["directory"]["evidence_without_sample"], 2762)
        changed = {x["school_id"] for x, y in zip(current["schools"], before["schools"], strict=True) if x != y}
        self.assertEqual(changed, {"princeton.edu", "uchicago.edu", "ucla.edu"})
        self.assertEqual(len(list(c.progress_rows())), 41)
        self.assertEqual(next(c.progress_rows())["artifact_path"], "university/catalogs/pathways/reach9/coverage.json")

    def test_sources(self):
        cs = list(c.query("princeton.edu", title="Computer Science"))
        self.assertEqual(len(cs), 2)
        self.assertEqual({p["degree"] for p in cs}, {"A.B.", "B.S.E."})
        self.assertEqual(sum(bool(p["sources"]) for p in c.query("uchicago.edu", metric=c.YEAR)), 11)
        salc, = c.query("uchicago.edu", title="South Asian Languages", metric=c.YEAR)
        self.assertFalse(salc["sources"])
        health = list(c.query("ucla.edu", title="Public Health BS", metric=c.NAMED))
        self.assertEqual(len(health), 2)
        self.assertEqual(sum(bool(p["sources"]) for p in health), 1)
        self.assertEqual(sum(bool(r["sources"]) for r in c.query("ucla.edu", metric=c.SAMPLE)), 46)
