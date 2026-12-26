import unittest

from . import berkeley_econ_match as m


class MatchedLectures(unittest.TestCase):
    def test_units(self):
        rows = m.course_rows()
        self.assertEqual(len(rows), 27)
        self.assertEqual(sum(r["fall_2026"]["lecture_enrolled"] for r in rows), 5431)
        matched = {r["course"]: r for r in rows if r["comparable"]}
        self.assertEqual(len(matched), 20)
        self.assertEqual(sum(r["fall_2026"]["lecture_enrolled"] for r in matched.values()), 4538)
        self.assertEqual(sum(r["fall_2025"]["lecture_enrolled"] for r in matched.values()), 4576)
        ec140 = matched["ECON 140"]
        self.assertEqual(ec140["delta_2026_minus_2025"]["lecture_enrolled"], -5)
        self.assertEqual(ec140["delta_2026_minus_2025"]["weekly_lecture_minutes"], 0)
        self.assertFalse(ec140["delta_2026_minus_2025"]["same_clock"])
        self.assertEqual(ec140["fall_2025"]["discussion_count"], 17)
        self.assertTrue(all(r["delta_2026_minus_2025"] is None for r in rows if not r["comparable"]))
        self.assertEqual(len(list(m.progress_rows())), 1)

    def test_no_extra_credit(self):
        d = m.read(m.FILE)
        existing = next(v["observation"] for v in d["checks"].values() if "observation" in v)
        existing["parent"]["units"] = 87
        with self.assertRaises(ValueError):
            m.validate(d)

    def test_repeated_meeting(self):
        a = {"days": "TR", "start": 750, "end": 839, "room": "Example 1"}
        self.assertEqual(m._minutes({"meetings": [a, {**a, "room": "Example 2"}]}), 180)

    def test_missing(self):
        d = m.read(m.FILE)
        del d["checks"][next(iter(d["checks"]))]
        with self.assertRaises(ValueError):
            m.validate(d)
