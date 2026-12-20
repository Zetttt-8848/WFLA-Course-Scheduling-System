"""Departmental plan shares and distinct undergraduate supervision columns in UNC public board packets."""
from __future__ import annotations

from bisect import bisect_right
import re
import unicodedata

from ..common import check, digest, get, source_record
from .audit import cli, progress, read
from . import unc_activity as main

FILE = "unc_supervision.json"
PAGES = {
    "2024-25": {"table5": [25, 26, 27, 28], "teaching": [30, 31, *range(36, 48), 52, 53, 54, 57, 58]},
    "2025-26": {"table5": [47, 48, 49, 50], "teaching": [52, 53, *range(58, 69), 73, 74, 75, 76]},
}
TEACHING = ["unit_faculty", "ug_supervision", "ug_pct", "masters_chair", "masters_pct",
            "doctoral_chair", "doctoral_pct", "graduate_teaching_trainees", "graduate_research_trainees"]
META = {
    "school_id": "unc.edu", "packet_pages": PAGES,
    "scope": "Selected Section 6 Teaching Metrics and Table 5 in UNC-Chapel Hill annual workload reports.",
    "ug_supervision": "Faculty teaching or supervising undergraduate research, creative work, practica or theses.",
    "teaching_columns": TEACHING, "table5_columns": ["workplans", *main.SHARES],
    "within_unit_only": "A faculty member can appear in multiple activities. Administrative unit rows overlap totals.",
    "percent": "Published integer percentages retained, even on zero denominators. No inferred numerator.",
    "missing": "Blank numeric column in the published table, not a zero. No reconciliation by imputation.",
    "not_observed": ["distinct campus-wide faculty teaching any undergraduate classes",
                     "university counts of undergraduate students supervised by these faculty",
                     "current instructor availability or teaching schedules"],
}
ARTS, MED, HEALTH = main.ARTS, main.MED, main.HEALTH
CENTERS = "Centers, Institutes & Administration"
GROUPS = {
    ARTS: ["Fine Arts", "Humanities", "Natural Sciences & Math", "Social Sciences"],
    MED: ["Basic Sciences", "Clinical"],
    HEALTH: ["Departments"],
}
RANGE = [220, 280, 325, 382, 435, 486, 530, 580, 660, 745]


def number(value):
    return int(value) if value.isascii() and value.isdigit() else main.number(value)


def table5(pages, year):
    result = []
    group = []
    for i in PAGES[year]["table5"]:
        body = pages[i].split("Actual % Total ", 1)[1].split(" Section 6:")[0].strip()
        end = 0
        for m in re.finditer(r"(.+?) ([\d,]+) ((?:\d+% ){4}100%)(?: |$)", body):
            check(end == m.start(), "Table 5 order")
            end = m.end()
            name, count, percentages = m.groups()
            raw_name = name
            if name == "University Total":
                check(not group, "UNC total")
                path = []
            elif name == "Division Total":
                check(len(group) == 2, "Division total")
                path, group = group, []
            elif name.endswith(" Total"):
                check((name == HEALTH + " Total") == (group == [HEALTH]), name)
                path, group = [name.removesuffix(" Total")], []
            else:
                for prefix, parent in main.PREFIX.items():
                    if name.startswith(prefix):
                        check(not group, name)
                        name, group = name.removeprefix(prefix), parent
                        break
                path = group + [name] if name != "Health Sciences" else [MED, name]
            values = [number(count), *[int(v[:-1]) for v in percentages.split()]]
            check(not re.search(r"\d", raw_name), "Unparsed value")
            result.append({"page": i, "printed_label": raw_name, "path": path,
                           "aggregate": raw_name.endswith(" Total"), "values": values})
        check(end == len(body), "Table 5 trailing text")
    intro = pages[PAGES[year]["table5"][-1]]
    match = re.search(r"reported only for the ([\d,]+) faculty who met .+?approved workplan for " + year, intro)
    return result, main.number(match[1])


