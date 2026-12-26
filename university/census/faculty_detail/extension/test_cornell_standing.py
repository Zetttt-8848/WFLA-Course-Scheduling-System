from unittest import TestCase

from ..common import digest
from . import cornell_standing as c


class CornellStanding(TestCase):
    def test_counts(self):
        all_years = [p["coverage"] for p in c.progress_rows()]
        self.assertEqual(sum(x["unit_level_cells"] for x in all_years), 870)
        self.assertEqual([x["week"] for x in all_years], [3]*11+[6]*11)
        self.assertEqual(sum(v for _, _, v in c.rows(1990)), 12801)
        self.assertEqual(sum(v for _, _, v in c.rows()), 14167)
        self.assertEqual(sum(v for _, k, v in c.rows() if k == "Special"), 59)
        self.assertEqual([x for _, _, x in c.rows()[:5]], [116, 107, 117, 164, 8])
        with self.assertRaises(ValueError):
            c.rows(2026)

    def test_transfers(self):
        self.assertEqual(sum(v for u, _, v in c.rows(2009) if u == c.UNITS["185"]), 43)
        self.assertNotIn(c.UNITS["185"], {u for u, _, _ in c.rows(2010)})
        self.assertEqual(c.entry(2003)[-1]["first_time"], 160)
        self.assertEqual(c.rows(2003)[-5][-1], 158)
        self.assertIsNone(c.entry(2010)[0]["other_margins"])
        self.assertEqual(sum(v["other_margins"]["Internal Transfers"] for v in c.entry()), 185)
        self.assertIsNone(c.entry()[0]["other_margins"]["Employee Degree Participants"])

    def test_bad_college_even_if_total_preserved(self):
        d = c.read(c.FILE)
        v = d["facts"]["188"]["series"]["2010"]
        v[1] += 1
        v[3] -= 1
        d["sources"]["188"]["selected_sha256"] = digest(d["facts"]["188"])
        with self.assertRaises(ValueError):
            c.validate(d)
