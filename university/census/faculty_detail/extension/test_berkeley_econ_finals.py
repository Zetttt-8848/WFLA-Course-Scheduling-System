import unittest
from . import berkeley_econ_finals as f


class FinalGroups(unittest.TestCase):
    def test_common(self):
        self.assertEqual(f.guide_group("ECON 140", "MW", 1110), 3)
        self.assertEqual(f.guide_group("ECON 140", "TR", 930), 3)
        self.assertEqual(f.guide_group("ECON 101A", "W", 1020), 19)
        self.assertEqual(f.guide_group("ECON 101A", "TR", 930), 20)
        self.assertIsNone(f.guide_group("ECON 101A", "TF", 930))
        templates = f.historical_slot_guidelines()
        self.assertEqual(len(templates), 11)
        self.assertTrue(all(r["exam_approved"] is None for r in templates))
        self.assertEqual({r["fall_2026_guideline"]["group"] for r in templates if r["course"] == "ECON 140"}, {3})

    def test_posted(self):
        rows = {r["course"]: r for r in f.course_rows()}
        self.assertEqual(len(rows), 27)
        self.assertIsNone(rows["ECON 191"]["posted"])
        self.assertEqual(len(rows["ECON 134"]["posted"]["rooms"]), 3)
        self.assertEqual(rows["ECON 100A"]["posted"]["rooms"], ["RSF Fieldhouse", "Dwinelle 145"])
        self.assertEqual(len(f.pair_rows()), 8)
        self.assertTrue(all(r["posted_overlap"] is False for r in f.pair_rows()))
        self.assertEqual(sum(r["overlap"] is None for r in f.conflicts()), 26)
        self.assertEqual(len(list(f.progress_rows())), 1)

    def test_reject_changed(self):
        d = f.read(f.FILE)
        d["lectures"]["21852"]["observation"]["labels"] = []
        with self.assertRaises(ValueError):
            f.validate(d)
        with self.assertRaises(ValueError):
            f._posted(["TUE, DECEMBER 14TH 03:00 pm - 06:00 pm Pimentel 1"])
        with self.assertRaises(ValueError):
            f._posted(["MON, DECEMBER 14TH 03:00 pm - 06:00 pm Pimentel 1 Pimentel 1"])
