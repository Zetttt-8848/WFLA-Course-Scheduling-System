from datetime import datetime, timedelta, timezone
from unittest import TestCase

from ..common import digest
from . import penn_recitations as m


class PennRecitations(TestCase):
    def test_group_scenarios(self):
        self.assertEqual(len(list(m.progress_rows())), 1)
        for size in range(121):
            case = m.group_scenario(size, 3)
            valid = [g for g in range(13) if 10*g <= size <= 20*g]
            self.assertEqual(case["group_sizes_fit"], bool(valid))
            self.assertIsNone(case["available_assistants"])
            if not valid:
                self.assertIsNone(case["groups"])
                continue
            self.assertEqual(case["groups"], min(valid))
            self.assertEqual(sum(n*k for n, k in case["balanced_sizes"]), size)
            self.assertTrue(all(10 <= n <= 20 for n, k in case["balanced_sizes"]))
            self.assertEqual(case["ta_group_assignments"], 2*min(valid))
            self.assertEqual(case["min_concurrent_tas"], 2*((min(valid)+2)//3))
        self.assertEqual(m.group_scenario(41, 2)["min_concurrent_tas"], 4)
        for bad in (-1, False, 1.1):
            with self.assertRaises(ValueError):
                m.group_scenario(bad)
        with self.assertRaises(ValueError):
            m.group_scenario(10, 0)

    def test_earlier_meeting_controls(self):
        earlier = datetime(2026, 10, 13, 10, tzinfo=timezone(timedelta(hours=-4)))
        later = earlier + timedelta(days=1)
        timely = earlier - timedelta(hours=24)
        result = m.notice_review(later, earlier, timely)
        self.assertTrue(result["notice_in_time"])
        self.assertIsNone(result["approved"])
        self.assertFalse(m.notice_review(earlier, later, timely+timedelta(seconds=1))["notice_in_time"])
        with self.assertRaises(ValueError):
            m.notice_review(earlier, later, timely.replace(tzinfo=None))

    def test_mutation(self):
        d = m.read(m.FILE)
        d["facts"]["faq"]["tas_per_group"] = 1
        d["sources"]["faq"]["selected_sha256"] = digest(d["facts"]["faq"])
        with self.assertRaises(ValueError):
            m.validate(d)
