from unittest import TestCase

from ..common import digest
from . import abet_class as m


class TestAbetClass(TestCase):
    def test_keep_partial_years(self):
        rows = {(r["series"], r["year_label"]): r for r in m.rows()}
        self.assertEqual(len(rows), 45)
        cal = rows["caltech_me", "2024-25"]
        self.assertEqual((cal["seniors"], cal["sr_graduates"]), (None, 40))
        ny = rows["columbia_ee", "2026"]
        self.assertIsNone(ny["sophomores"])
        self.assertIsNone(ny["known_standing_sum"])
        self.assertEqual(ny["reported_total"], 133)
        self.assertTrue(rows["columbia_cheme", "2025-26"]["reported_at_start_of_year"])
        cbe = rows["princeton_cbe", "2026-27"]
        self.assertEqual(cbe["known_standing_sum"], 114)
        self.assertIsNone(cbe["degrees_awarded"])
        self.assertIsNone(cbe["reported_total"])
        self.assertTrue(all(x["first_year"] is None for x in rows.values()))

    def test_provenance_is_not_reclassified(self):
        data = m.read(m.FILE)
        data["sources"]["princeton_ece"]["kind"] = "official_html"
        with self.assertRaises(ValueError):
            m.validate(data)
        status = list(m.progress_rows())
        self.assertEqual(len({(r["school_id"], r["term"], r["scenario_id"]) for r in status}), 45)
        self.assertEqual(sum(r["coverage"]["evidence"] == "official_html" for r in status), 16)

    def test_reported_totals_not_repaired(self):
        for key in ("caltech_me", "columbia_ee"):
            data = m.read(m.FILE)
            data["facts"][key][0][1] += 1
            data["sources"][key]["selected_sha256"] = digest(data["facts"][key])
            with self.assertRaises(ValueError):
                m.validate(data)
