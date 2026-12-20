"""A separate historical, institution-blind benchmark of concurrent engineering enrollments."""
from __future__ import annotations

import argparse
from collections import Counter
from itertools import combinations
from pathlib import Path
import re

from ..common import check, digest
from .audit import read

FILE = "historical_bundles.json"
SOURCE = {
    "url": "https://deepblue.lib.umich.edu/bitstream/handle/2027.42/110782/Customized%20Course%20Advising%20Investigating%20Engineering%20Student%20Success%20with%20Incoming%20Profiles%20and%20Patterns%20of%20Concurrent%20Course%20Enrollment.pdf%3Bsequence%3D1",
    "handle": "https://hdl.handle.net/2027.42/110782", "doi": "https://doi.org/10.1145/2567574.2567589",
    "locator": "LAK 2014, Tables 4 and 5, sections 4 and 5", "accessed_utc": "2026-12-20",
    "method": "Selected aggregate counts and concurrent-component indicators, web PDF text",
    "observed_sha256": None,
}
MATH = ["PC", "C1", "C2", "HC2", "MC", "DE"]
COLUMNS = ["GCL", "GC1", "GC2", "SRL", "SRB", "ITE", "ITC", "PHL", "PHB"]
CODEBOOK = {
    "PC": "预备微积分", "C1": "微积分 I", "C2": "微积分 II", "HC2": "应用荣誉微积分 II",
    "MC": "多变量微积分", "DE": "微分方程", "GCL": "普通化学讲授", "GC1": "普通化学实验 1",
    "GC2": "普通化学实验 2", "SRL": "结构与反应性讲授", "SRB": "结构与反应性实验",
    "ITE": "工程导论", "ITC": "计算机与编程导论", "PHL": "普通物理 I 讲授", "PHB": "普通物理 I 实验",
    "TEP": "工程职业", "ITP": "心理学导论", "ITS": "社会学导论", "POE": "经济学原理 I",
}
META = {
    "school_id": None, "ranked_school_attribution": False, "status": "external_historical_reference_only",
    "scope": "Undergraduate first-semester engineering, one unnamed large American Midwestern university.",
    "cohort_note": "Authors give Fall 2001 to Fall 2012 entry endpoints and separately describe 10 years. Pooled only.",
    "outcomes": "Recorded co-enrollment patterns, not preference, demand, timetable or optimization outcomes.",
    "codes": CODEBOOK, "math_strata": MATH, "table4": "Five most common patterns per starting math stratum.",
    "table5_columns": ["more_than_13", "not_more_than_13"],
    "missing": ["time slots", "course codes", "all unlisted bundle frequencies", "course-level credits",
                "term observations", "reason for table denominator differences", "capacity", "staff"],
}
# One record per published combination, grouped by initial math course. No GPA or personal attributes.
# Each tuple gives frequency, total semester credits, and non-starting components.
VISIBLE = {
    "PC": [(121, 13, "GCL GC1 GC2 ITE"), (44, 15, "GCL GC1 GC2 ITE TEP"),
           (24, 13, "GCL ITE TEP"), (12, 15, "GCL ITE ITP"), (10, 15, "GCL ITE ITS")],
    "C1": [(402, 13, "GCL GC1 GC2 ITC"), (364, 13, "GCL GC1 GC2 ITE"),
           (232, 15, "GCL GC1 GC2 ITC TEP"), (165, 15, "GCL GC1 GC2 ITE TEP"), (97, 13, "SRL SRB ITE")],
    "C2": [(200, 13, "GCL GC1 GC2 ITC"), (163, 13, "GCL GC1 GC2 ITE"), (153, 13, "ITC PHL PHB"),
           (130, 15, "GCL GC1 GC2 ITC TEP"), (118, 13, "SRL SRB ITE")],
    "HC2": [(42, 13, "GCL GC1 GC2 ITC"), (41, 13, "ITC PHL PHB"), (38, 15, "ITC PHL PHB TEP"),
            (33, 13, "SRL SRB ITE"), (33, 15, "GCL GC1 GC2 ITC TEP")],
    "MC": [(96, 13, "SRL SRB ITE"), (94, 13, "ITC PHL PHB"), (76, 13, "GCL GC1 GC2 ITE"),
           (75, 15, "ITC PHL PHB TEP"), (66, 13, "GCL GC1 GC2 ITC")],
    "DE": [(30, 16, "ITC MC POE"), (23, 13, "ITC PHL PHB"), (21, 13, "SRL SRB ITE"),
           (18, 13, "GCL GC1 GC2 ITC"), (18, 13, "SRL SRB ITC")],
}
BASES = dict(zip(MATH, [578, 4418, 3208, 849, 2315, 703], strict=True))
LOAD = {"PC": [339, 239], "C1": [2963, 1455], "C2": [2147, 1057],
        "HC2": [601, 246], "MC": [1629, 669], "DE": [532, 168]}


def entry(math, frequency, hours, components):
    return {"math_stratum": math, "frequency": frequency, "term_credits": hours,
            "components": [math, *components.split()]}


