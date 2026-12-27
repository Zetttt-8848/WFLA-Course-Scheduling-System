"""Link sample-plan rows to ACMS support roles, retaining plain-text course alternatives."""
from __future__ import annotations

import json
from pathlib import Path
import re
import time

from ..common import check, digest, get, source_record
from .audit import read, cli, progress
from . import nd_acms, nd_engineering

FILE = "nd_support_paths.json"
GRIDS = Path(__file__).resolve().parents[3] / "catalogs/requirements/leaf/grids/nd.edu-01.jsonl"
CATALOG = "https://catalog.nd.edu/undergraduate/courses/"
EXTRA = {"acms": ("ACMS 20210",), "bios": ("BIOS 40411", "BIOS 42411"), "math": ("MATH 20550", "MATH 22550")}
HISTORICAL = {"civil-engineering-bsce": "Civil Engineering",
              "environmental-engineering-bs": "Environmental Engineering"}
TOKEN = re.compile(r"\b(?:ACMS|MATH|BIOS) [0-9]{5}\b")
TARGETS = {"ACMS " + code for code in nd_acms.TAS + nd_acms.GRADERS}


def _plain(tag):
    return " ".join(tag.get_text(" ").split())


def _grids():
    rows = [json.loads(line) for line in GRIDS.read_text("utf8").splitlines()]
    check(len(rows) == 18 and sum(len(row["plans"]) for row in rows) == 23, "Frozen grid scope")
    return {row["url"].removesuffix("index.html").rstrip("/").split("/")[-1]: row for row in rows}


def _in_scope():
    return {key: g for key, g in _grids().items() if any(
        TARGETS.intersection(c[4]) for p in g["plans"] for b in p["periods"] for c in b["cells"])}


def _facts(key, grid, html):
    tables = html.select("table.sc_plangrid")
    check("2026-2027" in _plain(html) and len(tables) == len(grid["plans"]), "Plan edition")
    result = []
    for t, p in zip(tables, grid["plans"]):
        tr = t.select("tr")
        previous = set()
        selected = []
        for period in p["periods"]:
            for row, col, credits, relation, codes, _ in period["cells"]:
                if not (TARGETS.intersection(codes) or (key in HISTORICAL and "MATH 20550" in codes)):
                    continue
                original = tr[row - 1]
                text = _plain(original)
                options = list(dict.fromkeys(TOKEN.findall(text)))
                check(set(codes) <= set(options) and len(options) in (1, 2)
                      and (len(options) == 1 or " or " in text), "Review original choices")
                check(text.endswith(credits), "Credit value changed")
                anchors = [tok for a in original.select("a[href]") for tok in TOKEN.findall(_plain(a))]
                selected.append({
                    "year_label": period["year"], "term_label": period["term"],
                    "row": row, "column": col, "cell_credit": credits,
                    "original_grid_relation": relation, "original_grid_codes": codes,
                    "anchor_codes": anchors, "displayed_options": options,
                    "prior_mentions": sorted(previous),
                })
            for c in period["cells"]:
                previous.update(s for s in c[4] if s.startswith(("ACMS ", "MATH ", "BIOS ", "PHYS ")))
        if selected:
            result.append({"plan_no": p["table"], "cells": selected})
    return {"program_ids": grid["program_ids"], "archived_url": grid["url"],
            "grid_retrieved": grid["accessed"], "grid_page_sha256": grid["sha256"],
            "plans": result}


def _extra(key, page):
    check("2026-2027" in _plain(page), "Course list edition")
    bank = {}
    for block in page.select(".courseblock"):
        code = _plain(block.select_one(".detail-code"))
        check(code not in bank, "Duplicate code")
        bank[code] = block
    found = {}
    for code in EXTRA[key]:
        if code not in bank:
            found[code] = None
            continue
        block = bank[code]
        credit = re.fullmatch(r"\((3\.5|4|0) Credit Hours\)", _plain(block.select_one(".detail-hours_html")))
        coreq = _plain(block.select_one(".detail-corequisites"))
        check(credit and coreq.startswith("Corequisites: "), code)
        found[code] = {"half_credit_units": int(float(credit[1])*2),
                       "paired_with": coreq.removeprefix("Corequisites: ")}
    return {"blocks_checked": len(bank), "course_lookup": found}


def _urls():
    urls = {key: g["url"].removesuffix("index.html") for key, g in _in_scope().items()}
    return {**urls, **{k: CATALOG + k + "/" for k in EXTRA}}


def collect():
    from bs4 import BeautifulSoup
    facts, sources = {}, {}
    grids = _in_scope()
    for key, url in _urls().items():
        if sources:
            time.sleep(2)
        raw = get(url)
        page = BeautifulSoup(raw, "html.parser")
        facts[key] = _facts(key, grids[key], page) if key in grids else _extra(key, page)
        sources[key] = source_record(url, raw, facts[key])
    return {"school_id": "nd.edu", "edition": "2026-27", "facts": facts, "sources": sources,
            "frozen_grid_digest": digest(_grids())}

