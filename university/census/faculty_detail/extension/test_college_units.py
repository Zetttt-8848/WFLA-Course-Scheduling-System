import unittest

from . import college_units as u


class UniversityUnits(unittest.TestCase):
    def test_georgetown(self):
        rows = u.rows(u.GT)
        self.assertEqual(sum(r["undergraduate"] for r in rows), 7908)
        self.assertEqual([r["undergraduate"] for r in rows if "Qatar" in r["unit"]], [537])
        self.assertEqual(len(u.rows(u.GT, all_units=True)), 11)
        self.assertTrue(all(r["graduate"] is None for r in rows if "Qatar" in r["unit"]))

    def test_notre_dame(self):
        self.assertEqual(sum(r["undergraduate"] for r in u.rows(u.ND)), 6793)
        self.assertEqual(sum(r["approximate"] for r in u.rows(u.ND)), 1)
        summary = u.validate(u.read(u.FILE))[u.ND]
        self.assertEqual(summary["unitemized_approximate"], 2141)
        self.assertEqual(summary["control_or_subtotal_minus_cds"], -16)
        self.assertIsNone(summary["year_by_unit"])
        self.assertEqual(len(list(u.progress_rows())), 2)

    def test_changed_total(self):
        d = u.read(u.FILE)
        d["facts"][u.ND]["undergraduate_control_in_source"] = 8950
        d["sources"][u.ND]["selected_sha256"] = u.digest(d["facts"][u.ND])
        with self.assertRaises(ValueError):
            u.validate(d)
