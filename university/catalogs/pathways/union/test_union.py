import unittest
from . import coverage as c


class Coverage(unittest.TestCase):
    def test_cumulative(self):
        data = c.verify()
        summary = data["summary"]
        self.assertEqual(summary[c.EVIDENCE]["positive_schools"], 41)
        self.assertEqual(summary[c.FOUR]["program_ids"], 338)
        self.assertEqual(summary[c.EVIDENCE]["program_ids"] + data["directory"]["no_link_in_scope"], 4332)
        self.assertEqual(len(list(c.progress_rows())), 41)

    def test_scope(self):
        snapshot = c.read_json(c.SNAPSHOT)
        schools = {s["school_id"]: s for s in snapshot["schools"]}
        self.assertEqual(schools[c.GT]["counts"][c.EVIDENCE], 42)
        self.assertEqual(schools[c.EMORY]["counts"][c.EVIDENCE], 1)
        self.assertIsNone(schools["tufts.edu"]["counts"][c.SAMPLE])
        self.assertEqual(schools["cornell.edu"]["counts"][c.YEAR], 0)
        self.assertEqual(schools["georgetown.edu"]["counts"][c.SAMPLE], 4)

    def test_trace(self):
        queries = list(c.query("umich.edu", title="Economics", metric=c.FOUR))
        self.assertEqual(queries[0]["sources"], [])
        self.assertTrue(next(c.query("umich.edu", title="Economics", metric=c.YEAR))["sources"])
        self.assertIsNone(next(c.query("duke.edu", metric=c.SAMPLE))["sources"])
        with self.assertRaises(ValueError):
            list(c.query("undefined.edu"))
