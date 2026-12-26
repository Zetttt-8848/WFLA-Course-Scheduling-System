"""Illinois campus teaching credits, by student level and institutional relationship."""

from __future__ import annotations

import csv
from decimal import Decimal
from fractions import Fraction
from io import StringIO
from itertools import product
import re

from ..common import check, digest, get, source_record
from . import illinois_profile as base
from .audit import cli, progress, read

FILE = "illinois_connections.json"
TERM = "2025-2026"
ITEMS = {
    "5200": "Total IUs Offered",
    "5300": "Academic year IUs",
    "5320": "Organized Classes",
    "5340": "Thesis",
    "5360": "Other Independent Study",
    "5380": "Summer IUs",
    "5385": "Winter IUs",
    "5490": "% Lect & Lect-Disc IUs",
    "5500": "% Lab & Lab-Disc IUs",
    "5510": "% Disc & Quiz IUs",
    "5520": "% Online & Other IUs",
    "5620": "% IUs taught to undergrads",
    "5630": "% Ugrad in dept",
    "5640": "% Ugrad other dept in coll",
    "5650": "% Ugrad other college",
    "5660": "% IUS Grad/prof students",
    "5670": "% Gr/prf in dept",
    "5680": "% Gr/prf other dept in col",
    "5690": "% Gr/prf other college",
    "5700": "% IUS students in this dept",
    "5710": "% IUS other dept in college",
    "5720": "% IUs students other coll",
    "6000": "IUs on unit funds",
    "6010": "Ugrad Paid IUs Fall",
    "6020": "Ugrad Paid IUs Spring",
    "6030": "Ugrad Paid IUs S1 & S2",
    "6035": "Ugrad Paid IUs Winter",
    "6080": "Grad Paid IUs Fall",
    "6090": "Grad Paid IUs Spring",
    "6100": "Grad Paid IUs S1 & S2",
    "6105": "Grad Paid IUs Winter",
    "6110": "Profnl Paid IUs Fall",
    "6120": "Profnl Paid IUs Spring",
    "6130": "Profnl Paid IUs S1 & S2",
    "6135": "Profnl Paid IUs Winter",
    "6140": "Total IUs paid on unit funds",
    "6160": "Undergrad Paid IUs",
    "6170": "Grad/Prof Paid IUs",
    "6180": "Paid IUs/Faculty FTE",
    "6190": "Paid IUs/Fac Instructnl FTE",
    "6520": "% Fall Main Sections < 20",
    "6522": "% Fall Main Sections > 50",
    "6700": "Section size - mean",
    "6720": "100 level mean sec size",
    "6740": "200 level mean sec size",
    "6760": "300 level mean sec size",
    "6780": "400 level mean sec size",
    "6790": "500+ level mean sec size",
    "6940": "Class Sections/year/fac FTE",
    "6960": "Indiv Inst stdnts/yr/fac FTE",
    "6961": "Indiv Inst stdnts/yr",
}
PERCENT = set("5490 5500 5510 5520 5620 5630 5640 5650 5660 5670 5680 5690 5700 5710 5720 6520 6522".split())
RATIOS = {
    "6180": "paid_IU_per_faculty_FTE",
    "6190": "paid_IU_per_faculty_instructional_FTE",
    "6940": "tenths_of_class_sections_per_year_per_faculty_FTE",
    "6960": "tenths_of_individual_instruction_students_per_year_per_faculty_FTE",
    "6961": "reported_individual_instruction_students_per_year",
}
UNITS = {k: RATIOS.get(k, "tenths_of_percent" if k in PERCENT else "tenths_of_mean_section_size"
                       if k.startswith("67") else "instructional_units") for k in ITEMS}
COLUMNS = ("same_department", "other_department_same_college", "other_college")
U = ("5630", "5640", "5650")
G = ("5670", "5680", "5690")
BOTH = ("5700", "5710", "5720")
PAID = ("6010", "6020", "6030", "6035", "6080", "6090", "6100", "6105", "6110", "6120", "6130", "6135")


def parse(raw):
    rows = csv.DictReader(StringIO(raw.decode("utf-8-sig")))
    check(rows.fieldnames == base.HEADERS, "Profile columns")
    result = {y: {} for y in base.YEARS}
    for row in rows:
        year, key = row["cf.YearLabel"], row["Item"]
        check(year in result and (row["Unit Code"], row["Unit Name"]) == base.CAMPUS, "Campus and years")
        if key not in ITEMS:
            continue
        check(key not in result[year] and " ".join(row["Item Description"].split()) == ITEMS[key], key)
        value = row["cf.ExportValue"]
        check(re.fullmatch(r"(?:\d{1,3}(?:,\d{3})*|\d+)(?:\.\d+)?", value), value)
        n = Decimal(value.replace(",", "")) * (10 if UNITS[key].startswith("tenths_") else 1)
        check(n == int(n), value)
        result[year][key] = int(n)
    return {y: {k: cells.get(k) for k in ITEMS} for y, cells in result.items()}


def grid(row):
    """Closed ±0.05 percentage points on all published cells and margins, total exactly 2000."""
    def options(k):
        n = 2 * row[k]
        return range(max(0, n - 1), min(2000, n + 1) + 1)

    columns = [[(a, b) for a, b in product(options(u), options(g)) if a + b in options(t)]
               for u, g, t in zip(U, G, BOTH)]
    for matrix in product(*columns):
        undergrad, graduate = map(sum, zip(*matrix))
        if (undergrad + graduate == 2000 and undergrad in options("5620")
                and graduate in options("5660")):
            yield matrix


