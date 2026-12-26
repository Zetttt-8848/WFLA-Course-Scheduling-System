import unittest

from . import berkeley_econ_dates as m


class CalendarBounds(unittest.TestCase):
    def test_disjoint(self):
        d = m.read(m.FILE)
        prior = m.read(m.source.CHECKS)
        self.assertTrue(set(d["facts"]).isdisjoint(prior["facts"]))
        rows = m.class_rows()
        self.assertEqual(len(rows), 200)
        self.assertEqual(sum(r["range_available"] for r in rows), 200)
        self.assertEqual(len({r["calendar_source"] for r in rows}), 200)
        self.assertTrue(all(r["independent_check"] and r["calendar_source"] != r["source"]
                            for r in rows if r["component"] == "DIS"))
        self.assertEqual(sum(r["displayed"]["enrolled"] for r in rows if r["component"] == "DIS"), 4507)
        self.assertEqual(len(list(m.progress_rows())), 1)

    def test_regular_calendar(self):
        stats = m.compare_v1()
        self.assertEqual(stats["v1_event_sha256"], stats["updated_event_sha256"])
        self.assertEqual((stats["removed_events"], stats["added_events"], stats["changed_sections"]), (0, 0, 0))
        self.assertGreater(stats["nominal_occurrences_beyond_regular_term_not_counted"], 0)

    def test_days(self):
        self.assertIsNone(m.range_days({"days": "R", "first": None, "last": None}))
        self.assertEqual(m.range_days({"days": "MW", "first": "2026-08-26", "last": "2026-09-02"}),
                         ("2026-08-26", "2026-08-31", "2026-09-02"))
        self.assertEqual(m.range_days({"days": "R", "first": "2026-08-26", "last": "2026-08-26"}), ())

    def test_tampering(self):
        d = m.read(m.FILE)
        n = next(iter(d["facts"]))
        d["facts"][n]["enrolled"] += 1
        d["sources"][n]["selected_sha256"] = m.digest(d["facts"][n])
        with self.assertRaises(ValueError):
            m.validate(d)
        d = m.read(m.FILE)
        del d["facts"][n]
        with self.assertRaises(ValueError):
            m.validate(d)
        d = m.read(m.FILE)
        d["facts"][n]["meetings"][0]["first"] = "2026-08-25"
        with self.assertRaises(ValueError):
            m.validate(d)
