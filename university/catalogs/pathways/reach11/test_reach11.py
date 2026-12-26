from unittest import TestCase

from ...model import read_json
from . import coverage as c


class ReachEleven(TestCase):
    def test_same_denominator(self):
        data, previous = c.verify(), read_json(c.baseline.SNAPSHOT)
        self.assertEqual([data["summary"][m]["program_ids"] for m in c.METRICS], [4165, 2966, 1378, 1032, 586])
        self.assertEqual(data["directory"]["primary"], 4332)
        self.assertEqual(data["directory"]["no_link_in_scope"], 167)
        self.assertEqual(data["directory"]["evidence_without_sample"], 2787)
        changed = [s for s, p in zip(data["schools"], previous["schools"], strict=True) if s != p]
        self.assertEqual([s["school_id"] for s in changed], ["virginia.edu"])
        row = changed[0]
        self.assertEqual([row["counts"][m] for m in c.METRICS], [87, 72, 26, 19, 11])
        self.assertEqual(row["counts"]["no_link_in_scope"], 0)
        self.assertEqual(row["layers"][-5:], ["uva_education", "uva_engineering", "uva_chemical",
                                               "uva_architecture", "uva_math"])
        self.assertEqual(len(list(c.progress_rows())), 41)
        self.assertEqual(next(c.progress_rows())["artifact_path"], "university/catalogs/pathways/reach11/coverage.json")

    def test_evidence_only_and_ordinal(self):
        evidence = list(c.query("virginia.edu"))
        table = {p["name"]: bool(p["sources"]) for p in c.query("virginia.edu", metric=c.SAMPLE)}
        year = {p["name"]: bool(p["sources"]) for p in c.query("virginia.edu", metric=c.YEAR)}
        self.assertTrue(all(p["sources"] for p in evidence))
        self.assertEqual(len({p["program_id"] for p in evidence}), 87)
        self.assertFalse(table["Mathematics"])
        self.assertFalse(table["Architecture"])
        self.assertFalse(table["Engineering Science"])
        self.assertTrue(table["Systems Engineering"])
        self.assertFalse(year["Systems Engineering"])
        self.assertTrue(year["Chemical Engineering"])
        self.assertTrue(table["Speech Communication Disorders, B.S.Ed."])
        self.assertFalse(year["Speech Communication Disorders, B.S.Ed."])
