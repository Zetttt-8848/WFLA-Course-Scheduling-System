"""Source, role, room, academic rule and non-disclosure checks."""

from unittest import TestCase

from ..relocations.review import NONE
from .ledger import load, reconstruct
from .places import crosswalk
from .public import HERE, parse
from .report import markdown
from .review import build, observed_rows, progress_rows
from .rules import phase_one, term_observations


def fixture():
    return """Class Schedule Listing Sections Found
<th CLASS="ddtitle" scope="colgroup" ><a href="?term_in=202608&amp;crn_in=99999">Demo - 99999 - MATH 1551 - X</a></th>
Associated Term: Fall 2026
Registration Dates: No dates available
Levels: Graduate Semester, Undergraduate Semester
Georgia Tech-Atlanta * Campus
Studio* Schedule Type
2.000 Credits
<table CLASS="datadisplaytable">
<caption>Scheduled Meeting Times</caption>
<tr><td>Class</td><td>9:30 am - 10:20 am</td><td>MW</td><td>Skiles 171</td>
<td>Aug 24, 2026 - Dec 17, 2026</td><td>Studio*</td><td>OMITTED</td></tr>
<tr><td>Class</td><td>5:00 pm - 6:15 pm</td><td>F</td><td>TBA</td>
<td>Aug 24, 2026 - Dec 17, 2026</td><td>Common Exam*</td><td>OMITTED</td></tr>
</table>""".replace("?term_in", "bwckschd.p_disp_detail_sched?term_in")


class OscarTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.x = build()
        cls.rows = observed_rows()

    def test_reader_boundary(self):
        r = parse(fixture(), "1551", extended=True)["99999"]
        self.assertIsNone(r["registration"])
        self.assertNotIn("OMITTED", str(r))
        self.assertEqual(r["meetings"][0]["place"], "002|171")
        self.assertEqual(r["meetings"][1]["kind"], "common_exam")
        self.assertEqual(r["meetings"][1]["slot"], ["17:00", "18:15"])
        for source in [fixture().replace("Fall 2026", "Fall 2025"), fixture().replace("202608", "202508"),
                       fixture() + fixture(), fixture().replace("MATH 1551", "MATH 1552")]:
            with self.assertRaises(ValueError):
                parse(source, "1551")

    def test_reconstruct_both_versions(self):
        a = self.x["listings"]
        self.assertEqual(self.x["course_count"], self.x["identical_response_bytes"])
        self.assertEqual((self.x["course_count"], len(self.rows), a["previously_listed"]), (41, 405, 400))
        self.assertEqual(a["campuses"], dict(atlanta=382, lorraine_ug=12, study_abroad=4, video=7))
        self.assertEqual(sum(a["campuses"].values()), len(self.rows))
        self.assertEqual({r["crn"] for r in a["listing_only"]},
                         {"87940", "87941", "93445", "95647", "95649"})
        self.assertEqual(a["levels_including_ug"], 405)
        self.assertEqual(a["broad_ug_field_and_graduate_label"], 16)

    def test_ledger_corruption(self):
        d = load()
        d["fields"]["credits"][0][1].pop()
        with self.assertRaisesRegex(ValueError, "field group"):
            reconstruct(d)
        d = load()
        d["sources"]["1551"]["basic"]["digest"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "digest"):
            reconstruct(d)

    def test_unresolved_roles(self):
        c = self.x["listings"]["comparison"]
        self.assertEqual(c["roles"], dict(match=185, different=106, not_classified=97, unresolved=12))
        self.assertEqual(c["differing_roles_by_number"], {"1551": 31, "1553": 59, "2550": 16})
        self.assertEqual(self.rows["89441"]["kind"], "studio")
        self.assertEqual(self.rows["89442"]["credits"], "0.000")
        self.assertEqual(self.rows["88610"]["campus"], "study_abroad")
        self.assertEqual(self.rows["88611"]["kind"], "studio")
        self.assertEqual(self.rows["90787"]["section"], "UG")

    def test_multiple_times(self):
        all_times = list(term_observations(self.rows))
        self.assertEqual(len(all_times), 442)
        self.assertEqual(sum(t["recurrence"] == "assessment_window" for t in all_times), 36)
        self.assertTrue(all(t["active_dates"] is None for t in all_times))
        self.assertEqual(self.x["listings"]["exam_rooms_unknown"], 36)
        self.assertEqual([t["days"] for t in all_times if t["crn"] == "92839"], ["T", "R"])
        self.assertEqual(self.x["listings"]["comparison"]["clocks"],
                         dict(match=388, both_unknown=9, department_only=2, different=1))

    def test_additional_room_observations(self):
        d = reconstruct(load())
        self.assertEqual(d["95000"]["meetings"][0]["place"], "other")
        self.assertEqual(len(crosswalk(d)), 20)
        self.assertEqual(self.rows["95000"]["meetings"][0]["place"], "041|202")
        self.assertEqual(self.rows["84584"]["meetings"][0]["place"], "057|126")
        self.assertEqual(self.x["listings"]["comparison"]["places"],
                         dict(match=363, both_unknown=21, asterisk=2, different=14))

    def test_credit_window(self):
        a = ["89438", "89439"]
        b = ["86576", "84172"]
        c = ["86565", "84158"]
        def rule(refs, phase="phase_i"):
            return phase_one(self.rows, refs, phase, complete=True)
        self.assertEqual(rule(a + b)["state"], "specified_exception")
        self.assertEqual(rule(a + b)["registration_credits"], "6.000")
        self.assertEqual(rule(b)["state"], "within_credit_limit")
        self.assertEqual(rule(a + c)["state"], "exceeds_credit_limit")
        self.assertEqual(rule(a + b + c)["state"], "exceeds_credit_limit")
        self.assertEqual(rule(a + c, "all_phase_ii_open")["state"], "credit_limit_lifted")
        self.assertEqual(rule(a + c, "transition")["state"], "undetermined")
        self.assertEqual(phase_one(self.rows, a + b, "phase_i")["state"], "undetermined")
        self.assertEqual(rule(["95647"])["state"], "undetermined")
        self.assertIsNone(rule(a + b)["eligible"])
        for refs in [a + a, ["99999"]]:
            with self.assertRaises(ValueError):
                rule(refs)

    def test_boundaries(self):
        (row,) = progress_rows()
        for k in NONE:
            self.assertIsNone(row[k])
            self.assertIsNone(self.x[k])
        self.assertFalse(self.x["holdout_eligible"])
        for item in self.rows.values():
            for key in ("section_limit", "requests", "campus_eligible", "room_service"):
                self.assertIsNone(item[key])
        for name in ("design.json", "ledger.json", "places.json", "README.md"):
            self.assertNotIn("@", (HERE / name).read_text("utf8"))
        self.assertEqual(markdown(self.x), (HERE / "README.md").read_text("utf8"))
