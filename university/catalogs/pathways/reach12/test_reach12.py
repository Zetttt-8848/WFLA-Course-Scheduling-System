from unittest import TestCase

from ...model import read_json
from . import coverage as c


class ReachTwelve(TestCase):
    def test_unchanged_denominator(self):
        current, old = c.verify(), read_json(c.baseline.SNAPSHOT)
        self.assertEqual([current["summary"][m]["program_ids"] for m in c.METRICS], [4190, 2991, 1398, 1051, 602])
        self.assertEqual(current["directory"]["primary"], 4332)
        self.assertEqual(current["directory"]["no_link_in_scope"], 142)
        self.assertEqual(current["directory"]["evidence_without_sample"], 2792)
        changed = {a["school_id"]: a for a, b in zip(current["schools"], old["schools"], strict=True) if a != b}
        self.assertEqual(set(changed), {"umich.edu", "usc.edu"})
        for key, expected in (("umich.edu", [107, 95, 34, 16, 13]), ("usc.edu", [169, 40, 151, 150, 95])):
            self.assertEqual([changed[key]["counts"][m] for m in c.METRICS], expected)
        self.assertEqual(changed["usc.edu"]["layers"][-2:], ["usc_media", "usc_price"])
        self.assertEqual(changed["umich.edu"]["layers"][-1], "smtd")
        self.assertEqual(len(list(c.progress_rows())), 41)
        self.assertEqual(next(c.progress_rows())["artifact_path"], "university/catalogs/pathways/reach12/coverage.json")

    def test_distinct_scopes(self):
        joint = list(c.query("umich.edu", title="Interarts"))
        self.assertEqual(len({p["program_id"] for p in joint}), 2)
        self.assertEqual(len({s for p in joint for s in p["sources"]}), 1)
        self.assertFalse(any(p["sources"] for p in c.query("umich.edu", title="Interarts", metric=c.SAMPLE)))
        for k, expected in (("umich.edu", 21), ("usc.edu", 38)):
            self.assertEqual(sum(not p["sources"] for p in c.query(k)), expected)
        price = next(p for p in c.query("usc.edu", metric=c.NAMED) if p["name"] == "Public Policy (BS)")
        self.assertTrue(price["sources"])
        self.assertFalse(next(p for p in c.query("usc.edu", metric=c.SAMPLE) if p["name"] == price["name"])["sources"])
