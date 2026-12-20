import unittest

from . import san_diego as sd


class SanDiegoTests(unittest.TestCase):
    def test_prefix_audit(self):
        data = sd.summarize()
        self.assertEqual(data["homepage_rows"], data["capacity_table_rows"])
        self.assertEqual((data["homepage_rows"], data["prefix_matches"]), (46, 43))
        self.assertEqual(data["homepage_unmatched"], ["cse88-002", "cse90-001", "cse191-002"])
        self.assertIn(("CSE-158R", "002-000-LE"), data["course_update_unmatched"])
        self.assertEqual({r["slug"] for r in sd.pages() if r["review"] == "season_review"},
                         {"cse30-001", "cse127-001"})
        self.assertEqual(sd._key("cse8A-001"), ("CSE-008A", "001"))
        with self.assertRaises(ValueError):
            sd._key("cse008A")

    def test_lecture_room_limits(self):
        lectures = [r for r in sd.meetings() if r["component"] == "lecture"]
        self.assertEqual([(r["course"], r["section_max"], r["nominal_capacity"]) for r in lectures],
                         [("CSE-120", 295, 395), ("CSE-123", 196, None), ("CSE-152A", 192, 192)])
        self.assertEqual([r["section"] for r in lectures], ["001-000-LE"] * 3)
        self.assertTrue(all(r["capacity_basis"] == "target_only" and r["seat_available"] is None for r in lectures))
        self.assertEqual(sd.summarize()["dated_with_limit_and_room"], 2)
        for row in sd.meetings():
            self.assertIsNone(row["verified_eligibility"])
            self.assertIsNone(row["verified_occupancy"])
            self.assertIsNone(row["registration_bundle_verified"])
            if row["component"] == "discussion":
                self.assertIsNone(row["dates"])
                self.assertIsNone(row["section_max"])
                self.assertIsNone(row["section"])
                self.assertIsNotNone(row["nominal_capacity"])

    def test_dates_and_cancellations(self):
        data = list(sd.calendar_audit())
        self.assertEqual([(r["campus_count"], r["planned_count"]) for r in data], [(20, 18), (29, 26), (19, 18)])
        self.assertEqual(data[1]["campus_only"], {"2026-10-28": "midterm", "2026-11-20": "canceled",
                                                "2026-11-25": "canceled"})
        self.assertTrue(all(not r["only_on_course_plan"] for r in data))
        self.assertTrue(all("unexplained" not in r["campus_only"].values() for r in data))
        self.assertEqual(sum(e["role"] == "scheduled" for e in sd.events()), 62)
        self.assertEqual([(e["date"], e["start"]) for e in sd.events() if e["role"] == "final"],
                         [("2026-12-08", "08:00"), ("2026-12-11", "08:00"), ("2026-12-10", None)])


if __name__ == "__main__":
    unittest.main()