def coordinates(page):
    """Keep the teaching block only. Long dashes and blanks never shift later columns to the left."""
    words = page.get_text("words")
    y0, = [y for x, y, _, _, word, *_ in words if word == "Undergraduate" and 260 < x < 315]
    start = y0 + 26
    end = next((y for x, y, _, _, word, *_ in words if word == "Metrics" and y > start), 558)
    rows = {}
    for x, y, x1, _, word, *_ in words:
        if start < y < end - 4:
            rows.setdefault(round(y), []).append((round((x + x1) / 2), word))
    return [rows[y] for y in sorted(rows) if any(re.fullmatch(r"[\d,]+", s) for _, s in rows[y])]


def decode(words):
    numbers = [None] * len(TEACHING)
    labels = []
    for x, text in words:
        if x < RANGE[0]:
            labels.append(text)
            continue
        column = bisect_right(RANGE, x) - 1
        check(0 <= column < len(numbers) and numbers[column] is None, "Teaching cell collision")
        check(text.endswith("%") == (column in {2, 4, 6}), "Misaligned percent column")
        numbers[column] = number(text.rstrip("%"))
    check(labels and numbers[0] is not None, "Missing unit")
    return " ".join(labels), numbers


def teaching(geo, year):
    p = PAGES[year]["teaching"]
    rows = []
    order = {k: 0 for k in GROUPS}
    for page in p:
        body = geo[page]
        if page in p[:2]:
            school = ARTS
        elif page in ((46, 47) if year == "2024-25" else (67, 68)):
            school = MED
        elif year == "2024-25" and page == 54:
            school = HEALTH
        else:
            check(len(body) == 1, "One school row expected")
            school = None
        for words in body:
            label, numbers = decode(words)
            if school is None:
                path = [label]
            elif label == "GRAND TOTAL":
                path = [school]
            elif label in (CENTERS, "Health Sciences"):
                path = [school, label]
            elif label in ("Division Total", "Total"):
                path = [school, GROUPS[school][order[school]]]
                order[school] += 1
            else:
                path = [school, GROUPS[school][order[school]], label]
            rows.append({"page": page, "printed_label": label, "path": path, "values": numbers,
                         "aggregate": label in {"Division Total", "Total", "GRAND TOTAL"}})
    check(order == {ARTS: 4, MED: 2, HEALTH: int(year == "2024-25")}, "Teaching group count")
    return rows


def validate_teaching(rows):
    out = {"ratio_discrepancies": [], "no_ratio_base": [], "aggregate_checks": []}
    by_path = {tuple(row["path"]): row for row in rows}
    check(len(by_path) == len(rows), "Repeated teaching path")
    for path, row in by_path.items():
        check(len(path) == 1 or path[:-1] in by_path, path)
        values = row["values"]
        check(len(values) == len(TEACHING) and all(x is None or type(x) is int and x >= 0 for x in values), path)
        n = values[0]
        check(n is not None, path)
        if n == 0:
            out["no_ratio_base"].append(list(path))
        for index in (1, 3, 5):
            x, pct = values[index:index + 2]
            if x is None:
                check(pct is None, path)
                continue
            check(x <= n and pct is not None and pct <= 100, (path, values))
            if n and abs(200 * x - 2 * pct * n) > n:
                out["ratio_discrepancies"].append([list(path), TEACHING[index], x, n, pct])
        children = [r["values"] for key, r in by_path.items() if key[:-1] == path]
        check(bool(children) == row["aggregate"], path)
        if not children:
            continue
        deltas = {}
        for index in (0, 1, 3, 5, 7, 8):
            observed = [r[index] for r in children if r[index] is not None]
            diff = sum(observed) - values[index] if observed and values[index] is not None else None
            if diff != 0 or len(observed) != len(children):
                deltas[TEACHING[index]] = {"missing_children": len(children) - len(observed),
                                           "visible_sum_minus_published": diff}
        out["aggregate_checks"].append({"path": list(path), "children": len(children), "exceptions": deltas})
    return out


