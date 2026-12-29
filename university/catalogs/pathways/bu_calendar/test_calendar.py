"""Regression, adversarial evidence checks and finite rule tests with no student input."""
from __future__ import annotations

from collections import Counter
import csv
from io import StringIO

import unittest

from . import audit, conditions, progress, report, review, snapshot, windows


def table(name):
    return list(csv.DictReader(StringIO(report.files()[name+".csv"])))


class BulletinTests(unittest.TestCase):
    def test_release_and_denominators(self):
        data = report.verify()
        assert (data["primary_records"],data["archived_addresses"],data["canonical_sources"]) == (202,194,192)
        assert data["canonical_substitutions"] == 12
        assert data["scope_by_program"] == dict(bachelor=149,mixed_pathway_unparsed=48,
                                                different_degree_title=1,program_index=2,undergraduate_stage_only=2)
        assert data["direct_bachelor_code_tokens"] == 6656
        assert data["distinct_direct_bachelor_code_tokens"] == 2434
        assert data["bachelor_records_with_page_mentions"] == 147
        assert data["sources_with_year_series"] == 23 and data["outlines"] == 33
        assert data["records_with_year_codes"] == 26 and data["records_with_all_four_year_codes"] == 25
        assert data["records_with_explicit_season_code"] == 5
        assert data["independent_review"]["all_four_years_with_explicit_season_code"] == 3
        row, = progress.progress_rows()
        assert row["status"] == "reference_only" and row["evidence_type"] == "real_partial"
        for key in ("K","N","pass_95","hard_violations"):
            assert row[key] is None and data[key] is None

    def test_reserved_coverage_and_expired_admissions(self):
        programs = table("programs")
        assert len({r["program_id"] for r in programs}) == 202
        assert all(not r["verified_open_for_new_students"] and not r["verified_student_count"] for r in programs)
        assert Counter(r["entry_notice"] for r in programs) == {
            "":183,"closed_since_fall_2022":10,"closed_date_unspecified":9}
        ling, = [r for r in programs if r["program"] == "Linguistics & Computer Science"]
        assert ling["source_url"].endswith("/ba-in-linguistics-computer-science/")
        assert ling["archived_address_differs"] == "True"
        greek, = [r for r in programs if r["program"] == "Greek—Ancient"]
        assert greek["evidence_scope"] == "different_degree_title" and not greek["distinct_page_code_mentions"]
        assert len([r for r in programs if r["source_url"] == greek["source_url"]]) == 2

    def test_unplaced_and_unreadable_do_not_disappear(self):
        positions = table("positions")
        assert len(positions) == 263
        assert Counter(r["position"] for r in positions) == {"one":103,"two":103,"":57}
        assert Counter(r["printed_season"] for r in positions) == {"fall":26,"spring":26,"":211}
        assert sum(not r["position"] and not r["printed_season"] for r in positions) == 5
        assert sum(r["lines_with_code"]=="0" for r in positions) == 19
        assert sum(int(r["shared_row_codes_unassigned"]) for r in positions) == 394
        assert all(not r["student_units"] and not r["teaching_minutes"] for r in positions)
        lines = [r for p in snapshot.read() for r in p["rows"] if r["printed_total"] is None]
        assert sum(r["units"] == 0 for r in lines) == 20
        assert sum(r["units"] is None for r in lines) == 223
        assert sum(not r["codes"] for r in lines) == 489
        assert all(100 <= int(code[-3:]) <= 599 for r in lines for code in r["codes"])
        assert all(r["year"]<4 for r in lines if r["track"]=="preprofessional")
        assert all(r["year"]<5 for r in lines if r["track"]=="bs_phase")

    def test_degree_difference_and_credit_subtotals(self):
        grades = table("degree_credits")
        assert len(grades) == 25
        delta, = [r for r in grades if r["disposition"]!="arithmetic_match"]
        assert delta["track"]=="global_music"
        assert [int(delta[f"year_{i}"]) for i in range(1,5)] == [28,33,32,34]
        assert delta["sum_of_positions"]=="127" and delta["published_units"]=="128"
        values = [float(t["printed_units"]) for t in table("positions") if t["printed_units"]]
        assert (len(values),min(values),max(values),values.count(18)) == (200,10,18,61)

    def test_arithmetic_cannot_mask_source_changes(self):
        facts = snapshot.read()
        rows = next(p for p in facts if p["path"] == windows.TEACHING)["rows"]
        item = next(r for r in rows if r["year"]==4 and r["term"]=="two" and r["units"]==8)
        subtotal = next(r for r in rows if r["printed_total"] == 10)
        item["units"] += 2
        with self.assertRaisesRegex(ValueError,"Heading mismatch"):
            review.review(facts)
        subtotal["printed_total"] += 2
        review.review(facts)
        with self.assertRaisesRegex(ValueError,"Credit mismatch"):
            list(audit.credits(facts))

    def test_exact_local_origin_and_explicit_zero(self):
        facts = snapshot.read()
        original = next(p for p in facts if p["path"].endswith("biomedical-engineering/bs"))
        zero = next(r for r in original["rows"] if r["units"]==0)
        original["rows"].append(zero)
        with self.assertRaisesRegex(ValueError,"Duplicated"):
            list(audit.credits(facts))
        original["rows"].pop()
        zero["units"] = None
        with self.assertRaisesRegex(ValueError,"Missing semester"):
            list(audit.credits(facts))

    def test_flexibility_and_conditional_footnotes(self):
        notes = table("calendar_notes")
        assert len(notes)==31
        flex = [n for n in notes if n["relationship"]=="cross_year_option"]
        assert [n["printed_year"] for n in flex] == ["2","3","4"]
        assert all(n["years_in_note"]=="2 3 4" and not n["season_in_note"] for n in flex)
        alt, = [n for n in notes if n["topic"]=="CAS PY 313"]
        assert alt["printed_season"]=="fall" and not alt["season_in_note"]
        paired = [n for n in notes if n["relationship"]=="same_term_permitted"]
        assert sorted(n["printed_year"] for n in paired) == ["2"]*4+["3"]*2
        assert all(not n["approved_placement"] for n in notes)
        assert conditions.audiology(True)==(2,"spring","required_if_abroad")
        assert conditions.audiology(False)==(3,"spring","outline")
        assert conditions.audiology(None) is None
        with self.assertRaises(ValueError):
            conditions.audiology(1)

    def test_research_rows_use_department_specific_predecessors(self):
        expected = {
            140:(1,0,None,2,()),141:(1,None,None,2,(140,)),
            240:(2,0,None,2,()),241:(2,None,None,2,(140,141,240)),
            340:(None,0,"junior",2,()),350:(None,0,"junior",4,()),
            341:(None,1,"junior",2,()),351:(None,1,"junior",4,()),
            352:(3,None,None,4,(341,351)),450:(None,0,"senior",4,()),
            451:(4,1,None,4,()),452:(4,None,None,4,(341,351,451)),453:(4,None,None,4,(352,452))}
        menus = [p for p in snapshot.read() if p["options"]]
        assert len(menus) == 6
        for p in menus:
            subject = "BB" if "biochemistry" in p["path"] else "BI"
            assert [int(r["code"][-3:]) for r in p["options"]] == list(expected)
            for row in p["options"]:
                num = int(row["code"][-3:])
                standing,count,scope,units,prerequisites = expected[num]
                assert (row["standing"],row["prior_terms"],row["research_stage"],row["units"]) == (
                    standing,count,scope,units)
                assert row["code"] == f"CAS {subject} {num}"
                assert row["carry_down"] == (num in {350,351})
                assert row["prior_options"]==[f"{subject} {n}" for n in prerequisites]
                context = dict(standing=standing,prior={scope or "all":count},bmb_gpa=2.7,
                               completed={f"CAS {subject} {n}" for n in prerequisites})
                result = conditions.research(row,**context)
                assert result.result==("needs_review" if row["carry_down"] else "conditions_met")
                assert conditions.research(row).result=="needs_review"
                if standing:
                    wrong = dict(context,standing=(standing % 4)+1)
                    assert conditions.research(row,**wrong).result=="condition_failed"
                if prerequisites:
                    assert conditions.research(row,**dict(context,completed=set())).failed==("prior_course",)
                if subject=="BB":
                    assert "bmb_gpa" in conditions.research(row,**dict(context,bmb_gpa=2.69)).failed

    def test_entry_and_continuation_boundaries(self):
        assert conditions.dietetics(gateway_gpa=2.3,external=False).result=="conditions_met"
        assert conditions.dietetics(gateway_gpa=2.29,external=False).failed==("gateway_mean",)
        assert conditions.dietetics(gateway_gpa=2.3,external=True).result=="needs_review"
        assert conditions.dietetics(gateway_gpa=2.3,external=True,equivalence=False).result=="condition_failed"
        assert conditions.health_studies(2,spring_y2=3).result=="conditions_met"
        assert conditions.health_studies(3,spring_y3=3.5).result=="needs_review"
        assert conditions.health_studies(3,spring_y2=2.99,spring_y3=3.5).failed==("spring_y2_gpa",)
        assert conditions.health_studies(3,spring_y2=3,spring_y3=2.99).failed==("spring_y3_gpa",)
        with self.assertRaises(ValueError):
            conditions.health_studies(4)
        with self.assertRaises(ValueError):
            conditions.dietetics(gateway_gpa=float("nan"))

    def test_college_time_and_entry_specific_load(self):
        def screen(n,school="CFA",semester="2026-fall",first=None):
            return conditions.regular_load(n,school,semester=semester,first_semester=first)
        assert screen(10).pending == ("below_full_time_band",)
        assert screen(20).result == "conditions_met"
        assert screen(20.5).pending == ("school_approval","cfa_advisor_and_form")
        assert "exceptions_committee" not in screen(22).pending
        assert "exceptions_committee" in screen(22.5).pending
        assert "cfa_additional_contact" in screen(23).pending
        assert "cfa_advisor_and_form" not in screen(23,semester="2027-spring").pending
        assert screen(18,"ENG",first=True).result=="conditions_met"
        assert screen(18.5,"ENG",first=True).failed==("first_semester_18",)
        assert screen(19,"ENG").result=="needs_review"
        assert screen(20,"ENG",first=False).result=="conditions_met"
        assert screen(21,"ENG",first=False).failed==("eng_cap",)
        for args in ((-1,), (True,), (19,"MET"),(21,"CFA","2027-summer")):
            with self.assertRaises(ValueError):
                screen(*args)
