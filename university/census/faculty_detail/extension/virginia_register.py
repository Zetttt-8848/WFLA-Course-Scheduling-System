"""Offline UVA program → plan item → course → term/class key concordance. No demand allocation."""
import argparse
from collections import defaultdict
import json

from ..common import check, digest
from . import virginia_link as link
from .audit import progress, read

FILE = "virginia_register.json"
TERMS = {"2026_fall": "fall", "2027_spring": "spring"}
EXPECTED = {"2026_fall": (610, 219), "2027_spring": (650, 225)}


def _inputs():
    from university.catalogs.pathways.uva_chemical import records as chem
    from university.catalogs.pathways.uva_engineering import records as eng
    from university.catalogs.pathways.uva_register import records as reg

    index = read(link.FILE)
    link.validate(index)
    routes = {s["id"]: (k, p, s) for k, p in index["programs"].items() for s in p["paths"]}
    plans = list(eng.load_paths()) + list(chem.load_paths())
    check(len(plans) == len(routes) and {p["id"] for p in plans} == set(routes), "Route coverage")
    for plan in plans:
        _, program, route = routes[plan["id"]]
        check(plan["program_id"] == program["program_id"] and digest(plan) == route["source_digest"],
              "Curriculum version or degree changed")
    sections = {}
    for term in TERMS:
        group = sorted(reg.sections(term), key=lambda r: r["class_id"])
        check(len({r["class_id"] for r in group}) == len(group)
              and (len(group), len({r["course"] for r in group})) == EXPECTED[term], "Section key or scope changed")
        check(all(r["school_id"] == "virginia.edu" and r["term"] == term and r["meetings"] for r in group),
              "UVA undergraduate section frame")
        sections[term] = group
    return index, routes, plans, sections


def _items(terms, routes, plans, sections):
    for term in terms:
        schedule = defaultdict(list)
        for s in sections[term]:
            schedule[s["course"]].append(s["class_id"])
        for p in plans:
            source_key, program, route = routes[p["id"]]
            for position, period in enumerate(p["terms"], start=1):
                season = period["season"]
                check(season in (None, "fall", "spring"), "Unknown season marker")
                season_status = ("unknown" if season is None else "same" if season == TERMS[term] else "other")
                for j, item in enumerate(period["items"], start=1):
                    refs = {code: schedule.get(code, []) for code in item["codes"]}
                    supplied = [k for k, option in enumerate(item.get("choices") or [], start=1)
                                if option and all(refs.get(code) for code in option)]
                    yield {
                        "school_id": p["school_id"], "term": term, "source_key": source_key,
                        "unit_id": link.UNIT, "program_id": p["program_id"], "degree_in_summary": program["degree_in_summary"],
                        "catalog_degree": program["catalog_degree"], "path_id": p["id"], "route": p["route"],
                        "basis": p["basis"], "cohort": p["cohort"], "document_date": p["document_date"],
                        "guidance_only": p.get("guidance_only"), "transfer_specific": route["transfer_specific"],
                        "term_position": position, "item_position": j, "year": period["year"], "season": season,
                        "ordinal": period["ordinal"], "physical_column": period["physical_column"],
                        "item": item, "season_status": season_status, "course_to_class_ids": refs,
                        "options_with_all_codes_seen": supplied, "path_url": p["url"],
                        "enrollment_cell": None, "admissible_component_links": None,
                        "applicable_to_register_term": None, "actual_requests": None,
                    }


def _summary(items):
    pairs = {(code, sid) for row in items for code, ids in row["course_to_class_ids"].items() for sid in ids}
    return {"items": len(items), "with_code": sum(bool(r["course_to_class_ids"]) for r in items),
            "any_code_seen": sum(any(r["course_to_class_ids"].values()) for r in items),
            "complete_code_option_seen": sum(bool(r["options_with_all_codes_seen"]) for r in items),
            "distinct_matched_courses": len({code for code, _ in pairs}),
            "distinct_matched_classes": len({sid for _, sid in pairs})}


