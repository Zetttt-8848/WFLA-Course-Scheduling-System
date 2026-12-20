from copy import deepcopy
import unittest

from . import mit_ocw as m


class TestOCWOfferings(unittest.TestCase):
    def setUp(self):
        self.doc = m.read(m.FILE)
        self.facts = self.doc["facts"]

    def test_distinguish_bounds_and_contact_hours(self):
        rows = m.validate(self.doc)
        self.assertEqual(len(list(m.progress_rows())), 9)
        self.assertEqual(sum(r["exact_enrollment"] is not None for r in rows), 6)
        self.assertEqual(sum(bool(r["syllabus_meeting_match"]) for r in rows), 7)
        self.assertEqual(self.facts["CMS.621"]["enrollment"], [None, None, None, 10])
        self.assertEqual(self.facts["SP.248"]["enrollment"], [None, 10, 20, None])
        self.assertEqual(self.facts["14.12"]["enrollment"], [111, None, None, None])
        self.assertIsNone(self.facts["21G.111"]["expected_week_hours"])
        self.assertIsNone(self.doc["controls"]["SP.248"]["term_class_minutes"])
        self.assertEqual(self.doc["controls"]["14.12"]["weekly_class_minutes"], 240)
        self.assertEqual(self.doc["controls"]["14.12"]["term_class_minutes"], 3120)

    def test_recitations(self):
        counts = self.doc["controls"]["21M.011"]
        self.assertEqual(counts["weekly_class_minutes"], 300)
        flags = counts["recitation"]
        self.assertEqual(flags["combined_historical_ceiling"], 54)
        self.assertEqual(flags["ceiling_minus_course_count"], 5)
        self.assertEqual(flags["weekly_scheduled_minutes_for_two_teaching_roles"], [300, 240])
        self.assertEqual(flags["section_minutes_in_all_meetings_per_week"], 540)
        copy = deepcopy(self.facts)
        copy["21M.011"]["recitation"]["taught_by_other_instructor"] = 1
        with self.assertRaises(ValueError):
            m.reconcile(copy)

    def test_do_not_infer_unshown_values(self):
        with self.assertRaises(ValueError):
            m.enrollment("Usually 100 students")
        p = deepcopy(self.facts)
        p["14.03/syllabus"][0][0] = 4
        with self.assertRaises(ValueError):
            m.reconcile(p)
        p = deepcopy(self.facts)
        p["CMS.621"]["enrollment"] = [9, None, None, None]
        with self.assertRaises(ValueError):
            m.reconcile(p)
