from unittest import TestCase

from .coverage import build, HERE, progress_rows, read_json


class CombinedTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.release = build()
        cls.data = {s["school_id"]: s for s in cls.release["schools"]}

    def test_counts(self):
        self.assertEqual(self.release, read_json(HERE / "coverage.json"))
        self.assertEqual(len(self.data), 41)
        self.assertEqual(sum(s["primary"] for s in self.data.values()), 4332)
        self.assertEqual(self.release["summary"]["evidence"]["positive_schools"], 29)

    def test_samples_stay_distinct_from_requirements(self):
        self.assertEqual(self.data["stanford.edu"]["counts"]["named_list"], 67)
        self.assertIsNone(self.data["stanford.edu"]["counts"]["sample"])
        self.assertEqual(self.data["bc.edu"]["counts"]["sample"], 5)
        self.assertEqual(self.data["bc.edu"]["counts"]["sample_with_four_year_codes"], 3)
        self.assertIsNone(self.data["bu.edu"]["counts"]["sample"])
        self.assertIsNone(self.data["princeton.edu"]["counts"]["evidence"])
        self.assertEqual(self.data["gatech.edu"]["counts"]["sample"], 0)

    def test_transfer_path_is_not_a_freshman_plan(self):
        self.assertEqual(self.data["ucla.edu"]["counts"]["sample"], 10)
        self.assertLessEqual(self.data["ucla.edu"]["counts"]["sample_with_four_year_codes"], 8)
        self.assertTrue(all(s["modeled_programs"] is s["tested_programs"] is None for s in self.data.values()))

    def test_metadata_is_not_enrollment(self):
        progress = list(progress_rows())
        self.assertEqual(len(progress), len(self.data) + 1)
        self.assertEqual({r["school_id"] for r in progress[:-1]}, set(self.data))
        self.assertTrue(all(r.get("N") is r.get("K") is r.get("pass_95") is None for r in progress))
        self.assertTrue(all((HERE.parents[3] / r["artifact_path"]).is_file() for r in progress))
        self.assertEqual(sum(r["status"] == "unverified" for r in progress), 12)
        self.assertEqual(progress[-1]["coverage"]["table_checks"]["difference"], 2)
