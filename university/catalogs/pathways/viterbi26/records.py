"""Rebuild USC engineering sheet evidence without redistributing the source PDFs."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
from pathlib import Path
import re

from ...model import digest, packed, read_json, write_rows
from ...plans.collect import candidates
from ...verify import require
from ..viterbi.records import label as old_id, load_paths as previous
from .charts import AI_TRACKS, CHARTS

BASE = Path(__file__).parent
SCHOOL = "usc.edu"
VERSION = "viterbi-sheets-2026-06-v1"
SOURCES = read_json(BASE / "sources.json")
CIVIL = "CIvil_no-emphasis_2026"
DUP = "CE_Structural_Construction"


def code(value):
    m = re.fullmatch(r"([A-Z]+)(\d{3}[A-Za-z]*)", value)
    require(m, "invalid course code " + value)
    return " ".join(m.groups())


def cell(number, text):
    title, sep, units = text.partition(":")
    units = units if sep else "4"
    require(re.fullmatch(r"\d(?:-\d)?|\?", units), "unexpected units")
    if "-" in units:
        require(int(units[0]) < int(units[-1]), "unit bounds")
    names = re.split(r"[+/]", title.removeprefix("!"))
    codes = [code(n) for n in names if not n.startswith("@")]
    slots = [n[1:] for n in names if n.startswith("@")]
    require(all(slots) and len(set(codes)) == len(codes) and len(slots) <= 1, "malformed cell")
    require(not ("+" in title and "/" in title), "ambiguous choices")
    kind = ("placeholder" if not codes else "mixed_choice" if slots else
            "slash_review" if "/" in title else "one_of" if len(codes) > 1 else "single")
    return {"row": number, "kind": kind, "codes": codes, "units": None if units == "?" else units,
            "slot": slots[0] if slots else None, "recommended": title.startswith("!")}


def load_paths():
    prior = {p["id"]: p for p in previous()}
    index = {p["program_id"]: p for p in candidates(SCHOOL)}
    ai, = [p for p in index.values() if p["name"] == "Artificial Intelligence (BS)"]
    paths = []
    for key, page, folio, panel, legacy, n, start, columns in CHARTS:
        old = old_id(legacy, n) if legacy else None
        entry = str(start) if start else None
        if old:
            source = prior[old]
            degree = index[source["program_id"]]
            track = source["track"]
            require(source["name"] == degree["name"] and source["entry_cs"] == entry,
                    "historical identity check")
        else:
            require(key == "AI", "no directory match")
            degree = ai
            track = None if page == 1 else AI_TRACKS[panel - 1][0]
        terms = []
        for j, encoded in enumerate(columns, start=8-len(columns)):
            terms.append({"year": j // 2 + 1, "season": "spring" if j % 2 else "fall",
                          "items": [cell(i, text) for i, text in enumerate(encoded.split(), 1)]})
        unplaced = []
        if (folio, panel) == (34, 2):
            unplaced = [cell(1, "MATH245"), cell(2, "PHYS152L")]
        evidence = SOURCES["files"][key]
        require(1 <= page <= evidence["pages"], "bad page reference")
        paths.append({"id": f"USC-sheet26-p{folio}-{panel}", "school_id": SCHOOL,
                      **{k: degree[k] for k in ("program_id", "name", "unit_ids")}, "entry_cs": entry,
                      "scope": "full" if len(terms) == 8 else "partial", "track": track,
                      "source": evidence["url"], "chart_file": key, "pdf_page": page, "folio": folio,
                      "panel": panel, "prior_id": old, "terms": terms, "unplaced": unplaced})
    return paths


def term_options(year, season="fall", *, program_id=None):
    """Published examples only. Repeated alternatives have no default assignment."""
    require(type(year) is int and 1 <= year <= 4 and season in {"fall", "spring"}, "year or term")
    for path in load_paths():
        if program_id is not None and program_id != path["program_id"]:
            continue
        for t in path["terms"]:
            if t["year"] == year and t["season"] == season:
                yield {"school_id": SCHOOL, "path_id": path["id"], "program_id": path["program_id"],
                       "name": path["name"], "entry_cs": path["entry_cs"], "track": path["track"],
                       "scope": path["scope"], "folio": path["folio"], "source": path["source"], **t}


def grid(p):
    out = {}
    for t in p["terms"]:
        for i, item in enumerate(t["items"], 1):
            out[t["year"], t["season"], i] = item
    for i, item in enumerate(p.get("unplaced", []), 1):
        out[None, None, i] = item
    return out


def compare(paths):
    """Compare literal ordered codes and displayed units, including blank labels and missing rows."""
    prior = {p["id"]: p for p in previous()}
    for path in paths:
        if not path["prior_id"]:
            continue
        old, new = grid(prior[path["prior_id"]]), grid(path)
        keys = dict.fromkeys([*old, *new])
        for key in keys:
            left, right = old.get(key), new.get(key)
            codes = [x["codes"] if x else None for x in (left, right)]
            units = [x["units"] if x else None for x in (left, right)]
            yield {"path": path["id"], "prior_id": path["prior_id"], "year": key[0],
                   "season": key[1], "row": key[2], "before": codes[0], "after": codes[1],
                   "old_units": units[0], "new_units": units[1],
                   "label_change": codes[0] != codes[1], "units_change": units[0] != units[1],
                   "row_added": left is None, "row_removed": right is None}


def stats(paths):
    terms = [t for p in paths for t in p["terms"]]
    items = [item for p in paths for item in grid(p).values()]
    by_year = [p for p in paths if len({t["year"] for t in p["terms"]
                                       if any(i["codes"] for i in t["items"])}) == 4]
    diffs = list(compare(paths))
    sources = SOURCES["files"]
    return {"files": len(sources), "pdf_pages": sum(v["pages"] for v in sources.values()),
            "directory": len(candidates(SCHOOL)), "linked_directory_ids": len({p["program_id"] for p in paths}),
            "paths": len(paths), "full_grids": sum(p["scope"] == "full" for p in paths),
            "fragments": sum(p["scope"] == "partial" for p in paths),
            "year_term_blocks": len(terms), "unassigned_cells": sum(len(p["unplaced"]) for p in paths),
            "cells": len(items), "coded_cells": sum(bool(i["codes"]) for i in items),
            "cell_kinds": dict(Counter(i["kind"] for i in items)),
            "all_years_with_code_paths": len(by_year),
            "all_years_with_code_ids": len({p["program_id"] for p in by_year}),
            "distinct_course_labels": len({c for i in items for c in i["codes"]}),
            "unknown_units": sum(i["units"] is None for i in items),
            "ranges": sum("-" in (i["units"] or "") for i in items),
            "matched_prior_paths": sum(bool(p["prior_id"]) for p in paths),
            "comparisons": len(diffs), "changed_codes": sum(d["label_change"] for d in diffs),
            "changed_units": sum(d["units_change"] for d in diffs),
            "added_rows": sum(d["row_added"] for d in diffs), "removed_rows": sum(d["row_removed"] for d in diffs),
            "tested_programs": None, "modeled_programs": None}


def verify_sources(folder):
    """Verify exact PDF fingerprints and duplicate image from a local, private cache."""
    import pymupdf
    fingerprints = []
    for key, meta in SOURCES["files"].items():
        path = folder / (key + ".pdf")
        if not path.exists():
            path = folder / meta["url"].split("/")[-1]
        require(digest(path.read_bytes()) == meta["sha256"], "changed PDF " + key)
        with pymupdf.open(path) as doc:
            require(len(doc) == meta["pages"], "changed page count")
            if key in {DUP, CIVIL}:
                fingerprints.append(doc[0].get_pixmap().digest)
    require(len(fingerprints) == 2 and fingerprints[0] == fingerprints[1], "review duplicate")


def progress_rows():
    yield {"school_id": SCHOOL, "term": "2026-06-sheets", "scenario_id": "viterbi_admission_diagrams",
           "run_id": VERSION, "status": "reference_only", "evidence_type": "real_partial",
           "coverage": stats(load_paths()),
           "blocker": "entry_cohort_official_degree_audit_approved_substitutions_and_requests_unknown",
           "artifact_path": "university/catalogs/pathways/viterbi26/README.md"}

def verify():
    from .policies import evidence, REVIEWS
    date.fromisoformat(SOURCES["retrieved"])
    require(digest(packed(SOURCES).encode()) ==
            "7cd9e62620dbd473b7aed24d2a697890626a20d3942edaf9ab925e64f77b9a12", "source review")
    paths = load_paths()
    require(digest(packed(paths).encode()) ==
            "8e3bfb3a90e84dd3eeaada1e24c7ce4a1a466dff6c0efc9530aee18f20ace433", "chart review")
    require({p["chart_file"] for p in paths} == set(SOURCES["files"]), "unaccounted source")
    require(len({p["id"] for p in paths}) == len(paths), "duplicate chart")
    for p in paths:
        if p["entry_cs"]:
            names = [c for item in grid(p).values() for c in item["codes"]]
            require(next(c for c in names if re.match(r"CSCI 10[23]", c)).startswith(
                "CSCI " + p["entry_cs"]), "entry point mismatch")
        require(p["terms"][-1]["year"] == 4 and p["terms"][-1]["season"] == "spring", "column offset")
        if p["folio"] == 61:
            require(sum(i["slot"] == "track-elective" for i in grid(p).values()) ==
                    AI_TRACKS[p["panel"]-1][1], "AI elective count")
        for (year, term, row), item in grid(p).items():
            require((item["units"] is None) == ((p["folio"], p["panel"], year, term, row)
                                               == (48, 2, 4, "spring", 2)), "unit uncertainty")
            require((item["kind"] == "placeholder") == (not item["codes"]), "slot error")
    for k, page, *_ in REVIEWS:
        require(page <= SOURCES["files"][k]["pages"], "review page")
    for rule in evidence():
        require(rule["source"].startswith("https://") and rule["file"] in SOURCES["files"], "policy source")
    return stats(paths)


def tables(paths):
    from .policies import evidence, REVIEWS
    out = {
        "阅读说明": [["指标", "值", "说明"],
                 ["数据性质", "real_partial", "招生示例。所属入学届、选课需求及批准替代均未知。"],
                 ["发布版本", "2026-06", "按公开文件 URL 登记。并非学位审计生效日期。"],
                 ["图表位置", "folio / panel", "纸面页码和自上而下的分图序号。栏内序号同样自上而下。"],
                 ["学分", "units", "原图标注。含可选项和区间，不汇总为必修学分。空白为未知。"],
                 ["字面比较", "codes / units", "以学年、学期、格内行序对齐。空泛类别、顺序含义、资格和先修变化另核。"],
                 ["未定位", 2, "BMEL 的两格无可确认学期。在逐格表单列，不纳入学期匹配。"],
                 *[[key, packed(value), "统计量"] for key, value in stats(paths).items()]],
        "培养图": [["图号", "目录 ID", "学位", "方向", "入门", "范围", "学期数", "对照图号", "PDF 页", "纸面页", "序", "来源"]],
        "逐格记录": [["图号", "年", "学期", "行", "性质", "字面课号", "分类", "学分", "建议", "对齐", "来源"]],
        "逐格对照": [["图号", "此前图号", "年", "学期", "行", "原课号", "新课号", "原学分", "新学分", "课号变动",
                     "学分字段变动", "增行", "减行"]],
        "规则线索": [["文件", "页或字段", "类型", "对象", "原始条件摘要", "核对日", "来源"]],
        "复核项": [["文件", "PDF 页", "位置", "问题", "来源"]],
        "文件索引": [["文件", "页数", "SHA-256", "核对日", "页面", "PDF"]],
    }
    for p in paths:
        out["培养图"].append([p["id"], p["program_id"], p["name"], p["track"], p["entry_cs"],
                             p["scope"], len(p["terms"]), p["prior_id"], p["pdf_page"], p["folio"],
                             p["panel"], p["source"]])
        for (year, season, row), item in grid(p).items():
            out["逐格记录"].append([p["id"], year, season, row, item["kind"], " · ".join(item["codes"]),
                                  item["slot"], item["units"], item["recommended"],
                                  "明确" if year else "待核", p["source"]])
    for d in compare(paths):
        out["逐格对照"].append([d["path"], d["prior_id"], d["year"], d["season"], d["row"],
                               " · ".join(d["before"] or []), " · ".join(d["after"] or []),
                               d["old_units"], d["new_units"], d["label_change"], d["units_change"],
                               d["row_added"], d["row_removed"]])
    for r in evidence():
        out["规则线索"].append([r["file"], r["page_or_field"], r["rule"], r["target"],
                               packed(r["fields"]), r["accessed"], r["source"]])
    for k, page, field, note in REVIEWS:
        out["复核项"].append([k, page, field, note, SOURCES["files"][k]["url"]])
    for k, ref in SOURCES["files"].items():
        for origin in ref["origin"]:
            out["文件索引"].append([k, ref["pages"], ref["sha256"], SOURCES["retrieved"], origin, ref["url"]])
    return out


def export(folder):
    from ....reports import export_book
    from .policies import evidence, REVIEWS
    paths = load_paths()
    folder.mkdir(exist_ok=True, parents=True)
    write_rows(folder / "paths.jsonl", paths)
    write_rows(folder / "differences.jsonl", compare(paths))
    write_rows(folder / "rules.jsonl", evidence())
    write_rows(folder / "reviews.jsonl", ({"chart_file": k, "pdf_page": j, "field": name,
                                           "issue": text, "source": SOURCES["files"][k]["url"]}
                                          for k, j, name, text in REVIEWS))
    export_book(folder / "viterbi26.xlsx", tables(paths))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, help="optional local PDF verification")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.cache:
        verify_sources(args.cache)
    print(packed(verify()))
    if args.out:
        export(args.out)
