from unittest import TestCase

from ..common import digest
from . import gss_support as m


class TestGssSupport(TestCase):
    def test_national_and_selected(self):
        status = list(m.progress_rows())
        self.assertEqual(len(status), 82)
        self.assertEqual({r["status"] for r in status}, {"reference_only"})
        for yr, expected in ((2024, (1695, 183286, 23383)), (2025, (1696, 182090, 23610))):
            selected = list(m.rows(yr))
            self.assertEqual(len({x["unitid"] for x in selected}), 41)
            self.assertEqual(len({x["gss_school_id"] for x in selected}), 58)
            self.assertEqual(len({x["gss_code"] for x in selected}), 91)
            self.assertEqual((len(selected), sum(x["covered_full_time"] for x in selected),
                              sum(x["primary_ta_support"] for x in selected)), expected)
            self.assertTrue(all(x["imputed"] is x["undergraduate_teaching_hours"] is None
                                for x in selected))

    def test_occupation_is_distinct(self):
        unknown = {x["school_id"] for x in m.comparison_2024() if x["ipeds_teaching_assistants"] is None}
        self.assertEqual(unknown, {"cmu.edu", "emory.edu", "upenn.edu"})
        self.assertEqual(sum(x["primary_ta_support"] for x in m.rows(2025, "cmu.edu")), 293)
        self.assertEqual(sum(x["primary_ta_support"] for x in m.rows(2025, "emory.edu")), 0)
        with self.assertRaises(ValueError):
            list(m.rows(2026, "cmu.edu"))

    def test_reject_duplicate_excess_or_national_mismatch(self):
        for mode in ("duplicate", "excess", "national"):
            data = m.read(m.FILE)
            f = data["facts"]["2024"]
            if mode == "duplicate":
                f["rows"].append(f["rows"][0])
            elif mode == "excess":
                f["rows"][0][-1] = f["rows"][0][-2] + 1
            else:
                f["national"]["support"][1] += 1
            data["sources"]["2024"]["selected_sha256"] = digest(f)
            with self.assertRaises(ValueError):
                m.validate(data)
