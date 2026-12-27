from unittest import TestCase

from . import hoya_links as m


class GeorgetownLinks(TestCase):
    def test_catalog_denominator(self):
        courses = {r["course"]: r for r in m.course_rows()}
        self.assertEqual(len(courses), 38)
        self.assertEqual(sum(r["page_count"] == 0 for r in courses.values()), 5)
        self.assertEqual(sum(r["page_count"] for r in courses.values()), 348)
        for key in (m.MICRO, m.MACRO, m.BOTH):
            ab, = [r for r in courses[key]["catalog_refs"] if r["name"] == "Economics, AB"]
            self.assertTrue(ab["program_id"])
            self.assertTrue(ab["context"])
        self.assertEqual(len(list(m.progress_rows())), 2)

    def test_totals_can_hide_assignment_shortages(self):
        lectures = {"00011": 6, "00012": 4}
        sections = {"00021": ["00011", 2], "00022": ["00011", 2], "00023": ["00012", 6]}
        v = m.paired_capacity(lectures, sections)
        self.assertTrue(v["totals_equal"])
        self.assertEqual(v["max_pairs_ignoring_other_constraints"], 8)
        self.assertEqual(v["min_unpaired_lecture_seats"], 2)
        self.assertEqual(v["min_excess_group_seats"], 2)
        sections["00023"] = ["00012", 4]
        sections["00022"] = ["00011", 4]
        self.assertEqual(m.paired_capacity(lectures, sections)["max_pairs_ignoring_other_constraints"], 10)

    def test_unknowns_rejected(self):
        for s in ({"22222": ["11111", None]}, {"22222": ["11111", True]},
                  {"11111": ["11111", 1]}, {"22222": ["33333", 1]}, {"123": ["11111", 1]}):
            with self.assertRaises(ValueError):
                m.paired_capacity({"11111": 2}, s)
        d = m.read(m.FILE)
        d["facts"]["ta"]["observed_people"] = 20
        d["sources"]["ta"]["selected_sha256"] = m.digest(d["facts"]["ta"])
        with self.assertRaisesRegex(ValueError, "Unknown actual"):
            m.validate(d)
