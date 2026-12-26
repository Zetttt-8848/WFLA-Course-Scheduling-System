from unittest import TestCase

from . import virginia_link as m


class TestVirginiaLink(TestCase):
    def test_population_without_multiplicity(self):
        rows = list(m.rows())
        self.assertEqual((len(rows), len({r["program_id"] for r in rows})), (192, 11))
        self.assertEqual(sum(r["use_as_historical_margin"] for r in rows), 177)
        self.assertFalse(any(r["use_as_actual_demand"] for r in rows))
        self.assertTrue(all(r[k] is None for r in rows for k in
                            ("semester", "selected_path", "course_requests", "transfer_status",
                             "student_entry_cohort", "student_graduation_cohort")))
        mse = [v for v in rows if v["source_key"] == "MSE" and v["academic_year_start"] == 2024]
        self.assertEqual((len(mse), sum(v["count"] for v in mse)), (6, 36))
        self.assertTrue(all(len(v["candidate_path_ids"]) == 3 for v in mse))
        self.assertEqual(len(list(m.progress_rows())), 3)

    def test_scopes(self):
        saved = m.read(m.FILE)
        self.assertEqual(m.digest(saved), m.digest(m.collect()))
        p = saved["programs"]
        self.assertEqual(p["CS"]["degree_in_summary"], "BS")
        self.assertIsNone(p["EngSci"]["degree_in_summary"])
        self.assertIs(p["EngSci"]["accepting_new_students"], False)
        self.assertEqual(len(p["ChE"]["paths"]), 4)
        self.assertEqual(len([v for v in p["MSE"]["paths"] if v["transfer_specific"]]), 1)
        self.assertEqual(sum(len(t["paths"]) for t in p.values()), 12)
        self.assertEqual(p["Systems"]["paths"][0]["years"], [])
        self.assertEqual(p["BME"]["paths"][0]["seasons"], [])

    def test_reject_incompatible_program_or_route(self):
        for error in ("ba", "swap", "transfer", "scope"):
            d = m.read(m.FILE)
            p = d["programs"]
            if error == "ba":
                p["CS"]["degree_in_summary"] = "BA"
            if error == "swap":
                p["Civil"]["program_id"] = p["CPE"]["program_id"]
            if error == "transfer":
                p["MSE"]["paths"][0]["transfer_specific"] = True
            if error == "scope":
                d["scope"] = "actual_cohort"
            with self.assertRaises(ValueError):
                m.validate(d)
