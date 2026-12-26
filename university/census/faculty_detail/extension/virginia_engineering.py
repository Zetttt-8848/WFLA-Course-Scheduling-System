"""UVA Engineering school-level and program-level margins from public indexed official tables."""
from collections import defaultdict
import argparse
import json

from ..common import check, digest
from .audit import progress, read

FILE = "virginia_engineering.json"
SELECTED = "f7041dd1b13df8af1e5686538746163066ca9fee28e5354d3de6adef194c360e"
MISSING = {("Civil", 2022, 3): "dash", ("Civil", 2024, 2): "blank", ("Civil", 2024, 3): "blank",
           ("CPE", 2024, 2): "blank", ("CPE", 2024, 4): "blank"}
DIFFERENCES = {("BME", 2023, "FT"): -1, ("CPE", 2023, "FT"): -4}


def _detail(d):
    for key, p in d["programs"].items():
        for yr, *numbers in p["records"]:
            for intensity, nums in (("FT", numbers[:4]), ("PT", numbers[4:8])):
                known = [n for n in nums[:3] if n is not None]
                residual = sum(known) - nums[3] if len(known) == 3 else None
                yield {"source_key": key, "program": p["program"], "academic_year_start": yr,
                       "term": f"AY {yr}-{yr+1}", "intensity": intensity, "counts": nums[:3],
                       "reported": nums[3], "levels_minus_reported": residual,
                       "complete_reconciled": residual == 0, "pdf_page": p["pdf_page"], "url": p["url"]}


def _summary(d):
    for key, p in d["programs"].items():
        fall, count, yr, awards = p["summary"]
        [record] = [row for row in p["records"] if row[0] == yr]
        yield {"source_key": key, "program": p["program"], "term": "Fall " + str(fall),
               "headcount": count, "summary_awards_year_start": yr, "summary_awards": awards,
               "annual_table_ft": record[4], "annual_table_pt": record[8], "annual_table_awards": record[9],
               "url": d["summary_url"]}


def validate(d):
    check(d["school_id"] == "virginia.edu" and d["evidence"] == "official_public_index_only" and
          d["raw_sha256"] is None and len(d["programs"]) == 11, "Public index scope")
    cohorts, missing, differences, totals = defaultdict(list), set(), {}, defaultdict(list)
    for row in _detail(d):
        key, yr, load = row["source_key"], row["academic_year_start"], row["intensity"]
        check(row["url"].endswith("/" + key + "%202018-2025.pdf") and row["pdf_page"] == 1, key)
        check(type(row["reported"]) is int and row["reported"] >= 0, "Undergrad Total")
        check(len(row["counts"]) == 3, "Years")
        for y, count in enumerate(row["counts"], start=2):
            if count is None:
                check(load == "PT", "Unexpected missing FT")
                missing.add((key, yr, y))
            else:
                check(type(count) is int and count >= 0, "Enrollment Year")
        delta = row["levels_minus_reported"]
        if delta:
            differences[(key, yr, load)] = delta
        cohorts[yr].append(row)
    check(missing == set(MISSING) and differences == DIFFERENCES, "Preserve gaps and discrepancies")
    for item in _summary(d):
        check(item["summary_awards"] == item["annual_table_awards"], "Annual awards cross-check")
        expected = item["annual_table_ft"] + (0 if item["source_key"] == "CS" else item["annual_table_pt"])
        check(item["headcount"] == expected, "Headline vs annual rows")
        totals[item["term"]].append(item["headcount"])
    stats = []
    for yr, values in sorted(cohorts.items()):
        check(len(values) == len({(v["source_key"], v["intensity"]) for v in values}), "Duplicate row")
        stats.append({"term": values[0]["term"], "programs": len(values)//2,
                      "published_ft_sum": sum(v["reported"] for v in values if v["intensity"] == "FT"),
                      "published_pt_sum": sum(v["reported"] for v in values if v["intensity"] == "PT"),
                      "reported_year_cells": sum(c is not None for v in values for c in v["counts"]),
                      "omitted_year_cells": sum(c is None for v in values for c in v["counts"]),
                      "conflicting_rows": sum(bool(v["levels_minus_reported"]) for v in values)})
    for term, counts in sorted(totals.items()):
        stats.append({"term": term, "headline_programs": len(counts), "published_sum": sum(counts)})
    profile = d["profile"]
    check(profile["faculty_teaching_undergraduates"] is None and
          profile["tenured_or_tenure_track"] <= profile["faculty"] and
          d["undeclared"]["term"] is profile["term"] is None, "Unstated dates and teaching")
    stats.append({"term": "Class of 2030", "first_year": profile["first_year"],
                  "new_transfer": profile["new_transfer"]})
    stats.append({"term": "undated", "undeclared": d["undeclared"]["count"],
                  **{k: profile[k] for k in ("bs", "cs_ba", "faculty", "tenured_or_tenure_track")}})
    check(digest(d) == SELECTED, "Manual review required for altered readings")
    return stats


def rows():
    """One published level cell. Exclude totals, awards, unrelated cohorts and mixed periods."""
    d = read(FILE)
    validate(d)
    for row in _detail(d):
        for y, count in enumerate(row.pop("counts"), start=2):
            k = (row["source_key"], row["academic_year_start"], y)
            yield {**row, "enrollment_year": y, "count": count,
                   "missing": MISSING.get(k) if count is None else None,
                   "school_id": d["school_id"], "evidence": d["evidence"]}


def headlines():
    """Fall headcounts, explicitly separate from the academic-year details."""
    d = read(FILE)
    validate(d)
    yield from _summary(d)


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "uva_engineering_ug_standing_index_v1", FILE,
                        "indexed_annual_series_with_conflicts_first_year_scope_unassigned_no_student_choices")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["check", "rows"])
    mode = p.parse_args().mode
    print(json.dumps(validate(read(FILE)) if mode == "check" else list(rows()), ensure_ascii=True))