def collect():
    index, routes, plans, sections = _inputs()
    annual = list(link.rows())
    periods = sorted({r["academic_year_start"] for r in annual})
    check(periods == [2022, 2023, 2024], "Reassess calendar overlap")
    coverage = {}
    for term in TERMS:
        items = list(_items([term], routes, plans, sections))
        check(len(items) == len({(r["path_id"], r["term_position"], r["item_position"]) for r in items}) == 475,
              "Item coverage")
        by_season = {k: _summary([r for r in items if r["season_status"] == k]) for k in ("same", "other", "unknown")}
        aligned = [row for row in items if row["season_status"] == "same" and row["year"] is not None]
        by_program = {}
        for code in sorted(index["programs"]):
            group = [r for r in aligned if r["source_key"] == code]
            by_program[code] = {**_summary(group), "template_count": len(index["programs"][code]["paths"])}
        coverage[term] = {
            "section_scope": len(sections[term]), "source_sha256": digest(sections[term]),
            "item_index_sha256": digest(items), "by_season": by_season, "explicit_year_and_season": _summary(aligned),
            "by_program_with_explicit_year_and_season": by_program, "same_term_population": None,
            "verified_actual_requests": None,
        }
    return {"school_id": "virginia.edu", "unit_id": link.UNIT, "annual_period_starts": periods,
            "link_sha256": digest(index), "historical_cells": len(annual), "coverage": coverage}


def validate(data):
    check(data["school_id"] == "virginia.edu" and data["unit_id"] == link.UNIT
          and data["annual_period_starts"] == [2022, 2023, 2024] and data["historical_cells"] == 192
          and data["link_sha256"] == digest(read(link.FILE)), "Historical cohorts")
    check(set(data["coverage"]) == set(TERMS), "Scheduling terms")
    rows = []
    for term, section in data["coverage"].items():
        sides = section["by_season"]
        aligned = section["explicit_year_and_season"]
        programs = section["by_program_with_explicit_year_and_season"]
        check(section["section_scope"] == EXPECTED[term][0] and section["same_term_population"] is None
              and section["verified_actual_requests"] is None and set(programs) == set(link.MAPPING), "Section counts")
        check(set(sides) == {"same", "other", "unknown"} and sum(row["items"] for row in sides.values()) == 475
              and sum(v["template_count"] for v in programs.values()) == 12, "Term status partition")
        check({code for code, v in programs.items() if v["items"]} == {"ChE", "EE"}, "Review year-season eligibility")
        for key in ("items", "with_code", "any_code_seen", "complete_code_option_seen"):
            check(sum(v[key] for v in programs.values()) == aligned[key] <= sides["same"][key], "Item reconciliation")
        for row in [*sides.values(), aligned, *programs.values()]:
            check(0 <= row["complete_code_option_seen"] <= row["any_code_seen"] <= row["with_code"] <= row["items"]
                  and 0 <= row["distinct_matched_courses"] <= row["distinct_matched_classes"] <= EXPECTED[term][0],
                  "Invalid key coverage")
        rows.append({"term": term, "registered_section_frame": section["section_scope"],
                     "season_unspecified_items": sides["unknown"]["items"], "actual_requests": None, **aligned})
    return rows


def items(term):
    check(term in TERMS, "Unsupported UVA term")
    data = read(FILE)
    validate(data)
    _, routes, plans, sections = _inputs()
    records = list(_items([term], routes, plans, sections))
    check(digest(records) == data["coverage"][term]["item_index_sha256"]
          and digest(sections[term]) == data["coverage"][term]["source_sha256"], "Register or plan changes")
    yield from records


def progress_rows():
    data = read(FILE)
    yield from progress(data, validate(data), "uva_ug_course_to_section_keys", FILE,
                        "course_and_season_index_no_matching_annual_population_eligibility_or_requests")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["check", "replay"])
    data = read(FILE)
    rows = validate(data)
    if parser.parse_args().mode == "replay":
        check(data == collect(), "Local inputs changed")
    print(json.dumps(rows))


if __name__ == "__main__":
    main()
