from pathlib import Path
from shutil import copytree
import tempfile
import unittest

from . import records as r


class TestArchitecture(unittest.TestCase):
    def test_scope(self):
        data = r.verify()
        self.assertEqual(data["degree_minima"], {"arch": 125, "hist": 122, "uep": 122})
        self.assertEqual(len(list(r.support())), 3)
        self.assertTrue(all(tag == "evidence" for tag, _, _ in r.support()))
        self.assertTrue(all(d["source_sha256"] is None for d in r.sources()))
        programs = r.rules()
        self.assertIsNone(programs["arch"]["year_1"]["core_grade_explicit_on_this_page"])
        self.assertEqual(programs["hist"]["year_1"]["core_grade_explicit_on_this_page"], "C-")

    def test_distinct_dates(self):
        programs = r.rules()
        historic = programs["arch"]["historical_options"]
        self.assertEqual(historic["selection"]["year"], 2)
        self.assertEqual(programs["arch"]["post_selection"]["studio_units_each_term"], 6)
        self.assertTrue(historic["pre_professional"]["year3_fall_overlap_unresolved"])
        self.assertEqual(historic["design_thinking"]["studios"]["start"], {"year": 3, "season": "spring"})

    def test_thesis_is_alternative(self):
        options = list(r.thesis_windows())
        self.assertEqual([(p["year"], p["season"]) for p in options], [(4, "fall"), (4, "spring")])
        self.assertEqual(r.rules()["hist"]["thesis"]["choose"], 1)
        self.assertTrue(all(p["course"] == "ARH 4999" and p["units"] == 3 for p in options))

    def test_planning_thresholds(self):
        self.assertEqual(r.planning_thresholds(3.4, 3.4), "meets_floors_only")
        self.assertEqual(r.planning_thresholds(None, 3.39), "below")
        self.assertEqual(r.planning_thresholds(3.39, 3.8), "below")
        self.assertEqual(r.planning_thresholds(3.4, None), "unknown")
        with self.assertRaises(ValueError):
            r.planning_thresholds(3.8, float("nan"))

    def test_modified(self):
        with tempfile.TemporaryDirectory() as temp:
            path = copytree(r.RELEASE, Path(temp) / "data")
            p = path / "conditions.json"
            p.write_bytes(p.read_bytes().replace(b"ARH 4999", b"ARH 4998"))
            with self.assertRaises(ValueError):
                r.verify(path)
