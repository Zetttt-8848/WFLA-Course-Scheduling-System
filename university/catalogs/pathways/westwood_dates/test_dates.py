from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from . import records, source


class AssessmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics = records.verify()
        cls.data = {c["course"]: c for c in records.catalog()}
        cls.tasks = {(e["course"], e["key"]): e for e in records.events()}

    def test_count_and_independent_scopes(self):
        self.assertEqual(self.metrics["events"], 39)
        self.assertEqual(self.metrics["course_days"], 36)
        self.assertEqual(len(self.tasks), 39)
        self.assertEqual(self.metrics, next(records.progress_rows())["coverage"])
        self.assertEqual(len(list(records.columns())), 5)
        self.assertEqual({c["course"] for c in records.columns()}, {"COM SCI 31", "COM SCI 111"})
        self.assertTrue(all(len(set(ref["eligible_codes"]).intersection(self.data)) == 1
                            and ref["calendar_year"] is None and ref["season"] == "fall" for ref in records.columns()))
        self.assertTrue(all(e["project_hours"] is None for e in self.tasks.values()))

    def test_calendar_dates_and_revisions(self):
        revised = {e["key"]: (e["superseded"][0], e["date"]) for e in self.tasks.values() if e.get("superseded")}
        self.assertEqual(revised, {"project_3_warmup": ("2026-10-21", "2026-10-23"),
                                   "project_4_part_1": ("2026-11-01", "2026-11-02"),
                                   "project_4_part_2": ("2026-11-04", "2026-11-05")})
        projects = [e for e in self.tasks.values() if e.get("availability_notice")]
        self.assertEqual(len(projects), 10)
        self.assertEqual(len({tuple(e["availability_notice"]["at"]) for e in projects}), 9)
        self.assertTrue(all(e["time"] == "23:00" for e in projects))
        self.assertEqual(source.due_date("Tuesday, October 6"), "2026-10-06")
        with self.assertRaises(ValueError):
            source.due_date("Monday, October 6")

    def test_precise_vs_unspecified(self):
        self.assertEqual(source.weight("0.25%"), 25)
        self.assertIsNone(source.weight(""))
        with self.assertRaises(ValueError):
            source.weight("3.001%")
        for c in self.data.values():
            self.assertEqual(sum(g["basis_points"] for g in c["weights"].values()), 10_000)
        self.assertEqual(self.tasks["COM SCI 111", "lab_4"]["weight_bp"], 800)
        self.assertIsNone(self.tasks["COM SCI 111", "lab_4"]["time"])
        self.assertIsNone(self.tasks["COM SCI 31", "project_7"]["weight_bp"])
        self.assertEqual(self.tasks["COM SCI 35L", "assignment_4"]["date"], "2026-11-05")
        self.assertEqual(self.tasks["COM SCI 35L", "assignment_4"]["reference"], "strictly_before")
        self.assertEqual(self.tasks["COM SCI 35L", "assignment_4"]["time"], "23:55")
        self.assertEqual(sum(s["known_weights_bp"] for s in records.daily() if s["course"] == "COM SCI 35L"), 3900)

    def test_exam_options_are_not_assigned_choices(self):
        final = self.tasks["COM SCI 31", "final"]["notice"]
        self.assertEqual(final["policy"], "assigned_group_no_free_choice")
        self.assertEqual(set(final), {"notice", "at", "intervals", "policy", "basis"})
        self.assertEqual({v["other"] for v in self.data["COM SCI 31"]["warnings"]}, {"MGMT 102A", "PHYSCI 5"})
        for key in ("midterm_1", "midterm_2", "final"):
            intervals = self.tasks["COM SCI 31", key]["notice"]["intervals"]
            self.assertEqual(len(intervals), 3)
            for a, b in intervals:
                self.assertEqual(datetime.strptime(b, "%H:%M") - datetime.strptime(a, "%H:%M"),
                                 timedelta(minutes=135 if key == "final" else 65))

    def test_class_to_exam_comparison(self):
        situations = list(records.midterm_cases())
        self.assertEqual(len(situations), 150)
        self.assertEqual(len({tuple(s["sections"]) for s in situations}), 25)
        for s in situations:
            self.assertIsNone(s["signup_confirmed"])
            self.assertEqual(s["weekly_if_regular_pattern"]["observed_minutes"], 545)
            self.assertEqual(s["base"]["observed_minutes"], 480)
            if s["exam"] == "midterm_1":
                self.assertEqual(s["next_day_selected_due"], ["project_3"])
            else:
                self.assertEqual(s["next_day_selected_due"], [])
        witness = next(s for s in situations if s["sections"] == ["1+1C", "1"] and s["end"] == "21:10")
        self.assertEqual(witness["minutes_to_first_observed_next_day"], 10*60 + 50)

    def test_portability(self):
        with TemporaryDirectory() as d:
            folder = Path(d)
            for f in records.RELEASE.iterdir():
                (folder / f.name).write_bytes(f.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
            self.assertEqual(records.verify(folder), self.metrics)
            with (folder / "events.json").open("ab") as f:
                f.write(b" ")
            with self.assertRaises(ValueError):
                records.verify(folder)


if __name__ == "__main__":
    unittest.main()
