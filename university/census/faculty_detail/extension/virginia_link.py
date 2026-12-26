"""Match UVA undergraduate program identities, never expand enrollments into fictional requests."""
from collections import defaultdict
import argparse
import json

from ..common import check, digest
from . import virginia_engineering as census
from .audit import progress, read

UNIT = "virginia.edu/u/338826eef41285493391"
FILE = "virginia_link.json"
MAPPING = {
    "Aero": ("ae", "virginia.edu/p/af6aea33c71b2d4f9a3a"),
    "BME": ("bme", "virginia.edu/p/6480abb36459b993f86d"),
    "ChE": ("chem", "virginia.edu/p/77cb99f864d8acb9ef90"),
    "Civil": ("ce", "virginia.edu/p/7ea293511d6b93c305b3"),
    "CPE": ("coe", "virginia.edu/p/98554e1d481dbb18d0d5"),
    "CS": ("cs", "virginia.edu/p/fa9414eaa8fc4b266e38"),
    "EE": ("ee", "virginia.edu/p/35ceaef8d2fd594e842d"),
    "EngSci": ("es", "virginia.edu/p/8f117505812cf8073e66"),
    "MSE": ("mse", "virginia.edu/p/75be05917276a469d9cc"),
    "MechE": ("me", "virginia.edu/p/92e5592e41d967eb496f"),
    "Systems": ("sys", "virginia.edu/p/04000cd7cf2abdc4e70c"),
}
DEGREE_NOT_NAMED_IN_OVERVIEW = {"MSE", "EngSci"}


def _path(plan):
    terms = plan["terms"]
    result = {k: plan[k] for k in ("id", "route", "basis", "cohort", "document_date")}
    result.update({
        "term_row_count": len(terms),
        "years": sorted({r.get("year") for r in terms if r.get("year") is not None}),
        "seasons": sorted({r.get("season") for r in terms if r.get("season") is not None}),
        "ordinals": sorted({r.get("ordinal") for r in terms if r.get("ordinal") is not None}),
        "columns": sorted({r.get("physical_column") for r in terms if r.get("physical_column") is not None}),
        "transfer_specific": True if plan["key"] == "mse" and plan["route"] == "transfer" else None,
        "source_digest": digest(plan),
    })
    return result


def collect():
    from university.catalogs.pathways.uva_engineering import records as eng
    from university.catalogs.pathways.uva_chemical import records as chem

    data = read(census.FILE)
    census.validate(data)
    listings = list(eng.programs()) + list(chem.programs())
    programs = {p["program_id"]: p for p in listings}
    check(set(programs) == {v[1] for v in MAPPING.values()} and len(listings) == len(programs),
          "UVA Engineering directory changed")
    routes = defaultdict(list)
    for path in [*eng.load_paths(), *chem.load_paths()]:
        pid = path["program_id"]
        check(programs[pid]["key"] == path["key"], "Path belongs to different program")
        routes[pid].append(_path(path))
    result = {}
    for code, (key, pid) in MAPPING.items():
        p = programs[pid]
        name = data["programs"][code]["program"].replace("&", "and")
        check(p["school_id"] == data["school_id"] and p["unit_ids"] == [UNIT]
              and p["name"] == name and p["key"] == key and p["kind"] == "major",
              ("Wrong academic unit or major", code))
        result[code] = {
            "program_id": pid, "name": name, "plan_key": key,
            "degree_in_summary": None if code in DEGREE_NOT_NAMED_IN_OVERVIEW else "BS",
            "catalog_degree": p.get("degree"), "campus": p.get("campus"),
            "accepting_new_students": p.get("accepting_new_students"), "url": p["url"],
            "paths": sorted(routes[pid], key=lambda row: row["id"]),
        }
    return {"school_id": "virginia.edu", "academic_unit": UNIT, "programs": result,
            "margins_sha256": digest(data), "scope": "identity_only"}


def _validate_index(index):
    source = read(census.FILE)
    census.validate(source)
    check(index["school_id"] == source["school_id"] and index["academic_unit"] == UNIT and
          index["scope"] == "identity_only" and index["margins_sha256"] == digest(source),
          "Population frame")
    programs = index["programs"]
    check(set(programs) == set(MAPPING) == set(source["programs"]), "Program coverage")
    identifiers = set()
    for code, p in programs.items():
        key, pid = MAPPING[code]
        check(p["program_id"] == pid and p["plan_key"] == key and
              p["name"] == source["programs"][code]["program"].replace("&", "and"), code)
        degree = None if code in DEGREE_NOT_NAMED_IN_OVERVIEW else "BS"
        check(p["degree_in_summary"] == degree, "Wrong degree")
        for path in p["paths"]:
            check(path["id"] not in identifiers and
                  path["transfer_specific"] is (True if (code, path["route"]) == ("MSE", "transfer") else None),
                  "Route duplicated or transfer status inferred")
            identifiers.add(path["id"])
    check(programs["EngSci"]["accepting_new_students"] is False, "Engineering Science intake")
    return source


def _linked(index):
    for cell in census.rows():
        entry = index["programs"][cell["source_key"]]
        yield {**cell, "program_id": entry["program_id"], "unit_id": UNIT,
               "degree_in_summary": entry["degree_in_summary"],
               "matched_by": "unit_program_identity", "transfer_status": None,
               "student_entry_cohort": None, "student_graduation_cohort": None,
               "semester": None, "campus": None, "selected_path": None, "course_requests": None,
               "candidate_path_ids": [p["id"] for p in entry["paths"]],
               "use_as_historical_margin": cell["complete_reconciled"],
               "use_as_actual_demand": False}


def validate(index):
    _validate_index(index)
    tables = defaultdict(list)
    for cell in _linked(index):
        tables[cell["term"]].append(cell)
    result = []
    for term, cells in sorted(tables.items()):
        check(len({(v["program_id"], v["intensity"], v["enrollment_year"]) for v in cells}) == len(cells),
              "Template multiplicity inflated enrollment")
        result.append({"term": term, "programs_joined": len({v["program_id"] for v in cells}),
                       "programs_with_any_template": len({v["program_id"] for v in cells
                                                          if v["candidate_path_ids"]}),
                       "level_cells": len(cells),
                       "historical_reconciled_cells": sum(v["use_as_historical_margin"] for v in cells),
                       "inferred_requests": 0, "actual_request_count": None})
    return result


def rows():
    """Still one row per historical cell even when a program has multiple templates."""
    index = read(FILE)
    validate(index)
    yield from _linked(index)


def progress_rows():
    index = read(FILE)
    yield from progress(index, validate(index), "uva_ug_program_keys_v1", FILE,
                        "historical_annual_groups_unlinked_to_entry_route_term_transfer_status_and_requests")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["check", "replay", "rows"])
    mode = p.parse_args().mode
    index = read(FILE)
    summary = validate(index)
    if mode == "replay":
        check(digest(index) == digest(collect()), "Frozen local source changed")
    print(json.dumps(summary if mode != "rows" else list(rows()), ensure_ascii=True))


if __name__ == "__main__":
    main()
