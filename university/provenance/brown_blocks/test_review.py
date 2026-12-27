"""Preserve time-pattern and enrollment denominators across policy changes."""

from unittest import TestCase
from unittest.mock import patch

from . import review
from .policy import GRID, LOOKUP, kind, overlaps, repeat, room_notice, screen, target_rule
from .report import markdown
from .review import HERE, NONE, build, load, parse, progress_rows


class BrownReviewTests(TestCase):
    def test_conservation(self):
        x = build()
        self.assertEqual(x["archive"], dict(crns=57, weekly_positions=116))
        self.assertEqual(x["in_scope"], dict(crns=42, weekly_positions=91))
        self.assertEqual(x["by_level"]["graduate"], dict(crns=15, weekly_positions=25))
        self.assertEqual(x["by_level"]["undergraduate"], dict(crns=11, weekly_positions=30))
        self.assertEqual(x["by_level"]["mixed"], dict(crns=31, weekly_positions=61))
        self.assertEqual(x["original_grid"], dict(crns=31, weekly_positions=74))
        self.assertEqual(x["expanded_grid"], dict(crns=40, weekly_positions=87))
        self.assertEqual(x["by_type"]["off_grid"], dict(crns=2, weekly_positions=4))
        self.assertEqual(x["distinct"], dict(standard=12, seminar=3))
        for key, total in x["in_scope"].items():
            self.assertEqual(total, sum(v[key] for v in x["by_type"].values()))
        self.assertEqual(sum(x["frequencies"].values()), 42)
        self.assertEqual(x["labels_missing_limit"], 9)
        self.assertIsNone(x["early_reuse_verified"])

    def test_weekly_clocks_and_overlaps(self):
        self.assertEqual(len(GRID), len(LOOKUP))
        self.assertEqual(len(GRID), 20)
        self.assertEqual(GRID["U"], ("TR", "16:00", "17:20"))
        self.assertEqual(GRID["AB"], ("MW", "08:30", "09:50"))
        self.assertEqual(kind("AB"), "standard")
        self.assertFalse(overlaps(GRID["U"], ("T", "17:20", "18:30")))
        self.assertFalse(overlaps(GRID["U"], ("M", "16:00", "18:30")))
        x = build()["crosschecks"]
        self.assertEqual(x["CSCI1420"]["overlapping_patterns"], ["P", "Q"])
        self.assertEqual(x["CSCI1670"]["overlapping_patterns"], ["M", "N"])
        self.assertEqual(x["CSCI1715"]["overlapping_patterns"], ["AB", "B", "C"])
        self.assertEqual(x["CSCI1250"]["overlapping_patterns"], ["E", "F"])
        self.assertEqual(x["CSCI1950-N"]["block"], "L")
        self.assertEqual(x["CSCI1715"]["block"], "off_grid")

    def test_u_size_and_role(self):
        self.assertEqual(target_rule("U", 39), "outside_standard")
        self.assertEqual(target_rule("U", 40), "clarify_boundary")
        self.assertEqual(target_rule("U", 41), "within_standard")
        self.assertEqual(target_rule("T", 40), "within_standard")
        course = build()["crosschecks"]["CSCI1420"]
        self.assertEqual(course["max_seats"], "60 Full")
        self.assertIsNone(course["target"])
        self.assertIn("target_missing", course["policy"]["unresolved"])
        self.assertIn("confirm_nonvoting_guidance", course["policy"]["advisory"])
        self.assertEqual(screen(block="U", voting_member=True)["screen_blocks"], [])
        self.assertIn("protected_meeting", screen(block="U", voting_member=True,
                                                 protected_meeting_conflict=True)["screen_blocks"])
        with self.assertRaises(ValueError):
            screen(block="P", voting_member=False, protected_meeting_conflict=True)
        with self.assertRaises(ValueError):
            screen(block="U", target=True)
        with self.assertRaises(ValueError):
            screen(block="U", room_capacity=-1)
        with self.assertRaises(ValueError):
            screen(block="X")

    def test_order(self):
        self.assertTrue(repeat("A", list("ABCDEFGHIJK") + ["M", "Q", "off_grid"]))
        self.assertFalse(repeat("A", list("ABCDEFGHIJK") + ["AB"]))
        self.assertTrue(repeat("AB", list("ABCDEFGHIJ") + ["AB", "AB"]))
        self.assertTrue(repeat("M", list("MNAB")))
        self.assertFalse(repeat("N", list("MQN")))
        self.assertFalse(repeat("P", list("MN")))
        self.assertTrue(screen(block="A", early_reuse=True)["exception_route"])
        with self.assertRaises(ValueError):
            repeat("off_grid", [])

    def test_department_exception(self):
        proposal = dict(block="off_grid", approved_limit=20, room_capacity=25, in_room=20,
                        department_controlled=True, limit_enforced=True)
        self.assertEqual(screen(**proposal)["screen_blocks"], [])
        self.assertIsNone(screen(**proposal)["permission_verified"])
        self.assertIn("department_space_required",
                      screen(**{**proposal, "department_controlled": False})["screen_blocks"])
        self.assertIn("exception_limit_breached", screen(**{**proposal, "in_room": 21})["screen_blocks"])
        self.assertIn("physical_overflow", screen(**{**proposal, "in_room": 26})["screen_blocks"])
        self.assertIn("limit_above_capacity", screen(**{**proposal, "approved_limit": 26})["screen_blocks"])
        r = build()
        p = r["crosschecks"]["CSCI1250"]["policy"]
        self.assertEqual(set(p["unresolved"]), {"approved_limit", "room_control", "limit_enforcement"})
        self.assertIsNone(p["room_booking_verified"])
        self.assertEqual(r["room_missing"], 40)
        self.assertEqual(r["known_matches"], 0)
        rooms = r["room_comparisons"]
        self.assertEqual(rooms["CSCI1250"]["capacity_minus_posted"], 5)
        self.assertEqual(rooms["CSCI0111-E"]["capacity_minus_posted"], 16)
        for row in rooms.values():
            self.assertIsNone(row["known_available_seats"])

    def test_closure_identity_and_time(self):
        rs = load()[0]["rooms"]
        self.assertEqual(room_notice(rs, "2026-spring", "BH 166")["identity"], "named")
        self.assertEqual(room_notice(rs, "2026-spring", "BH 168")["evidence"], "spring_closure")
        self.assertEqual(room_notice(rs, "2026-fall", "BH 155")["identity"], "range_match")
        self.assertEqual(room_notice(rs, "2027-spring", "BH 165")["evidence"], "planned_hold")
        for room in ("BH 156", "BH 162", "BH 164", "CIT 316", "Barus 166", None):
            self.assertIsNone(room_notice(rs, "2026-fall", room)["withhold"])
        self.assertIsNone(room_notice(rs, "2027-fall", "BH 166")["withhold"])
        self.assertIn("withheld_from_candidates", screen(block="C", withhold_room=True)["screen_blocks"])
        with self.assertRaises(ValueError):
            room_notice({**rs, "count_in_range": 11}, "2026-spring", "BH 155")

    def test_calendar(self):
        u = build()["u_dates"]
        self.assertEqual((len(u["before_optional_reading"]), len(u["full_calendar"])), (23, 25))
        self.assertEqual(u["nominal_intersection"], ["2026-10-06", "2026-12-01"])
        self.assertNotIn("2026-11-03", u["full_calendar"])
        self.assertNotIn("2026-11-26", u["full_calendar"])
        self.assertIsNone(u["actual_conflicts"])

    def test_tamper(self):
        _, cs, _, _ = load()
        cs["sections"]["csci1420"]["grid"][0][0] = "Monday"
        with self.assertRaises(ValueError):
            parse(cs)
        original = review.read
        with patch.object(review, "read", side_effect=lambda f: cs if f.name == "brown-fall.json" else original(f)):
            with self.assertRaises(ValueError):
                build()

    def test_reference_only(self):
        report = build()
        row, = progress_rows()
        self.assertFalse(report["holdout_eligible"])
        for r in (row, report):
            self.assertEqual(r["status"], "reference_only")
            self.assertEqual(r["evidence_type"], "real_partial")
            for k in NONE:
                self.assertIsNone(r[k])
        generated = markdown(report)
        for source in load()[0]["sources"].values():
            self.assertIn(source["url"], generated)
        self.assertEqual(generated, (HERE / "README.md").read_text("utf8"))
