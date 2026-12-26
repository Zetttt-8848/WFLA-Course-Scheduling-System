from unittest import TestCase
from unittest.mock import patch

from ..common import digest
from . import emory_term as m


class TestEmoryTerm(TestCase):
    def test_levels_and_service_years(self):
        rows = [r for r in m.rows() if r["term"] == "Fall 2024"]
        self.assertEqual(len(rows), 10)
        self.assertEqual(sum(r["undergraduate_degree"] for r in rows
                             if r["undergraduate_degree"] is not None), 8273)
        self.assertEqual([r["school"] for r in rows if r["reported_levels_minus_headcount"]],
                         ["Allied Health", "Public Health"])
        credit = sum(r["credit_hours_taught"] for r in rows)
        self.assertEqual(credit, 231330)
        series = {r["term"]: r["coverage"] for r in m.progress_rows()}
        self.assertEqual(len(series), 6)
        self.assertEqual(series["Fall 2024"]["level_minus_p13"], 9)
        self.assertEqual(series["Fall 2024"]["all_credit_hours_p14"], credit - 1)
        self.assertEqual(series["AY 2024-25"]["cross_registration_outgoing_enrolled"], 39)
        self.assertNotIn("classes_scheduled", series["Fall 2024"])

    def test_unpublished_and_conflicts_are_preserved(self):
        for col, idx, value in [("undergraduate_degree", 3, 0), ("headcount", 0, 534),
                                ("credit_hours_taught", 9, 16210), ("annual_services", 2, 74)]:
            d = m.read(m.FILE)
            d["facts"]["years"]["2024"][col][idx] = value
            d["sources"]["report"]["selected_sha256"] = digest(d["facts"])
            with self.assertRaises(ValueError):
                m.validate(d)

    def test_changed_document_needs_manual_review(self):
        with patch.object(m, "get", return_value=b"revised report"), self.assertRaises(ValueError):
            m.collect()
