import unittest
from . import coverage as c


class ProgramCoverage(unittest.TestCase):
    def test_delta(self):
        current = c.verify()
        old = c.read_json(c.baseline.SNAPSHOT)
        self.assertEqual(len(list(c.progress_rows())), 41)
        self.assertEqual([current["summary"][k]["program_ids"] for k in c.METRICS],
                         [2988, 1972, 946, 629, 354])
        self.assertEqual(current["summary"][c.EVIDENCE]["program_ids"] + current["directory"]["no_link_in_scope"],
                         old["directory"]["primary"])
        changed = {a["school_id"] for a, b in zip(current["schools"], old["schools"], strict=True) if a != b}
        self.assertEqual(changed, {"illinois.edu", "upenn.edu", "emory.edu"})

    def test_trace_and_nulls(self):
        def source(school, name, metric):
            return [r for r in c.query(school, title=name, metric=metric) if r["name"] == name]
        self.assertTrue(source("upenn.edu", "Business Analytics, BS", c.NAMED)[0]["sources"])
        self.assertEqual(source("upenn.edu", "Business Analytics, BS", c.YEAR)[0]["sources"], [])
        chem = source("emory.edu", "Chemistry", c.SAMPLE)
        self.assertIsNone(chem[0]["sources"])
        self.assertEqual(len(source("emory.edu", "Chemistry", c.NAMED)[0]["sources"]), 2)
        cs = source("illinois.edu", "Computer Science", c.FOUR)
        self.assertTrue(any(r["sources"] for r in cs))
        with self.assertRaises(ValueError):
            list(c.query("undefined.edu"))

    def test_source_does_not_mutate_parent(self):
        self.assertEqual(c.baseline.provenance()["upenn.edu"]["supplements"], [])
        self.assertEqual(len(c.provenance()["upenn.edu"]["supplements"]), 3)
        self.assertEqual(c.baseline.provenance()["upenn.edu"]["supplements"], [])
