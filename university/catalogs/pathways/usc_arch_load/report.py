"""Publish facts and bounded comparisons without redistributing university files."""
from __future__ import annotations

from ...model import packed
from ..reach14.reports import _csv
from ..reach15 import fall, usc
from . import audit, index, pressure


def course_rows(rows, http):
    columns = ("year", "semester_ordinal", "plan_number", "plan_units", "school_index_number",
               "school_index_units", "exact_number_ignoring_case", "units_equal", "course_index_seasons_only",
               "school_link", "example_http_status", "graduate_number", "fall_sections_by_index_number",
               "fall_section_by_plan_number",
               "component", "displayed_fall_units", "published_window", "meetings", "elapsed_minutes",
               "standard_15_week_unit_basis_minutes_per_week", "lecture_outside_reference_hours_per_week",
               "four_unit_reduced_floor_needs_rationale", "single_170_before_1400_review",
               "actual_instruction_minutes", "actual_effort", "effective_approval", "seats", "policy_application")
    def row(item):
        info = item["teaching"] or {}
        return [item["year"], item["semester"], item["printed"], item["plan_units"], item["index_number"],
                item["index_units"], item["same_number"], item["same_units"], " | ".join(item["index_seasons"]),
                index.HOST + item["slug"], http.get(index.HOST + item["slug"]), item["graduate_band"],
                " | ".join(item["index_sections"]),
                info.get("section"), info.get("component"), info.get("units"), info.get("time"),
                info.get("meetings"), info.get("elapsed_minutes"), info.get("unit_basis_minutes_per_week"),
                info.get("lecture_outside_hours_per_week"), info.get("four_unit_floor_with_rationale"),
                info.get("early_single_170"), info.get("actual_instruction_minutes"), item["student_load"],
                item["approval"], item["seats"], info.get("policy_application")]
    return _csv(columns, map(row, rows))


def semester_rows(rows):
    keys = ("degree", "year", "semester", "printed", "minimum", "maximum", "check",
            "printed_reference", "minimum_reference", "maximum_reference", "named_season", "actual_workload", "source")
    labels = ("degree", "year", "semester_ordinal", "heading_units", "listed_min_units", "listed_max_units",
              "credit_check", "heading_standard_week_reference", "listed_min_standard_week_reference",
              "listed_max_standard_week_reference", "named_season", "observed_workload", "school_source")
    return _csv(labels, ([row[key] for key in keys] for row in rows))


def files():
    facts = index.verify()
    stamp, rows = pressure.compare(facts)
    terms = pressure.degree_loads()
    audit.verify(rows, terms)
    table = dict(
        scope="USC undergraduate sample plans and conditional teaching windows",
        checked="2026-12-27", school="usc.edu", edition="2026-27", degree_plan=usc.URL,
        designation="real_partial", source_lineage="reach15", sample=index.OBSERVATIONS.name,
        index_sha256=facts["index_sha256"], fall_source=fall.SOURCE, fall_observed=stamp,
        policy_documents=[dict(url=url, byte_size=n, sha256=h) for url,(n,h) in pressure.POLICY_DOCUMENTS.items()],
        scheduling_rules=pressure.SCHEDULING, counts=pressure.summary(rows), plans=len({r["degree"] for r in terms}),
        semesters=len(terms), actual_workload=None, verified_student_assignments=None, pass_95=None)
    return {"courses.csv": course_rows(rows, index.read_checks(facts)), "semesters.csv": semester_rows(terms),
            "summary.json": packed(table) + "\n"}
