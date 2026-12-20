import unittest
from collections import Counter

from . import course_cases as c


class CourseCaseTests(unittest.TestCase):
    def test_coverage(self):
        self.assertEqual([row["coverage"]["timed"] for row in c.progress_rows()], [13, 18, 8, 7, 7, 22, 35])
        for sid in c.SCHOOLS:
            for entry in [*c.events(sid), *c.meetings(sid)]:
                self.assertIn(sid + "/", entry["source"])
                self.assertEqual(entry["term"], "2026-fall")
                self.assertIsNone(entry["verified_eligibility"])
                self.assertIsNone(entry["seat_available"])
                self.assertIsNone(entry["room_capacity"])
                self.assertIsNone(entry["section_max"])

    def test_bc(self):
        rows = list(c.meetings(c.BC))
        self.assertEqual(len({r["public_section_label"] for r in rows}), 13)
        self.assertEqual((rows[5]["start"], rows[5]["end"]), ("12:00", "13:15"))
        self.assertTrue(all(r["status"] == "Offered" for r in rows))
        self.assertEqual(c.evaluate_conditions(c.BC, "MKTG 1021", passed=["MCAC 1021"])["condition"], "supported")
        self.assertNotEqual(c.evaluate_conditions(c.BC, "MKTG 1021")["condition"], "supported")

    def test_cmu(self):
        rows = list(c.meetings(c.CMU))
        self.assertEqual([r["section"] for r in rows if r["component"] == "recitation"],
                         list("ABCDEFGHIJKLMN"))
        self.assertNotIn("F", "".join(r["days"] for r in rows))
        self.assertEqual([r["days"] for r in c.events(c.CMU) if r["activity"] != "final"], ["F"] * 5)
        self.assertEqual([r["alias"] for r in rows if r["alias"]], ["15-513"])
        self.assertEqual(c.evaluate_conditions(c.CMU, "15-122", passed=["AP CSA=5"])["condition"], "supported")

    def test_harvard(self):
        rows = list(c.meetings(c.HU))
        self.assertEqual({r["date"] for r in rows if r["days"] == "F"},
                         {"2026-09-04", "2026-09-11", "2026-10-16"})
        self.assertTrue(all(r["first"] == r["last"] == r["date"] for r in rows))
        normal, concurrent = c.cs50_paths()
        self.assertTrue(concurrent["regular_section"])
        self.assertIsNone(normal["assigned_section"])
        self.assertEqual([q["date"] for q in normal["quizzes"]], [q["date"] for q in concurrent["quizzes"]])
        self.assertEqual([q["start"] for q in concurrent["quizzes"]], ["18:00"] * 3)
        self.assertEqual([q["start"] for q in normal["quizzes"]], ["09:00"] * 3)
        self.assertFalse(set(q["date"] for q in normal["quizzes"]).intersection(r["date"] for r in rows))
        self.assertEqual(len(list(c.deadlines())), 13)
        self.assertEqual(len(c.metadata(c.HU)["rules"]["section_windows_tentative"]), 10)

    def test_texas(self):
        by_number = Counter(r["registration_key"] for r in c.meetings(c.UT))
        self.assertEqual(by_number, {"58605": 2, "58610": 2, "58625": 2, "58630": 2})
        finals = {k: e["date"] for e in c.events(c.UT) if e["activity"] == "final" for k in e["sections"]}
        self.assertEqual(set(finals), set(by_number))
        self.assertEqual(finals["58630"], "2026-12-11")
        self.assertEqual(finals["58605"], "2026-12-12")
        self.assertTrue(all(e["start"] is None for e in c.events(c.UT) if e["activity"] == "midterm"))

    def test_vanderbilt_and_virginia(self):
        self.assertEqual([(r["section"], r["mhs_concentrations"]) for r in c.meetings(c.VU)
                          if r["mhs_concentrations"]], [("11", ["E"])])
        self.assertTrue(all(r["english_credit"] for r in c.meetings(c.VU)))
        rows = [r for r in c.meetings(c.UVA) if r["timezone"] == "America/Chicago"]
        self.assertEqual([(r["course"], r["online"], r["start"]) for r in rows], [("KICH 1010/5101", True, "15:00")])

    def test_wisconsin(self):
        rows = list(c.meetings(c.UW))
        self.assertEqual(sum(r["communication_b"] for r in rows), 6)
        self.assertEqual([(r["section"], r["timed"]) for r in rows if r["warning"] == "missing_days"],
                         [("301", False)])
        self.assertEqual(len({r["heading"] for r in rows if r["course"] == "LITTRANS 247"}), 2)
        self.assertEqual([r["online"] for r in rows if r["course"] == "LITTRANS 326"], [None, True])
        with self.assertRaises(ValueError):
            c.evaluate_conditions(c.UW, "LITTRANS 276")
        self.assertEqual(c.evaluate_conditions(c.UW, "LITTRANS 276", heading=14,
                                              communication_a=True)["condition"], "supported")
        self.assertEqual(c.evaluate_conditions(c.UW, "LITTRANS 270", heading=11,
                                              active=["GERMAN 302"])["condition"], "listed_exclusion")


if __name__ == "__main__":
    unittest.main()
