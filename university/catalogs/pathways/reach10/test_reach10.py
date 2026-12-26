from unittest import TestCase

from ...model import read_json
from . import coverage as c


class ReachTen(TestCase):
    def test_directory(self):
        data = c.verify()
        before = read_json(c.baseline.SNAPSHOT)
        self.assertEqual([data["summary"][k]["program_ids"] for k in c.METRICS], [4142, 2948, 1365, 1024, 583])
        self.assertEqual(data["directory"]["primary"], 4332)
        self.assertEqual(data["directory"]["no_link_in_scope"], 190)
        self.assertEqual(data["directory"]["evidence_without_sample"], 2777)
        diff = [b for a, b in zip(before["schools"], data["schools"], strict=True) if a != b]
        self.assertEqual([x["school_id"] for x in diff], ["usc.edu"])
        self.assertEqual(diff[0]["layers"][-3:], ["marshall", "drama", "thornton"])
        self.assertEqual(diff[0]["counts"]["sample"], 146)
        self.assertEqual(len(list(c.progress_rows())), 41)
        self.assertEqual(next(c.progress_rows())["artifact_path"], "university/catalogs/pathways/reach10/coverage.json")

    def test_different_levels_do_not_inherit_paths(self):
        items = list(c.query("usc.edu", metric=c.SAMPLE))
        by_name = {p["name"]: p["sources"] for p in items}
        self.assertEqual(len(items), 207)
        self.assertTrue(by_name["Choral Music (BM)"])
        self.assertFalse(by_name["Choral Music (BA)*"])
        self.assertTrue(by_name["Dramatic Arts (BA)*"])
        self.assertFalse(by_name["Dramatic Arts, Comedy Emphasis (BA)*"])
        self.assertTrue(by_name["Accounting (BS)"])
        self.assertEqual(len(by_name["Jazz Studies (BM)"]), 3)
        self.assertEqual(sum(bool(p["sources"]) for p in items), 146)
