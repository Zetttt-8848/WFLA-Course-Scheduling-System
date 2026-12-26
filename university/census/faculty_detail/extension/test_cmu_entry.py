from unittest import TestCase

from ..common import digest
from . import cmu_entry as m


class TestCmuEntry(TestCase):
    def test_exclusive_b1(self):
        rows = list(m.rows())
        self.assertEqual(len(rows), 10)
        self.assertEqual(sum(r["headcount"] for r in rows), 7780)
        self.assertEqual(sum(r["headcount"] for r in rows if r["campus"] == "Doha"), 145)
        self.assertEqual(sum(r["headcount"] for r in rows if r["campus"] is None), 5770)
        self.assertEqual(next(m.progress_rows())["coverage"]["transfer_enrolled_separate_flow"], 53)

    def test_wrong_scope_rejected(self):
        for k, key, value in [("B", "b2_totals", [2010, 7714, 7780]),
                              ("B", "undergraduate", [7603, 230]),
                              ("C", "b1_c1_components_match", True), ("D", "campus", "Pittsburgh")]:
            d = m.read(m.FILE)
            d["facts"][k][key] = value
            d["sources"][k]["selected_sha256"] = digest(d["facts"][k])
            with self.assertRaises(ValueError):
                m.validate(d)

    def test_duplicate_rows_and_missing_cells_rejected(self):
        for line in ("Total 1 2", "Total 1 2 3 4", "Total 1 2 3 Total 4 5 6"):
            with self.assertRaises(ValueError):
                m._nums(line, "Total", 3)
