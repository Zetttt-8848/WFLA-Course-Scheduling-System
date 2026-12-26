from unittest import TestCase

from ..common import digest
from . import chicago_entry as m


class ChicagoEntry(TestCase):
    def test_reference_scopes(self):
        rows = m.validate(m.read(m.FILE))
        self.assertEqual(len(list(m.progress_rows())), 5)
        self.assertEqual([rows[0][k] for k in ("undergraduates", "faculty_members", "including_joint_appointments")],
                         [165, 45, 10])
        self.assertEqual([v["announced_undergraduate_majors"] for v in rows[-2:]], [46, 52])

    def test_first_year_priorities_and_advice(self):
        scope = m.request_context()
        policy = scope["first_quarter"]
        self.assertEqual(len(set(policy["rank_categories"])), 8)
        self.assertTrue(policy["rank_sections_within_category"])
        self.assertFalse(policy["first_come_first_served"])
        self.assertIsNone(policy["deadline"])
        self.assertIsNone(policy["actual_requests"])
        usual, placement = scope["pathways"]["routes"]
        self.assertIn("General physics", usual["year_one"])
        self.assertNotIn("General physics", placement["year_one"])
        self.assertIn("General physics", placement["year_two_followup"])
        self.assertIsNone(placement["students"])

    def test_no_extrapolation(self):
        for key, field, value in (("pme", "major_only_count", 165), ("pme", "instructors_of_undergraduates", 45),
                                  ("first_quarter", "deadline", "2026-08-21"),
                                  ("convocation_2026", "verified_degree_completions", 52)):
            data = m.read(m.FILE)
            data["facts"][key][field] = value
            data["sources"][key]["selected_sha256"] = digest(data["facts"][key])
            with self.assertRaises(ValueError):
                m.validate(data)
