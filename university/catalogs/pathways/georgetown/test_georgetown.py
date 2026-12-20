import unittest
from . import records as r


class Georgetown(unittest.TestCase):
    def test_coverage(self):
        report = r.verify()
        self.assertEqual(report, next(r.progress_rows())["coverage"])
        self.assertEqual((report["program_pages"], report["linked_directory_ids"], report["linked_clear_ids"]),
                         (76, 65, 61))
        self.assertEqual(report["alternatives"], 73)

    def test_match_boundaries(self):
        index = r.directory()
        self.assertIsNone(r.match("International Business Regional Studies, BSBA", index)["program_id"])
        self.assertEqual(r.match("Nursing, BSN", index)["method"], "alias")
        self.assertEqual(r.match("Physics, AB", index), r.match("Physics, BS", index))
        self.assertIsNone(r.match("Neurobiology, BS", index)["program_id"])

    def test_ambiguities(self):
        rows = r.read_rows(r.RELEASE / "pages.jsonl")
        flagged = [p for p in rows if p["degree_conflict"]]
        self.assertEqual([p["degree_label"] for p in flagged], ["B.S., Bachelor of Arts"])
        campus = [p for p in rows if p["campus_conflict"]]
        self.assertEqual(len(campus), 4)
        self.assertTrue(all("Qatar" in p["school_label"] and p["sfs_link"] for p in campus))

    def test_plan_scope(self):
        rows = r.read_rows(r.RELEASE / "pages.jsonl")
        plans = {p["name"]: p["plans"][0] for p in rows if p["plans"]}
        self.assertEqual(len(plans), 6)
        self.assertTrue(plans["Nursing, BSN"]["noninformative_credit_total"])
        self.assertEqual({p["year"] for p in plans["Physics, AB"]["periods"]}, {"First Year", "Second Year"})
