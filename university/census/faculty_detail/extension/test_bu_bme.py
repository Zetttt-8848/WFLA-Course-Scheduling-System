import unittest

from ..common import digest
from . import bu_bme as b


class TestBuBme(unittest.TestCase):
    def test_nonoverlap(self):
        for year, students, engineering in zip(b.TERMS, (573, 628, 539, 588, 602), (1536, 1662, 1612, 1726, 1752)):
            cells = b.rows(year)
            self.assertEqual(len({(level, unit) for level, unit, _ in cells}), 8)
            self.assertEqual(sum(n for _, _, n in cells), engineering)
            self.assertEqual(sum(n for _, k, n in cells if k == "BME"), students)
        self.assertEqual(b.rows("2020-21")[:2], [("Freshman", "BME", 118), ("Freshman", "ENG less BME", 203)])
        rows = list(b.progress_rows())
        self.assertEqual(len(rows), 5)
        self.assertEqual(rows[2]["coverage"]["bme_and_eng_minus_upo"], [1, -13])
        self.assertIsNone(rows[-1]["coverage"]["bme_and_eng_minus_upo"])
        with self.assertRaises(ValueError):
            b.rows("2023-24")

    def test_no_assumed_teaching(self):
        self.assertIsNone(b.teaching("2014-15"))
        self.assertTrue(b.teaching("2016-17")["explicitly_taught"])
        self.assertEqual(b.teaching(), {"courses": 70, "primary_faculty": 42, "explicitly_taught": False,
                                        "student_credit_hours": 9939})
        self.assertIsNone(list(b.progress_rows())[-1]["coverage"]["undergraduate_only_sch"])

    def test_reject_mutations(self):
        for version, field, value in [("2021", "eng_total", 1625), ("2024", "year", "2023-24"),
                                      ("2022", "table_hash", ""), ("2015", "bme_total", 534)]:
            d = b.read(b.FILE)
            d["facts"][version][field] = value
            d["sources"][version]["selected_sha256"] = digest(d["facts"][version])
            with self.assertRaises(ValueError):
                b.validate(d)
