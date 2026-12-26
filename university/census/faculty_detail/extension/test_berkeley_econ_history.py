import unittest

from . import berkeley_econ_history as m


class EconomicsArchive(unittest.TestCase):
    def test_distinct_historical(self):
        patterns = m.historical_patterns()
        self.assertEqual(len(patterns), 11)
        links = [r for row in patterns for r in row["examples"]]
        self.assertEqual(len(links), 14)
        self.assertTrue(all(m._phase(r["period"]) == "historical" for r in links))
        old = next(x for x in patterns if len(x["examples"]) == 3)
        self.assertEqual((old["course"], old["days"], old["start"], old["room_end"]),
                         ("ECON 140", "TR", 930, 1020))
        self.assertTrue(all(p["nominal_weekly_minutes"] == 180 for p in patterns))
        self.assertEqual({p["typical_weekly_minutes"] for p in patterns}, {160, 170})

    def test_workload_limits(self):
        rows = m.lecture_rows()
        self.assertEqual(len(rows), 18)
        self.assertEqual(sum(r["discussion_count"] for r in rows), 183)
        self.assertTrue(all(r["joint_registrations"] is None for r in rows))
        spring = next(r for r in rows if r["period"] == "2024-spring" and r["course"] == "ECON 140")
        self.assertEqual(spring["discussions_weekly_typical"], 1040)
        current = [r for r in rows if r["phase"] == "current"]
        self.assertEqual([r["concurrent_discussion_peak"] for r in current], [1, 3])
        self.assertEqual([r["same_week_lecture_overlap_minutes"] for r in current], [80, 80])
        self.assertEqual(len(list(m.progress_rows())), 8)

    def test_mutations(self):
        d = m.read(m.FILE)
        del d["extra"]["20822"]
        with self.assertRaises(ValueError):
            m.validate(d)
        d = m.read(m.FILE)
        record = d["observations"]["2025-fall-econ-140-001-lec-001"]
        record["observation"]["associated"][0]["enrolled"] += 1
        with self.assertRaises(ValueError):
            m.validate(d)
