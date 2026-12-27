from unittest import TestCase

from . import nd_support_paths as m


class CourseMap(TestCase):
    def test_scope(self):
        rows = list(m.rows())
        self.assertEqual(len(rows), 30)
        self.assertEqual(len({tuple(r["program_ids"]) for r in rows}), 6)
        self.assertEqual(sum(r["required_operator"] == "or" for r in rows), 7)
        self.assertEqual(sum(len(r["options"]) for r in rows), 37)
        self.assertEqual(len(list(m.progress_rows())), 1)

    def test_legacy_is_not_a_replacement(self):
        rows = [r for r in m.rows() if "ACMS 20210" in r["displayed_options"]]
        self.assertEqual(len(rows), 3)
        for r in rows:
            self.assertEqual(r["original_grid_codes"], ["ACMS 20220"])
            legacy, current = r["options"]
            self.assertIsNone(legacy["half_credit_units"])
            self.assertIsNone(legacy["role"])
            self.assertEqual(legacy["partner_status"], "unknown")
            self.assertEqual(current["partner"], "ACMS 21220")

    def test_exact_departments_and_years(self):
        rows = list(m.rows())
        by_course = {opt["code"]: opt for r in rows for opt in r["options"]}
        self.assertEqual(by_course["MATH 20550"]["partner"], "MATH 22550")
        self.assertEqual(by_course["ACMS 20550"]["partner"], "ACMS 22550")
        self.assertEqual(by_course["BIOS 40411"]["partner"], "BIOS 42411")
        self.assertEqual(by_course["ACMS 20340"]["partner"], "ACMS 21340")
        self.assertEqual(by_course["ACMS 30440"]["prior_exact_matches"], ["MATH 20550"])
        for v in m.engineering_margins().values():
            self.assertIsNone(v["historical"]["year_2"])
            self.assertIsNone(v["current"]["years_2_to_4"])
