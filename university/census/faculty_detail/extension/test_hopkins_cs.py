from unittest import TestCase

from ..common import digest
from . import hopkins_cs as m


class HopkinsComputerScienceTest(TestCase):
    def test_program_keys_and_latest_counts(self):
        self.assertEqual(m.check_catalog(), [m.BA, m.BS])
        rows = list(m.primary_rows())
        self.assertEqual(len(list(m.progress_rows())), 15)
        self.assertEqual(len(rows), 60)
        self.assertEqual([r["usable_count"] for r in rows[-4:]], [54, 74, 111, 124])
        self.assertTrue(all(v["program_id"] == m.BS and v["semester"] is v["requests"] is None for v in rows))

    def test_mismatch_is_not_reallocated(self):
        unusable = [v for v in m.primary_rows() if v["usable_count"] is None]
        self.assertEqual([v["count"] for v in unusable], [105, 154, 154, 141])
        self.assertEqual({v["term"] for v in unusable}, {"AY 2023-24"})
        self.assertTrue(all(r["sum_minus_published"] == 105 for r in unusable))

    def test_other_roles_have_no_years(self):
        rows = list(m.other_rows())
        self.assertEqual(len(rows), 45)
        self.assertEqual([v["count"] for v in rows[-3:]], [5, 117, 84])
        self.assertEqual([v["program_id"] for v in rows[-3:]], [m.BA, None, None])
        self.assertEqual([v["count"] for v in rows[-9:-3]], [None]*6)
        self.assertTrue(all(v["class_year"] is None for v in rows))

    def test_no_silent_edits(self):
        for key in ("blanks", "published", "false_semester"):
            data = m.read(m.FILE)
            facts = data["facts"]
            if key == "blanks":
                facts["other_all_years"][m.OTHER[1]][-2] = 0
            elif key == "published":
                facts["primary_bs"][m.PRIMARY][-4] = 554
            else:
                facts["census_semester"] = "Fall"
            data["sources"]["enrollment"]["selected_sha256"] = digest(facts)
            with self.assertRaises(ValueError):
                m.validate(data)
