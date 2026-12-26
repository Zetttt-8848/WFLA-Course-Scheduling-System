from unittest import TestCase

from ..common import digest
from . import harvard_seas as m


class HarvardSEASTest(TestCase):
    def test_separate_class_and_degree_counts(self):
        rows = list(m.declaration_rows())
        self.assertEqual(len(list(m.progress_rows())), 7)
        self.assertEqual([v["declared"] for v in rows], [421, 404, 407, 427])
        self.assertEqual([v["class_year"] for v in rows], [2, 2, None, 2])
        self.assertIsNone(rows[-1]["computer_science"])
        self.assertEqual([v["three_group_difference"] for v in m.validate(m.read(m.FILE))[:4]], [6, 0, 0, None])
        self.assertEqual(rows[0]["engineering_includes_mechanical"], 52)

    def test_unresolved_year(self):
        rows = list(m.enrollment_rows())
        self.assertEqual(len(rows), 18)
        self.assertEqual([(r["source_label"], r["count"]) for r in rows if r["usable_count"] is None],
                         [("202-23", 34)])
        self.assertEqual([r["usable_count"] for r in rows if r["academic_year"] == "2025-26"], [85, 98, 55])
        self.assertTrue(all(r["class_years_combined"] == [2, 3, 4] and r["requests"] is None for r in rows))

    def test_ambiguous_or_derived_counts_rejected(self):
        for key in ("2026", "2029", "Electrical Engineering"):
            data = m.read(m.FILE)
            d = data["facts"][key]
            if key == "2026":
                d["computer_science"] = 188
            elif key == "2029":
                d["engineering"] += d["engineering_includes_mechanical"]
            else:
                d["published_labels_and_counts"][3][0] = "2022-23"
            data["sources"][key]["selected_sha256"] = digest(d)
            with self.assertRaises(ValueError):
                m.validate(data)
