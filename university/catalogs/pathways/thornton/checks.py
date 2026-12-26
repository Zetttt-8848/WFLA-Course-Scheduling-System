"""Compare printed plans and sheets. Audit signals are neither corrections nor registration decisions."""
from __future__ import annotations

from collections import Counter, defaultdict

from ...verify import require
from . import grid


def _index(plan):
    result = defaultdict(list)
    for term in plan["terms"]:
        for item in term["items"]:
            if item["kind"] == "course":
                code, = item["codes"]
                require("X" not in code, "placeholder in named course")
                result[code].append([term["year"], term["season"], item["slot"], item["y"]])
    return result


def _sheet_sums(sheet):
    # Missing heading numerals are not synthesized from the degree total.
    values = [p["header_units"] for p in sheet["groups"]]
    return sum(values) if None not in values else None


def year_checks(plan):
    terms = plan["terms"]
    require([(r["year"], r["season"]) for r in terms] ==
            [(y, k) for y in range(1, 5) for k in ("fall", "spring")], "semester order")
    for t in terms:
        require(sum(i["units"][0] for i in t["items"] if i["units"]) == t["total"], "term units")
        require(all(i["kind"] == "milestone" for i in t["items"] if i["units"] is None), "unresolved units")
    require(sum(t["total"] for t in terms) == plan["printed_sum"], "term sum")
    require({t["year"] for t in terms if any(v["kind"] in grid.NAMED for v in t["items"])} == {1, 2, 3, 4},
            "review annual coverage")


def _when(pos):
    return pos[0] * 2 + int(pos[1] == "spring")


def audit(plans, sheets):
    by_key = {s["file"]: s for s in sheets}
    require(len(sheets) == len(by_key), "duplicate requirement sheet")
    warnings, years, sequences = [], [], []
    looked_up = 0
    for s in sheets:
        units = _sheet_sums(s)
        if units and units != s["degree_units"]:
            warnings.append({"check": "group_headers_vs_degree", "file": s["file"],
                             "printed": units, "degree_units": s["degree_units"]})
    single_season = {"Fall": "fall", "Fa": "fall", "Biennial/Fa": "fall", "Spring": "spring",
                     "Sp": "spring", "Biennial/Sp": "spring"}
    for p in plans:
        year_checks(p)
        sheet = by_key[p["sheet_file"]]
        require(sheet["degree_units"] == p["degree_units"], "sheet degree total differs")
        if p["degree_units"] != p["printed_sum"]:
            warnings.append({"check": "semester_sum_vs_degree", "file": p["file"],
                             "printed": p["printed_sum"], "degree_units": p["degree_units"]})
        lookup = _index(p)
        terms = {(t["year"], t["season"]): t for t in p["terms"]}
        bold_rows = defaultdict(list)
        for t in p["terms"]:
            for i in t["items"]:
                if grid.BOLD_NOTE in i["flags"]:
                    bold_rows[i["codes"][0]].append([t["year"], t["season"], i["slot"], i["y"]])
        for code, positions in bold_rows.items():
            if len({row[0] % 2 for row in positions}) > 1:
                warnings.append({"check": "consecutive_years_under_biennial_note", "file": p["file"],
                                 "code": code, "positions": positions})
        for row in sheet["semester_rows"]:
            label = row["label"]
            if row["kind"] != "course" or label not in lookup:
                continue
            ref = {"file": p["file"], "sheet": sheet["file"], "sheet_y": row["y"], "code": label}
            for pos in lookup[label]:
                if row["semester"] in single_season:
                    looked_up += 1
                    if single_season[row["semester"]] != pos[1]:
                        warnings.append({**ref, "check": "single_season_mismatch", "sheet_term": row["semester"],
                                         "position": pos})
                if row["calendar_label"]:
                    entry_year = p["catalogue_year"]
                    projected = entry_year+pos[0]-1+int(pos[1] == "spring")
                    date = pos[1].title()+" "+str(projected)
                    years.append({**ref, "position": pos, "assuming_fall_entry": entry_year,
                                  "projected": date, "printed": row["calendar_label"]})
                    require(grid.BOLD_NOTE in terms[pos[0], pos[1]]["items"][pos[2]-1]["flags"], "review date marking")
                for prior in row["prerequisite_labels"]:
                    if "/" in prior:
                        continue
                    earlier = [q for q in lookup.get(prior, []) if _when(q) < _when(pos)]
                    sequences.append({**ref, "position": pos, "prerequisite": prior, "earlier_positions": earlier})
    return {"warnings": warnings, "warning_types": dict(Counter(w["check"] for w in warnings)),
            "positions_compared_to_single_season": looked_up, "year_comparisons": years,
            "literal_prerequisite_comparisons": sequences}