def calibration(row):
    """Ratio bounds by home relationship within undergraduate IU, not student headcounts."""
    feasible = list(grid(row))
    if not feasible:
        return {"feasible_grid_points": 0, "ug_conditional": None}
    conditional = {}
    for idx, group in enumerate(COLUMNS):
        values = [Fraction(x[idx][0], sum(a for a, _ in x)) for x in feasible]
        conditional[group] = {"low": str(min(values)), "high": str(max(values))}
    return {"feasible_grid_points": len(feasible), "ug_conditional": conditional}


def audit(row):
    check(set(row) == set(ITEMS), "Item dictionary")
    annual = {k for k in row if k not in ("6520", "6522")}
    if all(row[k] is None for k in annual):
        check(all(type(row[k]) is int and 0 <= row[k] <= 1000 for k in ("6520", "6522")), "Fall sections")
        return None
    for k, v in row.items():
        check(type(v) is int and v >= 0 and (k not in PERCENT or v <= 1000), (k, v))
    check(0 < row["5620"] and row["5300"] > 0, "Positive undergraduate IU denominator")

    def total(keys):
        return sum(row[k] for k in keys)

    # Several superficially similar reference series in this dashboard do not reconcile.
    check(total(PAID) == row["6000"], "Term-by-student-type paid total")
    pct = {"undergraduate": total(U) - row["5620"], "graduate_professional": total(G) - row["5660"],
           "rows": row["5620"] + row["5660"] - 1000, "columns": total(BOTH) - 1000,
           "cells": total(U + G) - 1000}
    pct.update({name: row[u] + row[g] - row[t] for name, u, g, t in zip(COLUMNS, U, G, BOTH)})
    ratios = {
        "AY_components_vs_5300": total(("5320", "5340", "5360")) - row["5300"],
        "AY_summer_winter_vs_5200": total(("5300", "5380", "5385")) - row["5200"],
        "terms_all_levels_vs_6000": total(PAID) - row["6000"],
        "terms_ug_vs_6160": total(PAID[:4]) - row["6160"],
        "terms_gr_prof_vs_6170": total(PAID[4:]) - row["6170"],
        "6000_vs_6140": row["6000"] - row["6140"],
    }
    return {"observed_minus_reference_tenths_pp": pct, "observed_minus_reference_IU": ratios,
            "section_mix_tenths_pp_sum": total(("5490", "5500", "5510", "5520")),
            "conditional_rounding_check": calibration(row)}


def collect():
    raw = get(base.URL)
    facts = parse(raw)
    return {"school_id": "illinois.edu", "landing": base.PAGE, "faq": base.FAQ, "unit": list(base.CAMPUS),
            "items": ITEMS, "units": UNITS, "facts": facts,
            "sources": {"standard": source_record(base.URL, raw, facts)},
            "controls": {y: audit(row) for y, row in facts.items()}}


def validate(d):
    check((d["school_id"], d["landing"], d["faq"], d["unit"]) ==
          ("illinois.edu", base.PAGE, base.FAQ, list(base.CAMPUS)), "Illinois profile")
    check(d["items"] == ITEMS and d["units"] == UNITS, "Source dictionary")
    check(set(d["facts"]) == set(d["controls"]) == set(base.YEARS), "Periods")
    s = d["sources"]["standard"]
    check(s["url"] == base.URL and s["selected_sha256"] == digest(d["facts"]), "Source integrity")
    old = read(base.FILE)
    base.validate(old)
    result = []
    for y, row in d["facts"].items():
        check(all(row[k] == old["facts"][y][k] for k in ITEMS.keys() & base.ITEMS.keys()), "Overlapping items")
        comparison = audit(row)
        check(comparison == d["controls"][y], y)
        check((comparison is None) == (y == base.YEARS[-1]), "Unexpected publication status")
        result.append({"term": y, "unknown_cells": sum(v is None for v in row.values()),
                       "connectedness_cells": 6 if comparison else 0,
                       "ay_IU": row["5300"], "ug_other_college_tenths_of_percent_of_AY_IU": row["5650"],
                       "ug_paid_fall_IU": row["6010"], "named_origin_destination_flows": None,
                       "student_headcounts": None})
    return result


def connections(term=TERM):
    """Reference six-cell matrix and row/column margins. None for unpublished years."""
    d = read(FILE)
    validate(d)
    check(term in d["facts"], term)
    if d["controls"][term] is None:
        return None
    row = d["facts"][term]
    return {"term": term, "unit": "tenths_of_percent_of_AY_IU",
            "columns": list(COLUMNS), "undergraduate": [row[k] for k in U],
            "graduate_professional": [row[k] for k in G], "all": [row[k] for k in BOTH],
            "row_totals": [row["5620"], row["5660"]], "ay_IU": row["5300"],
            "conditional_rounding_check": d["controls"][term]["conditional_rounding_check"],
            "student_year": None, "home_college_name": None, "teaching_college_name": None}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "illinois_cross_college_instructional_units", FILE,
                        "published_credit_shares_only_no_student_records_or_named_unit_flows")


if __name__ == "__main__":
    cli(FILE, validate, collect)
