import unittest

from . import nd_engineering as m


class ProgramTables(unittest.TestCase):
    def test_years_and_blanks(self):
        latest = m.rows("2026-27")
        ee, = [r for r in latest if r["published"]]
        self.assertEqual(ee["program"], "Electrical Engineering")
        self.assertEqual([ee["year_1"], ee["year_2"], ee["year_3"], ee["year_4"]], [None, 87, 84, 73])
        self.assertIsNone(ee["degree_count"])
        self.assertTrue(all(r["years_2_to_4"] is None for r in latest if not r["published"]))
        cs, = [r for r in m.rows("2024-25") if r["program"] == "Computer Science"]
        self.assertEqual(cs["years_2_to_4"], 375)
        self.assertTrue(all(cs["year_"+str(i)] is None for i in range(1, 5)))
        self.assertEqual(len(list(m.progress_rows())), 4)

    def test_record_sums(self):
        self.assertEqual([sum(r["years_2_to_4"] for r in m.rows(yr) if r["published"]) for yr in m.YEARS],
                         [1464, 1258, 204, 244])
        with self.assertRaises(ValueError):
            m.rows("Fall 2026")

    def test_reject_mixing(self):
        d = m.read(m.FILE)
        f = d["facts"]["ee"][0]["records"]
        f["2026-27"]["enrollment"] = f["2025-26"]["enrollment"]
        d["sources"]["ee"]["selected_sha256"] = m.digest(d["facts"]["ee"])
        with self.assertRaises(ValueError):
            m.validate(d)
        d = m.read(m.FILE)
        d["facts"]["cs"][0]["records"]["2024-25"]["degree_count"] = 0
        d["sources"]["cs"]["selected_sha256"] = m.digest(d["facts"]["cs"])
        with self.assertRaises(ValueError):
            m.validate(d)
