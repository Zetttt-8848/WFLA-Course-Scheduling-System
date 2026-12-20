"""Position-based extraction of Vanderbilt School of Engineering advising PDFs."""
from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
from itertools import product
import re

from ...model import clean, digest
from ...verify import require
from .collect import CANONICAL, links, local

EDITION = "2026-2027"
FOOTNOTES = {
    "Computer Science": (
        "requisites", "93cdcb8f973d4a61678fd2afd6128c0d4d5eea6b3b5b5334d031075d759edc64",
        {"page": 1, "group_overlap": [
            {"group": 11, "course": "CS 1151", "may_count_in": [4, 10], "hours": 3,
             "pass_fail": False},
            {"group": 12, "include_in": [4, 9, 10], "hours": 3, "selection": "W_or_1111_English"}]},
    ),
    "Environmental Engineering": (
        "roadmap", "7dae0aa4af77a1e21e8321009d06b490a324fd7fe3151f3e7cd9d5c7ca086362",
        {"page": 1, "group_overlap": [
            {"group": 9, "selection": "Global Perspectives", "include_in": [8, 12], "hours": 6}]},
    ),
    "Electrical and Computer Engineering": (
        "roadmap", "f6ad007ae8e7fa8d41a7c657039e71a3a091e6af5ee33dd10ceaf1253fbb88d2",
        {"page": 1, "review_design_before": ["ECE 4951", "ECE 4961"],
         "advised_sophomore_spring": "CS/ECE 3251"},
    ),
    "Engineering Science": (
        "roadmap", "10c8fbae6dd3ed6f4de46519bcf62e7058bc0715a62627942d3b75655fa58083",
        {"page": 1, "concentration_hours": 24, "approval": ["adviser", "program_director"]},
    ),
}
TARGET = re.compile(r"[A-Z]{2,}(?:/ECE)? \d")
STANDING = {
    "Senior Standing": "senior", "Junior Standing": "junior", "Sophomore Standing": "sophomore",
    "Junior Standing or higher": "junior_or_above",
    "Senior Standing in Mechanical Engineering": "senior_me",
    "Mechanical Engineering major": "me_major",
    "one DE Course": "design_expertise",
    "A course in CS or two semesters of calculus": "cs_or_two_calculus_terms",
}


def formula(label):
    """Options -> simultaneous identifiers. Preserve slash names, no extra seats."""
    label = label.replace("(preferred)", "").strip()
    if label.endswith(" or"):
        label = label[:-3].rstrip()
    if " – " in label:
        label = label.split(" – ", 1)[1]
    prefix = None
    result = []
    for alternative in re.split(r"\s+or\s+", label):
        group = []
        for item in re.split(r"\s*(?:\+|&|/(?=\d))\s*", alternative):
            if item == "ES 1401-1403":
                group.extend(["ES 1401", "ES 1402", "ES 1403"])
                continue
            m = re.fullmatch(r"(?:([A-Z]{2,}(?:/ECE)?) )?(\d{4}[LW]?)", item)
            require(m and (prefix or m[1]), ("unrecognized code", label, item))
            prefix = m[1] or prefix
            group.append(prefix + " " + m[2])
        result.append(group)
    return result


def conditions(raw):
    """Each coded clause is retained separately. Delimiters remain explicit."""
    if raw.startswith("BME 3301 or BME 3301; 3301L"):
        # Unprefixed lab code with unclear semicolon grouping (ECE areas p. 4).
        return [["review", re.findall(r"(?:[A-Z]+ )?\d{4}[LW]?", raw)]]
    mode = "prerequisite"
    out = []
    for item in re.split(r"([;,.])\s*", raw.rstrip(".")):
        if item in (";", ",", "."):
            out[-1].append(item)
            continue
        if item.lower().startswith("prerequisite or corequisite:"):
            mode = "prior_or_concurrent"
            item = item.split(":", 1)[1].strip()
        if re.match(r"Corequisites?:", item, re.I):
            mode = "corequisite"
            item = item.split(":", 1)[1].strip()
        if item == "None":
            out.append(["none", None])
        elif item in STANDING:
            out.append(["qualifier", STANDING[item]])
        else:
            out.append([mode, formula(item)])
    return out


def lines(page):
    return [(round(line["bbox"][0]), round(line["bbox"][1]), s)
            for block in page.get_text("dict")["blocks"] for line in block.get("lines", [])
            if (s := clean("".join(span["text"] for span in line["spans"])).lstrip("_ "))]


def hours(ls):
    return next(int(s.split()[0]) for _, _, s in ls if re.fullmatch(r"\d{3} hours(?: \(minimum\))?", s))


def edition(ls):
    hits = re.findall(r"(20\d\d)\s*[-–]\s*(20\d\d) Catalog Year", " ".join(s for _, _, s in ls))
    require(len(hits) <= 1, "edition ambiguity")
    return "-".join(hits[0]) if hits else None