def _options(d):
    extras = {code: facts for k in EXTRA for code, facts in d["facts"][k]["course_lookup"].items()}
    stack = {"ACMS " + row["number"]: row for row in nd_acms.rows()}
    for key in _in_scope():
        entry = d["facts"][key]
        for plan in entry["plans"]:
            for cell in plan["cells"]:
                choices = []
                for code in cell["displayed_options"]:
                    if code in stack:
                        base = stack[code]
                        partner = None if not base["corequisite"] else "ACMS " + base["corequisite"]
                        prior = [pre["course"] for pre in base["prerequisites_any"]
                                 if pre["course"] in cell["prior_mentions"]]
                        choices.append({"code": code, "role": base["role_mentioned"],
                                        "half_credit_units": base["half_credit_units"], "partner": partner,
                                        "partner_status": "linked" if partner else "not_listed",
                                        "prior_exact_matches": prior, "course_filter": {
                                            "program": base["program_filter"], "college": base["college_filter"]}})
                    else:
                        aux = extras[code]
                        choices.append({"code": code, "role": None,
                                        "half_credit_units": aux["half_credit_units"] if aux else None,
                                        "partner": aux["paired_with"] if aux else None,
                                        "partner_status": "linked" if aux else "unknown",
                                        "prior_exact_matches": None, "course_filter": None})
                yield {"school_id": "nd.edu", "edition": "2026-27", "page": key,
                       "program_ids": entry["program_ids"], "source": d["sources"][key]["url"],
                       "plan_no": plan["plan_no"], **cell, "options": choices,
                       "required_operator": "as_listed" if len(choices) == 1 else "or",
                       "verified_current_headcount": None}


def _margins():
    result = {}
    for key, name in HISTORICAL.items():
        prior, current = (next(r for r in nd_engineering.rows(yr) if r["program"] == name)
                          for yr in ("2024-25", "2026-27"))
        result[key] = {"historical": prior, "current": current}
    return result


def validate(d):
    expected = _urls()
    check(d["school_id"] == "nd.edu" and d["edition"] == "2026-27" and
          d["frozen_grid_digest"] == digest(_grids()), "Changed source plans")
    check(set(d["sources"]) == set(d["facts"]) == set(expected), "Page coverage")
    for key, url in expected.items():
        src = d["sources"][key]
        check(src["url"] == url and src["selected_sha256"] == digest(d["facts"][key]), key)
    for key, g in _in_scope().items():
        entry = d["facts"][key]
        check(g["program_ids"] == entry["program_ids"] and len(g["program_ids"]) == 1
              and g["sha256"] == entry["grid_page_sha256"] and g["url"] == entry["archived_url"], key)
    courses = {code: entry for k in EXTRA for code, entry in d["facts"][k]["course_lookup"].items()}
    check(courses["ACMS 20210"] is None and d["facts"]["acms"]["blocks_checked"] == 118, "Legacy code")
    for main, aux, credits in (("BIOS 40411", "BIOS 42411", 8), ("MATH 20550", "MATH 22550", 7)):
        check(courses[main] == {"paired_with": aux, "half_credit_units": credits}
              and courses[aux] == {"paired_with": main, "half_credit_units": 0}, "Prefix-sensitive pairing")
    rows = list(_options(d))
    check(len(rows) == len({(r["page"], r["plan_no"], r["row"]) for r in rows}) == 30
          and len({r["page"] for r in rows}) == 6 and
          len({(r["page"], r["plan_no"]) for r in rows}) == 8, "Path coverage")
    mismatches, options, count_30440 = 0, 0, 0
    for row in rows:
        check(row["anchor_codes"] == row["original_grid_codes"], "Anchor drift")
        if row["anchor_codes"] != row["displayed_options"]:
            check(row["displayed_options"] == ["ACMS 20210", "ACMS 20220"]
                  and row["anchor_codes"] == ["ACMS 20220"], "Review additional alternative")
            mismatches += 1
        options += len(row["options"])
        allowed = {int(float(a)*2) for a in row["cell_credit"].split("-")}
        for opt in row["options"]:
            if opt["code"] == "ACMS 30440":
                count_30440 += 1
                check(row["page"] in HISTORICAL and row["year_label"] == "Sophomore Year" and
                      row["term_label"] == "Second Semester" and opt["prior_exact_matches"] == ["MATH 20550"]
                      and opt["course_filter"]["college"] == "engineering", "Engineering route")
            elif opt["code"] == "ACMS 20210":
                check(opt["partner_status"] == "unknown" and opt["half_credit_units"] is None, "No assumptions")
            check(opt["code"] == "ACMS 20210" or opt["half_credit_units"] in allowed, "Credits")
    check((options, mismatches, count_30440) == (37, 3, 2), "Choice coverage")
    for i, entry in enumerate(_margins().values()):
        check(entry["historical"]["years_2_to_4"] == (113, 36)[i] and
              entry["historical"]["year_2"] is None and not entry["current"]["published"],
              "Review headcount match")
    return [{"term": "2026-27 ND ACMS roles × degree grids", "grid_pages_checked": 18,
             "plans_checked": 23, "matched_program_pages": 6, "matched_plans": 8,
             "target_cells": 28, "related_math_cells": 2, "option_occurrences": options,
             "unlinked_legacy_alternatives": mismatches, "matched_30440_plans": count_30440}]


def rows():
    d = read(FILE)
    validate(d)
    yield from _options(d)


def engineering_margins():
    """Do not carry forward an undivided sophomore-through-senior count."""
    validate(read(FILE))
    return _margins()


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "nd_program_grid_acms_assistance", FILE,
                        "仅样表和岗位口径。合并年级不可分摊，目录中没有 ACMS 20210 独立条目，未核开课与实际注册。")


if __name__ == "__main__":
    cli(FILE, validate, collect)
