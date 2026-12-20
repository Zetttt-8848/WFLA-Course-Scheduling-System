from copy import deepcopy
import unittest

from . import northwestern as nw


class TestRegistration(unittest.TestCase):
    def setUp(self):
        self.doc = nw.read(nw.FILE)

    def test_orientation_and_off_diagonal(self):
        snapshots = nw.validate(self.doc)
        self.assertEqual(len(list(nw.progress_rows())), 6)
        self.assertEqual(snapshots[0]["outside_home_school"], 32999)
        grid = self.doc["facts"]["cross"]
        self.assertEqual(grid["counts"][2][5], 9366)
        self.assertEqual((grid["percent_of_column"][2][5], grid["percent_of_row"][2][5]), ("32.7", "13.8"))
        self.assertEqual(grid["counts"][5][2], 4085)
        self.assertEqual(grid["total"], 113235)
        self.assertEqual(sum(self.doc["controls"]["cross"]["row_off_diagonal"]), 32999)

    def test_incompatible_column_shares(self):
        bad = deepcopy(self.doc["facts"]["cross"])
        bad["percent_of_column"][2][5] = "13.8"
        with self.assertRaises(ValueError):
            nw.reconcile_cross(bad)

    def test_separate_forecast(self):
        d = self.doc["facts"]["econ"]
        year = d["years"]["2025-26"]
        self.assertEqual(year["annual"]["Total"], 5125)
        self.assertEqual(d["annual_forecast_2025_26"], 5030)
        self.assertEqual(year["Spring"]["159"], [0, 0])
        self.assertNotIn("101", year["Spring"])
        self.assertEqual(year["Spring"]["310-1"], [220, 1])
        self.assertEqual(year["Fall"]["201"], [389, 2])
        self.assertEqual(self.doc["controls"]["econ"]["years"]["2025-26"]["annual_offerings"], 71)
        year["Winter"]["202"][0] += 1
        with self.assertRaises(ValueError):
            nw.reconcile_econ(d)
