import unittest

from . import bu_engineering as e
from ..common import digest


class TestBuEngineering(unittest.TestCase):
    def test_history(self):
        self.assertEqual([sum(dict(e.rows(y)).values()) for y in e.YEARS],
                         [1341, 1416, 1488, 1536, 1594, 1662, 1720, 1765, 1742, 1625])
        self.assertEqual(dict(e.rows(e.YEARS[0]))[e.OTHER], 30)
        self.assertNotIn(e.OTHER, dict(e.rows()))
        self.assertEqual(dict(e.rows()), dict(zip(e.PROGRAMS, [538, 343, 129, 542, 73])))
        self.assertEqual(len(list(e.progress_rows())), 10)
        with self.assertRaises(ValueError):
            e.rows("2026-27")

    def test_transfers(self):
        self.assertEqual([e.movement(y)["net"] for y in e.YEARS], [0, 11, 0, -8, 5, 29, 41, 20, 58, 9])
        last = e.movement()
        self.assertIsNone(last["course_demands"])
        self.assertIsNone(last["in_chart"]["IUTs from SEP"])
        self.assertEqual(last["in_agreed"], dict(zip(e.ENTRY[:3], [59, 0, 30])))
        conflict = e.movement("2019-20")
        self.assertEqual(conflict["in_total"], 150)
        self.assertEqual(conflict["in_table"]["Transfer Students"], 64)
        self.assertEqual(conflict["in_chart"]["Transfer Students"], 86)
        self.assertEqual(conflict["in_agreed"], dict(zip(e.ENTRY[:3], [None, 0, None])))
        self.assertIsNone(e.endpoints()["Seniors"]["pct"]["Undeclared"])

    def test_no_silent_fix(self):
        for key, label in (("table2_2", "IUTs other"), ("table2_3", "Withdrawals"),
                           ("midsemester_I_fig3_1_to_3_5", "Undeclared"), ("fig2_4", "Transfer Students")):
            d = e.read(e.FILE)
            d["facts"][key][label][-2] += 1
            d["sources"]["upo"]["selected_sha256"] = digest(d["facts"])
            with self.assertRaises(ValueError):
                e.validate(d)