def reconcile(facts):
    check(set(facts["by_math"]) == set(facts["load"]) == set(MATH), "Math cohorts")
    strata = Counter()
    loads = Counter()
    marks = Counter()
    pairs = Counter()
    unique = set()
    for row in facts["patterns"]:
        m = row["math_stratum"]
        n, credits, ids = row["frequency"], row["term_credits"], row["components"]
        check(m in MATH and ids[0] == m and type(n) is int and n > 0, "Stratum, number")
        check(type(credits) is int and credits in {13, 15, 16} and set(ids) <= CODEBOOK.keys()
              and len(ids) == len(set(ids)) >= 2 and tuple(sorted(ids)) not in unique, "Pattern")
        check(("ITE" in ids) != ("ITC" in ids), "Engineering group")
        check(("GC1" in ids) == ("GC2" in ids) and ("GC1" not in ids or "GCL" in ids) and
              ("SRL" in ids) == ("SRB" in ids) and ("PHL" in ids) == ("PHB" in ids), "Lecture/lab marks")
        unique.add(tuple(sorted(ids)))
        strata[m] += n
        loads[str(credits)] += n
        marks[m] += 1
        for a, b in combinations(sorted(ids), 2):
            pairs[a + "|" + b] += n
    check(marks == {m: 5 for m in MATH}, "Top five per group")
    n = sum(strata.values())
    base = sum(facts["by_math"].values())
    check((n, base, facts["entire_entry_sample"]) == (2939, 12071, 12836), "Table 4 denominators")
    check(round(100 * n / base, 2) == 24.35, "Published coverage")
    gaps = {}
    for m in MATH:
        hours = facts["load"][m]
        check(len(hours) == 2 and all(type(x) is int and x >= 0 for x in hours), "Table 5")
        check(strata[m] <= facts["by_math"][m], m)
        gaps[m] = facts["by_math"][m] - sum(hours)
    check(gaps == dict(zip(MATH, [0, 0, 4, 2, 17, 3], strict=True)), "Documented coverage differences")
    counts = [sum(v) for v in zip(*facts["load"].values(), strict=True)]
    return {"visible_by_math": dict(strata), "visible_by_term_credits": dict(loads),
            "pair_counts_visible_patterns_only": dict(sorted(pairs.items())),
            "visible_frequency": n, "table4_denominator": base, "unlisted_frequency": base - n,
            "outside_table4_strata": facts["entire_entry_sample"] - base,
            "table5_totals": counts, "table5_denominator": sum(counts), "table4_minus_table5": gaps}


def transcription():
    facts = {"entire_entry_sample": 12836, "by_math": BASES, "load": LOAD,
             "patterns": [entry(m, *values) for m in MATH for values in VISIBLE[m]]}
    return {**META, "sources": {"paper": {**SOURCE, "selected_sha256": digest(facts)}},
            "facts": facts, "controls": reconcile(facts)}


def validate(data):
    check(data == transcription() and data["controls"] == reconcile(data["facts"]), "Historical benchmark")
    return {"rows": len(data["facts"]["patterns"]), "frequency": data["controls"]["visible_frequency"],
            "pairs": len(data["controls"]["pair_counts_visible_patterns_only"]),
            "institution_attributable": False}


def records():
    """Return the complete historical subset and its scope, never an institution key or simulated requests."""
    data = read(FILE)
    validate(data)
    return data


def verify_text(text):
    """Check count, course indicators and total credits using pipe-separated selected web-table text."""
    raw = re.sub(r"MC,\s*POE", "MC, POE", text)
    check("Table 4." in raw and "Table 5." in raw and "More Than 13" in raw, "Table scope")
    t4, t5 = raw.split("Table 5.", 1)
    t4 = t4.split("Table 4.", 1)[1]
    headers = re.findall(r"\(N=(\d+)\)", t4)
    check(list(map(int, headers)) == [*BASES.values(), 12071], "Math bases")
    rows, overall = [], False
    for line in t4.splitlines():
        cols = [s.strip() for s in line.split("|")]
        if len(cols) < 16 or not re.fullmatch(r"\d+\.\d+%", cols[1]):
            continue
        if cols[0] == "(N=12071)":
            check(cols[1:3] == ["24.35%", "2939"], "Overall")
            overall = True
            continue
        check(len(rows) < 30 and not overall, "Unexpected Table 4 row")
        m = MATH[len(rows) // 5]
        n = int(cols[2])
        check(cols[1] == f"{100*n/BASES[m]:.2f}%" and set(cols[6:15]) <= {"X", ""}, "Pattern alignment")
        fields = [code for code, value in zip(COLUMNS, cols[6:15], strict=True) if value]
        fields.extend(cols[15].replace(",", "").split())
        rows.append(entry(m, n, int(cols[5]), " ".join(fields)))
    counts = [(a, int(n)) for a, n in re.findall(r"\|\s*(Yes|No)\s*\|\s*(\d+)\s*\|", t5)]
    check(counts == [(ans, v) for m in MATH for ans, v in zip(("Yes", "No"), LOAD[m], strict=True)], "Table 5")
    check(overall and rows == transcription()["facts"]["patterns"], "Table 4 pattern data")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["check", "compare"])
    parser.add_argument("--text", type=Path, help="UTF-8 selected Tables 4 and 5, pipe separated columns")
    opts = parser.parse_args()
    if opts.mode == "compare":
        if not opts.text:
            parser.error("compare requires --text")
        verify_text(opts.text.read_text(encoding="utf8"))
    print(opts.mode, validate(records()))


if __name__ == "__main__":
    main()
