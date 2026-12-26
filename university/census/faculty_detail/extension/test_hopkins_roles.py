from unittest import TestCase

from ..common import digest
from . import hopkins_roles as m


class HopkinsRoles(TestCase):
    def test_prior_credit_bar_and_assistance(self):
        for course in ("EN.601.231", "EN.601.431"):
            self.assertEqual(m.enrollment_review(m.MFCS, prior_courses=[course])["enrollment_block_evidence"], [course])
        self.assertIsNone(m.enrollment_review(m.MFCS)["eligible"])
        self.assertIsNone(m.enrollment_review(m.MFCS)["enrollment_block_evidence"])
        flags = m.assistance_review("head", standing_met=False, prior_ca=False, taking_concurrently=True)
        self.assertEqual(flags["flags"], ["standing", "not_enrolled"])
        self.assertIn("upper_level_or_graduate", flags["guidance_to_review"])
        self.assertIsNone(flags["appointment_confirmed"])
        with self.assertRaises(ValueError):
            m.assistance_review("lead", standing_met=1)
        with self.assertRaises(ValueError):
            m.enrollment_review(m.MFCS, prior_courses="EN.601.431")

    def test_keep_unconfirmed_sections_out_of_staff_counts(self):
        clocks = list(m.clock_rows())
        self.assertEqual(len(clocks), 83)
        self.assertEqual(sum(r["first_verified_here"] is not None for r in clocks), 21)
        self.assertEqual(sum(r["minutes_per_nominal_week"] for r in clocks if not r["struck"]), 12985)
        tickets = [r for r in clocks if r["lead_course_example"]]
        self.assertEqual(len(tickets), 6)
        self.assertTrue(all(r["minutes_per_nominal_week"] == 200 and r["assigned_ca_count"] is None for r in tickets))
        rows = list(m.progress_rows())
        self.assertEqual(len(rows), 2)
        low = rows[0]["coverage"]
        self.assertEqual((low["ticket_minutes"], low["one_per_course_period_minutes"]), (3570, 2820))

    def test_no_vacancy_or_observed_hours(self):
        d = m.read(m.FILE)
        for key in ("actual_staff_count", "observed_hours", "uncommitted_hours"):
            new = m.read(m.FILE)
            new["facts"]["ca"][key] = 0
            new["sources"]["ca"]["selected_sha256"] = digest(new["facts"]["ca"])
            with self.assertRaises(ValueError):
                m.validate(new)
        d["local"]["qualified_ca_count"] = 309
        with self.assertRaises(ValueError):
            m.validate(d)