def reconcile(x, base):
    plans = {tuple(row["path"]): row for row in x["table5"]}
    check(len(plans) == len(x["table5"]) and plans[()]["values"][0] == base["workplan_population"], "Plan total")
    percentages, comparisons, plan_diffs = [], [], []
    for path, row in plans.items():
        check(not path or path[:-1] in plans, path)
        v = row["values"]
        check(len(v) == 6 and type(v[0]) is int and v[0] > 0 and v[-1] == 100 and
              all(type(a) is int and 0 <= a <= 100 for a in v[1:]), path)
        if sum(v[1:5]) != v[-1]:
            percentages.append([list(path), sum(v[1:5]) - v[-1]])
        children = [item["values"][0] for k, item in plans.items() if k and k[:-1] == path]
        check(bool(children) == row["aggregate"], path)
        if children:
            plan_diffs.append({"path": list(path), "child_count": len(children),
                               "sum_minus_printed": sum(children) - v[0]})
        if len(path) < 2:
            k = "University Total" if not path else path[0].replace("Info and Libr Sci", "Info & Library Sci")
            earlier = base["table3"][k]
            if earlier != v:
                comparisons.append({"path": list(path), "table3": earlier, "table5": v})
    out = validate_teaching(x["teaching"])
    units = {r["path"][0]: r["values"] for r in x["teaching"] if len(r["path"]) == 1}
    missing = [key for key, row in units.items() if row[1] is None]
    faculty = sum(row[0] for row in units.values())
    out.update({"teaching_units": len(units), "section6_faculty_row_sum": faculty,
                "faculty_rows_minus_section6_intro": faculty - x["section6_population_text"],
                "faculty_rows_minus_table5": faculty - plans[()]["values"][0],
                "ug_supervision_sum_visible_top_rows": sum(row[1] for row in units.values() if row[1] is not None),
                "ug_missing_top_rows": missing,
                "ug_missing_leaf_rows": sum(not r["aggregate"] and r["values"][1] is None for r in x["teaching"]),
                "table5_percentage_sum_minus_100": percentages, "table3_vs_table5": comparisons,
                "table5_aggregates": plan_diffs})
    return out


def collect():
    import pymupdf
    sources, facts = {}, {}
    base = read(main.FILE)
    main.validate(base)
    for year, url in main.URL.items():
        raw = get(url, maximum=18_000_000)
        p = PAGES[year]
        with pymupdf.open(stream=raw, filetype="pdf") as doc:
            pages = {i: unicodedata.normalize("NFKC", " ".join(doc[i-1].get_text().split())) for i in p["table5"]}
            geo = {i: coordinates(doc[i-1]) for i in p["teaching"]}
        plans, intro = table5(pages, year)
        facts[year] = {"table5": plans, "section6_population_text": intro, "teaching": teaching(geo, year)}
        sources[year] = source_record(url, raw, facts[year])
    d = {**META, "sources": sources, "facts": facts,
         "controls": {y: reconcile(v, base["facts"][y]) for y, v in facts.items()}}
    validate(d)
    return d


def validate(doc):
    base = read(main.FILE)
    main.validate(base)
    check(all(doc[k] == v for k, v in META.items()), "UNC definitions")
    check(set(doc["facts"]) == set(doc["sources"]) == set(doc["controls"]) == set(PAGES), "UNC report pair")
    summary = []
    for year, f in doc["facts"].items():
        src = doc["sources"][year]
        check(src["url"] == main.URL[year] and src["selected_sha256"] == digest(f) and
              src["observed_sha256"] == base["sources"][year]["observed_sha256"], year)
        checks = reconcile(f, base["facts"][year])
        check(checks == doc["controls"][year], year)
        summary.append({"term": year, "workplan_rows": len(f["table5"]), "teaching_rows": len(f["teaching"]),
                        "units": checks["teaching_units"], "ug_missing_leaf_rows": checks["ug_missing_leaf_rows"],
                        "population_difference": checks["faculty_rows_minus_section6_intro"],
                        "unduplicated_ug_teaching_count_available": False})
    return summary


def progress_rows():
    doc = read(FILE)
    yield from progress(doc, validate(doc), "unc_workplans_ug_supervision", FILE,
                        "teaching_includes_supervision_only_selected_metrics_no_verified_unduplicated_total")


if __name__ == "__main__":
    cli(FILE, validate, collect)