def roadmap(sheet):
    ls = lines(sheet)
    years = [(y, int(s[-1])) for x, y, s in ls if re.fullmatch("Year [1-4]", s)]
    terms = [(x, y, int(s[-1])) for x, y, s in ls if re.fullmatch("Semester [1-8]", s)]
    require(sorted(t for _, _, t in terms) == list(range(1, 9)), "term headings")
    blocks = []
    for _, top, term in sorted(terms, key=lambda a: a[2]):
        year, = [k for y, k in years if 0 < top - y < 20]
        inside = [(x, y, s) for x, y, s in ls if (x < 270) == (term % 2 == 1) and y > top]
        bottom, total = min((y, int(m[1])) for _, y, s in inside
                            if (m := re.fullmatch(r"Total: (\d+) hours", s)))
        slots = []
        for x, y, s in sorted(inside, key=lambda a: a[1]):
            if y >= bottom or not (m := re.match(r"\((\d+) hours?\)\s*(.*)$", s)):
                continue
            if m[2]:
                label = m[2]
            else:
                label, = [l for x2, y2, l in inside if x2 > x and abs(y - y2) < 4]
            opts = formula(label) if re.search(r"\d", label) else None
            slots.append([y, int(m[1]), opts, label.split(" – ")[0].strip("*") if (
                not opts or " – " in label) else None, "*" in label])
        require(slots, "unreadable term")
        blocks.append({"year": year, "semester": term, "total": total, "slots": slots})
    return {"degree_hours": hours(ls), "periods": blocks}


def rule_row(ls, x, y, label):
    rhs, = [s for x2, y2, s in ls if x2 >= 130 and abs(y - y2) < 3]
    tags = [t for t, cond in (("or_next", label.endswith(" or")), ("preferred", "(preferred)" in label),
                               ("design", "*" in label), ("cs_label", "†" in label),
                               ("noncore_only", "§" in label)) if cond]
    return [y, formula(label.strip("*†§")), conditions(rhs), tags]


def requirements(pdf):
    groups = []
    for x, y, s in lines(pdf[0]):
        if (m := re.fullmatch(r"(\d+[a-d]?)\. (.+) \((\d+)(?:-(\d+))? hours?( minimum)?\)", s)):
            groups.append([y, m[1], m[2], int(m[3]), int(m[4]) if m[4] else None, bool(m[5])])
    grid = lines(pdf[1])
    rules = [rule_row(grid, x, y, label) for x, y, label in grid if x < 100 and TARGET.match(label)]
    return {"minimum": hours(lines(pdf[0])), "group_headings": groups, "rules": rules,
            "prior_edition": edition(grid) != EDITION}


def concentrations(pdf):
    areas, items, rules = {}, [], []
    for no, page in enumerate(pdf, 1):
        ls = lines(page)
        area = layer = None
        for x, y, s in ls:
            if x >= 110:
                continue
            if (m := re.fullmatch(r"Area (\d): (.+)", s)):
                area = int(m[1])
                if str(area) in areas:
                    require(areas[str(area)].replace(", and ", " and ") == m[2], "track rename")
                else:
                    areas[str(area)] = m[2]
            elif s.endswith("Courses:"):
                layer = s.removesuffix(" Courses:")
            elif TARGET.match(s):
                require(area and layer, "unknown concentration")
                if no > 2:
                    rules.append([no, area, layer, *rule_row(ls, x, y, s)])
                else:
                    tags = "".join(ch for ch in ("*", "†", "§") if ch in s)
                    rhs, = [l for x2, y2, l in ls if x2 > 140 and abs(y - y2) < 3]
                    credit = int(re.search(r"\((\d+) hours?\)$", rhs, re.I)[1])
                    items.append([no, area, layer, y, formula(s.strip("*†§")), tags, credit])
    return {"areas": areas, "listed": items, "conditions": rules,
            "page_one_limits": {"gateway_or_ece_depth_hours": 12, "distinct_areas": 2,
                                "hours_each": 6, "maximum_areas_per_course": 1, "include_associated_lab": True,
                                "design_courses_before_ECE4961": 1}}


def extract(cache, programs):
    import pymupdf
    by_program = defaultdict(dict)
    for index, _, url in links(cache, "sheets"):
        path = local(cache, url)
        title = re.search(r"(?:26-27|2026-2027)-(.+?)-(?:Roadmap|Prerequisite|Areas)", Path(url).name)[1]
        program, = [p for p in programs if p["name"] == title.replace("-", " ")]
        record = by_program[program["program_id"]]
        record.update(title=program["name"], program_id=program["program_id"])
        with pymupdf.open(path) as pdf:
            if "Roadmap" in url:
                role, data = "roadmap", roadmap(pdf[0])
            elif "Prerequisite" in url:
                role, data = "requisites", requirements(pdf)
            else:
                role, data = "concentrations", concentrations(pdf)
            require(role not in record, "duplicate program PDF")
            record[role] = {"url": url, "at": index, "sha256": digest(path.read_bytes()),
                            "via": next((k for k, v in CANONICAL.items() if v == url), None),
                            "page_editions": [edition(lines(page)) for page in pdf], **data}
    for record in by_program.values():
        if record["title"] in FOOTNOTES:
            source, fingerprint, data = FOOTNOTES[record["title"]]
            require(record[source]["sha256"] == fingerprint, "footnote revision needs review")
            record[source]["notes"] = data
    return list(by_program.values())


