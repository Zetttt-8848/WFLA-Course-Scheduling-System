"""Offline MIT evidence tests. No student data or network required."""
import unittest

from .mit import TARGET, check_menu, lookup, read_json, read_rows, read_subjects, validate
from .mit_charts import quantity
from .mit_subjects import (REVIEW, conditions, evaluate, parse_expr, period_specs,
                           reciprocal_aliases, unit_values)


class LogicTests(unittest.TestCase):
    def test_precise_series(self):
        self.assertEqual(parse_expr("6.100A, 6.100B"), ["all", "6.100A", "6.100B"])
        self.assertEqual(parse_expr("6.100A, 6.100B, or 6.1200[J]"), ["any", "6.100A", "6.100B", "6.1200"])
        self.assertEqual(parse_expr("6.1010 and (1.00 or permission of instructor)"),
                         ["all", "6.1010", ["any", "1.00", "@permission:instructor"]])

    def test_fail_closed(self):
        for s in ["6.100A or", "placement", "6.100A 6.100B", "(6.100A or 6.100B",
                  "6.100A or 6.100B and 1.00", "None, 6.1000", ""]:
            self.assertEqual(parse_expr(s), REVIEW)
        self.assertEqual(evaluate(REVIEW, set()), "review")
        self.assertEqual(evaluate("@permission:instructor", set()), "review")
        self.assertEqual(evaluate(None, set()), "not_listed")

    def test_distinct_coreq(self):
        self.assertEqual(conditions("Prereq: Calculus II (GIR); Coreq: 6.C01"), ("@gir:Calculus II", "6.C01"))
        self.assertEqual(conditions("Prereq: None. Coreq: 8.01 or 8.01L"),
                         ("@none", ["any", "8.01", "8.01L"]))

    def test_timing_and_units(self):
        self.assertIsNone(unit_values("Units arranged")["units"])
        self.assertEqual(unit_values("3-1-8 units. REST")["units"], 12)
        self.assertEqual(period_specs("U (Spring; partial term) Not offered regularly; consult department"),
                         [{"status": "irregular", "terms": ["Spring"], "year": None, "partial": True}])
        year = period_specs("U Acad Year 2027-2028: Not offered Acad Year 2028-2029: U (Fall)")
        self.assertEqual(year[0]["terms"], [])
        self.assertEqual(year[1]["terms"], ["Fall"])
        self.assertEqual(quantity("Select two to three of the following:")["range"], [2, 3])

    def test_no_bare_j_alias_without_corroboration(self):
        rows = [{"id": "18.062", "same": ["6.1200J"]},
                {"id": "6.1200", "joint_designator": True, "meets": ["18.062"]}]
        reciprocal_aliases(rows)
        self.assertTrue(all("same_confirmed" not in r for r in rows))
        rows[1]["same"] = ["18.062"]
        reciprocal_aliases(rows)
        self.assertEqual(rows[0]["same_confirmed"], ["6.1200"])


class EvidenceTests(unittest.TestCase):
    def test_snapshot(self):
        stats = validate()
        self.assertEqual((stats["inventory_entries"], stats["chart_pages"], stats["award_tables"]), (55, 54, 59))
        self.assertEqual(stats["no_subject_record"], ["12.386", "21G.716", "21G.717", "21L.715", "6.4100"])
        self.assertEqual(stats["subject_records"], len(read_subjects()))

    def test_6_4_consolidation(self):
        ai = next(c for c in read_rows(TARGET / "charts.jsonl") if c["code"] == "6-4")
        self.assertEqual(len(ai["program_ids"]), 2)
        main = ai["tables"][0]
        self.assertEqual(main["rows"][19]["all"], ["6.C01", "6.C011"])
        self.assertTrue(main["rows"][19]["via_title"])
        self.assertEqual(next(g for g in main["groups"] if g["rule"] == "each_area")["headings"],
                         [17, 21, 27, 31, 36])

    def test_gir_limited_lab_credit(self):
        pools = read_json(TARGET / "general.json")["pools"]
        lab = next(r for r in pools["laboratory"] if r["all"] == ["20.109"])
        self.assertEqual((lab["lab_units"], lab["units"]), (12, 15))
        self.assertEqual(sum(len(r["all"]) == 2 for r in pools["rest"]), 4)

    def test_prerequisites_and_distinct_concurrent_facts(self):
        self.assertEqual(lookup("6.1210", ["6.100A", "18.062[J]"], [])["prereq_check"], "met")
        self.assertEqual(lookup("6.1210", ["6.100A", "6.120A"], [])["prereq_check"], "missing")
        self.assertEqual(lookup("6.1210", ["6.100A", "6.120A", "18.600"], [])["prereq_check"], "met")
        p = lookup("6.C01", ["18.02", "6.100A", "6.C011"], [])
        self.assertEqual((p["prereq_check"], p["coreq_check"]), ("met", "missing"))
        self.assertIsNone(p["registration_eligibility"])
        self.assertEqual(lookup("6.C01", ["18.02", "6.100A"], ["6.C011"])["coreq_check"], "met")

    def test_local_menu_6_3(self):
        self.assertEqual(check_menu("6-3", 1, 3, ["6.100A", "6.100A"])["local_check"], "missing")
        self.assertEqual(check_menu("6-3", 1, 3, ["6.100A", "6.100B"])["witness_rows"], [5])
        self.assertEqual(check_menu("6-3", 1, 3, ["6.1000"])["witness_rows"], [4])
        self.assertEqual(check_menu("6-3", 1, 11, ["6.1220"])["witness_rows"], [12])
        self.assertEqual(check_menu("6-4", 1, 16, [])["local_check"], "review")
