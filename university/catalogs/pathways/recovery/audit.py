"""Independent reconstruction of credit from original titles, rules and semester witnesses."""
from __future__ import annotations

from collections import Counter
import csv
import re
from pathlib import Path

from ...verify import require

ROOT = Path(__file__).resolve().parent
OUTCOMES = {
    "Mathematical and Statistical Sciences": ("historical", "cmu08", "2008-10", (1, 2, 3, 4)),
    "Applied Multilingual Studies": ("historical", "cmu25ams", "2025-26", (3, 4)),
    "Social and Political History": ("historical", "cmu25history", "2025-26", (1, 3, 4)),
    "Middle Eastern Languages & Cultures, BA: Hebrew and Judaic Studies": ("current", "penn", "2026-27", ()),
    "Business Analytics (BANA-MS)": ("excluded", None, None, ()),
    "Urban Planning": ("conflict", None, None, ()),
    "Art & Design": ("conflict", None, None, ()),
    "Agricultural & Biological Engineering Sciences": ("conflict", None, None, ()),
    "BS/MS in Environmental Sciences and Environmental Health": ("conflict", None, None, ()),
}


def check_units(key, row):
    r = row["rules"]
    if key == "penn":
        require(r["general_and_free"] + r["language_or_replacement"] + r["breadth"] +
                sum(r["attributes"].values()) + r["concentration_paper"] ==
                r["degree_units_min"] == sum(row["plan"]["terms"]) == 34, "Penn CU arithmetic")
        require(row["plan"] == {"first_year": 1, "kind": "load_only", "terms": [4] * 4 + [4.5] * 4},
                "Penn workload is not a code schedule")
    elif key == "cmu25history":
        require(r["general_education_units"] + r["required_units"] + r["survey_units"] +
                r["electives_units"] == r["major_units"] == 93 and r["degrees"] == ["BA", "BS"]
                and r["writing_min_grade"] == "C", "SPH common major requirements")
    elif key == "cmu25ams":
        require([u + r["foundations_units"] + r["theory_analysis_units"] for u in r["core_units"]]
                == r["major_units"] == [108, 114] and r["degrees"] == ["BA"], "AMS major unit range")
    elif key == "cmu08":
        require(r["degree_units"] == 360 and r["mathematics"] + r["probability_statistics"] +
                r["data_analysis"] + r["statistics_electives"] == 166 and
                r["other_joint_core_range"] == [103, 107], "archived BS units")


def recount(rows, sources):
    """Ignore production metric labels and check independent year sets in the same table."""
    with (ROOT.parent / "reach15" / "remaining.csv").open(encoding="utf-8", newline="") as stream:
        original = {r["name"]: r["program_id"] for r in csv.DictReader(stream)}
    require(original.keys() == OUTCOMES.keys() and rows.keys() == set(original.values()), "identity set")
    claims = set()
    for title, pid in original.items():
        status, key, edition, years = OUTCOMES[title]
        row = rows[pid]
        require((row["decision"], row["primary"]) == (status, key), "unsupported current or prior credit")
        if not key:
            require(not {"codes", "rules", "plan"}.intersection(row), "comparison imported as undergraduate")
            continue
        require(sources[key]["edition"] == edition, "date mismatch")
        url = sources[key]["url"]
        check_units(key, row)
        pattern = r"\d{2}-\d{3}" if pid.startswith("cmu.edu/") else r"MELC \d{4}"
        require(len(set(row["codes"])) >= 2 and all(re.fullmatch(pattern, c) for c in row["codes"]),
                "two complete requirement codes needed")
        claims.update({("evidence", pid, url), ("named_list", pid, url)})
        if key == "penn":
            continue
        table = row["plan"]
        anchors = {table["first_year"] + i // 2 for i, code in enumerate(table["terms"])
                   if code in row["codes"]}
        require(tuple(sorted(anchors)) == years and table["kind"] == "sample", "sample year set changed")
        claims.update({("sample", pid, url), ("sample_with_year_code", pid, url)})
        if len(anchors) == 4:
            claims.add(("sample_with_four_year_codes", pid, url))
    return claims


def reconcile(before, result, claims):
    """Recompute totals from all school rows, preserving unchecked values and every denominator."""
    left = {r["school_id"]: r for r in before["schools"]}
    right = {r["school_id"]: r for r in result["schools"]}
    require(len(left) == len(right) == len(result["schools"]) == 41 and left.keys() == right.keys(),
            "41 unique original schools required")
    changes = Counter((pid.split("/")[0], m) for m, pid, _ in claims)
    for school, prev in left.items():
        row = right[school]
        require(all(row[k] == prev[k] for k in ("primary", "expanded_unit", "directory_term")),
                "denominator drift")
        for measure in before["summary"]:
            old = prev["counts"][measure]
            expected = old + changes[school, measure] if old is not None else None
            require(row["counts"][measure] == expected, "incorrect school credit")
    for measure in before["summary"]:
        values = [row["counts"][measure] for row in right.values() if row["counts"][measure] is not None]
        require(result["summary"][measure] == {"program_ids": sum(values), "checked_schools": len(values),
                "positive_schools": sum(x > 0 for x in values)}, "incorrect coverage summary")
    for metric in ("no_link_in_scope", "evidence_without_sample"):
        require(sum(row["counts"][metric] for row in right.values()) == result["directory"][metric],
                "open counts differ")
    require(result["directory"]["primary"] == sum(r["primary"] for r in right.values()) == 4332 and
            result["directory"]["no_link_in_scope"] == 5, "unchanged total and five outstanding IDs needed")