def annotated_sums(groups, notes, target):
    """Check small published ranges after counting all explicit overlaps once."""
    top = {int(g[1]): g for g in groups if g[1].isdigit()}
    variable = {k: range(g[3], g[4] + 1) for k, g in top.items() if g[4]}
    fixed = sum(g[3] for g in top.values() if g[4] is None)
    deductions = 0
    for item in notes["group_overlap"]:
        require(top[item["group"]][3] == item["hours"], "confirm group labels in overlap")
        deductions += item["hours"]
    return {"assume_all_stated_overlaps": deductions, "variable_groups": list(variable),
            "integer_hour_pairs_matching_minimum": [
                list(combo) for combo in product(*variable.values())
                if fixed + sum(combo) - deductions == target
            ]}


def checks(records):
    out = Counter()
    details = {}
    for p in records:
        m, r = p["roadmap"], p["requisites"]
        require(m["page_editions"] == [EDITION] and r["page_editions"][0] == EDITION, "VUSE edition")
        require(r["prior_edition"] == (r["page_editions"][1] != EDITION), "mixed advising editions")
        out["prior_edition_pages"] += int(r["prior_edition"])
        out["pdfs"] += 2
        out["groups"] += len(r["group_headings"])
        out["rules"] += len(r["rules"])
        changes = []
        seen = defaultdict(list)
        years = set()
        require([t["semester"] for t in m["periods"]] == list(range(1, 9)), "semester numbering")
        for t in m["periods"]:
            out["semesters"] += 1
            summed = sum(s[1] for s in t["slots"])
            if summed != t["total"]:
                changes.append([t["semester"], summed, t["total"]])
            for y, value, choices, label, star in t["slots"]:
                require(y > 0 and value >= 0 and (choices or label), "roadmap position")
                out["positions"] += 1
                if not choices:
                    continue
                years.add(t["year"])
                out["coded_positions"] += 1
                out["choice_positions"] += int(len(choices) > 1)
                out["combined_positions"] += int(any(len(b) > 1 for b in choices))
                for option in choices:
                    for code in option:
                        out["code_labels"] += 1
                        seen[code].append(t["semester"])
        out["sample_with_four_year_codes"] += int(years == {1, 2, 3, 4})
        out["term_differences"] += len(changes)
        declared = sum(t["total"] for t in m["periods"])
        lower = sum(g[3] for g in r["group_headings"] if g[1].isdigit())
        out["degree_minimum_matches"] += int(declared == m["degree_hours"] == r["minimum"])
        out["group_floor_differences"] += int(lower != r["minimum"])
        details[p["title"]] = {"term_discrepancies": changes, "printed_terms_sum": declared,
                               "group_heading_floor_sum": lower, "degree_minimum": r["minimum"],
                               "repeated_in_grid": {k: v for k, v in seen.items() if len(v) > 1}}
        if p["title"] in FOOTNOTES:
            key, fingerprint, notes = FOOTNOTES[p["title"]]
            require(p[key]["sha256"] == fingerprint and p[key]["notes"] == notes, "footnote change")
            if "group_overlap" in notes:
                details[p["title"]]["reconciliation"] = annotated_sums(r["group_headings"], notes, r["minimum"])
        rules = r["rules"][:]
        if a := p.get("concentrations"):
            out["pdfs"] += 1
            out["areas"] += len(a["areas"])
            out["area_positions"] += len(a["listed"])
            out["area_rules"] += len(a["conditions"])
            rules.extend(row[3:] for row in a["conditions"])
            lhs = {(pos[1], str(pos[4])) for pos in a["listed"]}
            rhs = {(pos[1], str(pos[4])) for pos in a["conditions"]}
            details[p["title"]]["missing_area_rules"] = [
                [b[1], b[4]] for b in a["listed"] if (b[1], str(b[4])) not in rhs]
            require(len(lhs) == len(a["listed"]) and len(rhs) == len(a["conditions"]) and rhs <= lhs,
                    "unmatched area positions")
        for y, subjects, conditions_list, tags in rules:
            require(y > 0 and subjects and conditions_list, "empty requisite")
            for c in conditions_list:
                require(c[0] in ("none", "review", "qualifier", "prerequisite",
                                 "prior_or_concurrent", "corequisite"), "requisite type")
                out["clauses_" + c[0]] += 1
    return dict(out), details
