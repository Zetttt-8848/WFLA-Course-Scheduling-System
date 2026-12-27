from unittest import TestCase

from . import duke_roles as m


class Roles(TestCase):
    def test_shared_room_and_parallel_labs(self):
        a, b = m.validate(m.read(m.FILE))
        self.assertEqual((a["room_minutes"], a["registration_labels"], a["scheduled_uta_assignments"]),
                         (375, 6, 10))
        self.assertEqual((a["scheduled_uta_minutes"], a["peak_simultaneous_uta_roles"]), (750, 4))
        self.assertEqual(next(m.lab_rows())["labels"], ["01L", "02L"])
        self.assertEqual(b["course_rows"], 22)
        self.assertEqual(len(list(m.progress_rows())), 2)

    def test_duplicate_labels_and_rooms(self):
        for field in ("room", "labels"):
            labs = m.lab_index()
            labs["meetings"][2][field] = labs["meetings"][1][field]
            with self.assertRaises(ValueError):
                m._coverage(labs)
        with self.assertRaises(ValueError):
            m.index_rows("02L | Fri 12:30pm-2:00pm | Lab | unknown")

    def test_notices_are_not_load_observations(self):
        items = {r["code"]: r for r in m.recruitment_rows()}
        self.assertIsNone(items["101"]["estimated_weekly_hours"])
        self.assertEqual(items["390"]["estimated_weekly_hours"], [6, 8])
        self.assertIsNone(items["173"]["weekly_times"][0]["end"])
        self.assertTrue(items["230"]["proctor_exception_for_class_conflict"])
        self.assertFalse(items["376"]["duties_published"])
        self.assertTrue(all(r["staff_count"] is None for r in items.values()))
