from unittest import TestCase

from ..common import digest
from . import rice_abet as m


class RiceABETTest(TestCase):
    def test_by_major(self):
        rows = list(m.rows())
        self.assertEqual(m.check_catalog(), 6)
        self.assertEqual(len(set((v["term"], v["program_id"]) for v in rows)), 30)
        self.assertEqual(len(list(m.progress_rows())), 5)
        self.assertEqual([v["count"] for v in rows if v["term"] == "Fall 2026"], [86, 88, 48, 147, 23, 304])
        self.assertTrue(all(v["course_requests"] is v["standing"] is None for v in rows))

    def test_no_degree_or_term_shift(self):
        for key in ("degree", "term", "total"):
            data = m.read(m.FILE)
            f = data["facts"]
            values = f["bs_enrollments"]
            if key == "degree":
                values["BA Mechanical Engineering"] = values.pop("Mechanical Engineering")
            elif key == "term":
                values["Civil Engineering"].reverse()
            else:
                f["campus_total"] = 696
            data["sources"]["registrar"]["selected_sha256"] = digest(f)
            with self.assertRaises(ValueError):
                m.validate(data)
