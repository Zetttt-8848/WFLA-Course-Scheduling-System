import unittest

from . import washu_term as m


class WashUTerm(unittest.TestCase):
    def test_net(self):
        self.assertEqual([sum(r["headcount"] for r in m.rows(week)) for week in (4, 10)], [8184, 8168])
        self.assertEqual([sum(r[k] for r in m.changes()) for k in ["full_time", "part_time", "headcount"]],
                         [-9, -7, -16])
        self.assertEqual(sum(r["headcount"] for r in m.changes() if r["school"] == m.ENG), -1)
        self.assertEqual(len(list(m.progress_rows())), 2)
        with self.assertRaises(ValueError):
            m.rows(6)

    def test_units(self):
        self.assertEqual({r["academic_unit"] for r in m.rows(4) if r["school"] == m.FOX},
                         {"College of Art", "College of Architecture"})
        eng = [r for r in m.rows(4) if r["school"] == m.ENG]
        self.assertEqual(sum(r["headcount"] for r in eng), 1492)
        self.assertEqual(sum(r["headcount"] for r in eng if r["award"] != "Non-Degree"), 1489)

    def test_mutation(self):
        for key in ("headcount", "fte"):
            d = m.read(m.FILE)
            f = d["facts"]["4"]
            f["undergraduate_cells"][0][key] = "4566.5" if key == "fte" else 0
            d["sources"]["4"]["selected_sha256"] = m.digest(f)
            with self.assertRaises(ValueError):
                m.validate(d)
