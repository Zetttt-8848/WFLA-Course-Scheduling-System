import unittest
from . import records as r


class Chicago(unittest.TestCase):
    def test_metrics(self):
        stats = r.verify()
        self.assertEqual(stats["waitlist_levels"], {"undergraduate": 106, "graduate": 52, "unknown": 38})
        self.assertEqual(stats["undergraduate"]["timed"], 105)
        self.assertEqual(stats["limit_above_room_size_sections"], [13012])
        self.assertEqual([x["coverage"]["ug_sections"] for x in r.progress_rows()], [9, 31, 37, 29])

    def test_time(self):
        self.assertEqual(r.meeting("Su 14:45-16:15", "TBA")["days"], "U")
        self.assertEqual(r.meeting("S 0:00-0:01", "TBA")["status"], "suspect_placeholder")
        self.assertIsNone(r.meeting("MW 9:00-9:50", "TBA ")["room"])
        for pattern in ("Su 9:10-9:00", "W 9:63-11:00", "XX 1:00-3:00"):
            with self.assertRaises(ValueError):
                r.meeting(pattern, "TBA")

    def test_masks(self):
        self.assertIsNone(r.classify("CMSC 2xxxx"))
        self.assertIsNone(r.classify("MATH 27100"))
        self.assertIsNone(r.classify("CMSC 41100"))
        self.assertEqual(r.classify("CMSC 31000"), "graduate")
        self.assertEqual(r.mentions("CMSC 14400 or consent by unrelated text"),
                         {"codes": ["CMSC 14400"], "signals": ["consent", "or"]})
        with self.assertRaises(ValueError):
            r.room("Unrecognized private text")
        with self.assertRaises(ValueError):
            r.extract(b"var data=eval('unknown')")

    def test_choices(self):
        plan = r.POLICY["revision"]
        self.assertEqual(4 + sum(plan["BA"]["theory_ABC"]) + plan["BA"]["electives"], 14)
        bs = plan["BS"]
        self.assertEqual(bs["total"], len(r.INTRO) + sum(bs["theory_ABC"]) + bs["core_systems"]
                         + bs["machine_learning_min"] + bs["specialization_courses"] + bs["free_electives"])
        self.assertEqual(set(r.INTRO), set(r.POLICY["intro_2026_27"]["each_any_of"]))
