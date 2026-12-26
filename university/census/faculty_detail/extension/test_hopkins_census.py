from unittest import TestCase

from ..common import digest
from . import hopkins_census as m


class HopkinsBS(TestCase):
    def test_complete_scope(self):
        rows = list(m.rows())
        self.assertEqual(len(rows), 97*4)
        self.assertEqual(len(list(m.progress_rows())), 12)
        self.assertEqual(len({(r["term"], r["program_id"], r["class_label"]) for r in rows}), len(rows))
        self.assertEqual(sum(r["usable_count"] is not None for r in rows), 372)
        self.assertEqual(sum(r["printed_dash"] for r in rows), 3)
        self.assertFalse(any(r["name"] == "Biomedical Engineering" and r["term"] == "Fall 2019" for r in rows))
        self.assertEqual({r["name"] for r in rows if r["first_major_only"]}, {"Computer Science"})
        latest = [r for r in rows if r["term"] == "Fall 2025"]
        self.assertEqual(len(latest), 40)
        self.assertEqual(sum(r["usable_count"] for r in latest), 1796)
        self.assertTrue(all(r["requests"] is r["transfer"] is r["entry_year"] is None for r in latest))

    def test_independent_fall_and_annual_vintages(self):
        compare = {r["ay_start"]: r for r in m.compare_cs()}
        self.assertEqual([k for k, v in compare.items() if v["identical"] is True], [2024, 2025])
        self.assertEqual(sum(v["identical"] is False for v in compare.values()), 7)
        self.assertEqual((compare[2023]["fall_total"], compare[2023]["ay_total"],
                          compare[2023]["ay_sum_minus_total"]), (515, 449, 105))
        self.assertEqual((compare[2026]["fall_total"], compare[2026]["ay_total"]), (None, 363))

    def test_preserve_missing_and_inconsistent_values(self):
        for y in ("Fall 2018", "Fall 2019"):
            data = m.read(m.FILE)
            pid, = [p for p, name in m.IDS.items() if name == "Civil Engineering"]
            row, = [r for r in data["facts"][pid]["rows"] if r["term"] == y]
            if y == "Fall 2018":
                row["printed"][0] = "0"
            else:
                row["total"] = 20
            data["sources"][pid]["selected_sha256"] = digest(data["facts"][pid])
            with self.assertRaises(ValueError):
                m.validate(data)
