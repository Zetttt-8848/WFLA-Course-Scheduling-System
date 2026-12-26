"""Michigan Engineering indexed bulletin facts. Term numbers carry no inferred year or season."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import re

from ...model import digest, packed, read_json, read_rows, write_json
from ...plans.collect import candidates
from ...verify import require
from . import rules

HOME = Path(__file__).resolve().parent
SNAPSHOT = HOME / "coverage.json"
SCHOOL = "umich.edu"
VERSION = "ann-arbor-coe-2025-26-supplements-20261226"
SEALED = {"cee.jsonl": "191a45a9dc6455379580960844fd0e81e3d4c06b8efc59cfca73100c685cf985",
          "facts.jsonl": "cc1d66bad0c3a24c86dc68de55e0d5f8de69caa30cfebd07bade36107b8f217a"}
TRACKS = {7: [("Meteorology", 23, 28), ("Climate Sciences and Impacts Engineering", 31, 37)],
          8: [("Space Science", 21, 29), ("Space Instrumentation", 32, 39)]}
REVIEW = {1: "competing_design_rows", 3: "choose_position_terms_3_4",
          5: "term_totals_do_not_match_6_7", 8: "variable_substitutions_and_track_totals",
          9: "variable_term_6_option",
          11: "term_totals_over_128", 12: "math_row_12_vs_16", 13: "extra_numeric_column",
          20: "later_columns_lack_repeated_header", 22: "term_7_sum_vs_total"}


def engineering():
    return {p["name"]: p for p in candidates(SCHOOL) if p["identity"] == "College of Engineering"}


def sources():
    return read_rows(HOME / "facts.jsonl")


def decode(row):
    index, mark, credits, *by_term = row
    require(type(index) is int and index >= 1 and mark, "row")
    if mark[0].islower():
        require(re.fullmatch("[a-z_]+", mark), "category")
        options = []
    else:
        options = [[rules.code(v) for v in s.split("+")] for s in mark.lstrip("?").split("|")]
    return {"line": index, "category": mark if not options else None, "references_only": mark.startswith("?"),
            "options": options, "labels": list(dict.fromkeys(c for choice in options for c in choice)),
            "credit_total": credits, "by_term": by_term}


def programs():
    directory = engineering()
    seen = {}
    for s in sources():
        p = directory[s["program"]]
        labels = sorted({x for r in s["rows"] for x in decode(r)["labels"]})
        seen.setdefault(p["program_id"], {**p, "variants": []})["variants"].append(
            {**{k: s[k] for k in ("sheet", "url", "pages", "edition", "source_status")}, "labels": labels})
    return list(seen.values())


def interval(value):
    if type(value) is int:
        return (value, value)
    if isinstance(value, str) and (m := re.fullmatch(r"(\d+)[-/](\d+)", value)):
        return int(m[1]), int(m[2])
    return None


def total(values):
    terms = [interval(v) for v in values]
    if None in terms:
        return None
    return [sum(v[0] for v in terms), sum(v[1] for v in terms)]


def reconcile(rows, degree, printed):
    """Arithmetic only. Unknown total cells and conditional choices never masquerade as exact balances."""
    bad_rows, unclear_rows = [], []
    for r in rows:
        values, target = r["by_term"], interval(r["credit_total"])
        calc = total(v for v in values if v is not None)
        if not target or not calc or len(values) != 8:
            unclear_rows.append(r["line"])
        elif target[1] < calc[0] or target[0] > calc[1]:
            bad_rows.append(r["line"])
    computed = [total(r["by_term"][i] for r in rows if r["by_term"][i] is not None)
                if all(len(r["by_term"]) == 8 for r in rows) else None for i in range(8)]
    uncertain, mismatch = [], []
    for i, (values, p) in enumerate(zip(computed, printed, strict=True), 1):
        known = interval(p)
        if not known or values is None:
            uncertain.append(i)
        elif known[1] < values[0] or known[0] > values[1]:
            mismatch.append(i)
        elif known[0] < known[1] or values[0] < values[1]:
            uncertain.append(i)
    printed_sum = total(printed)
    exact = not (uncertain or mismatch or unclear_rows or bad_rows) and printed_sum == [degree, degree]
    return {"term_exact_and_rows_compatible": exact, "computed": computed, "term_mismatch": mismatch,
            "term_uncertain": uncertain, "printed_sum": printed_sum, "row_mismatch": bad_rows,
            "row_uncertain": unclear_rows}


def load_paths():
    directory = engineering()
    result = []
    for s in sources():
        key = s["sheet"]
        p = directory[s["program"]]
        tracks = TRACKS.get(key, [(None, 0, 999)])
        common_before = tracks[0][1]
        for j, (track, lo, hi) in enumerate(tracks):
            rows = [decode(r) for r in s["rows"] if r[0] < common_before or lo <= r[0] <= hi]
            _, degree, *printed = s["totals"][-len(tracks)+j]
            audit = reconcile(rows, degree, printed)
            terms, held = [], []
            for r in rows:
                if len(r["by_term"]) != 8:
                    held.append(r["line"])
            for i, hours in enumerate(printed):
                items = []
                for r in rows:
                    if r["line"] in held or r["by_term"][i] is None:
                        continue
                    # The whole-course cell cannot be placed if it is a multi-term list, a pool,
                    # a zero-credit alternative or a mixed free-text substitution.
                    unplaced = (not r["options"] or r["references_only"] or
                                sum(v is not None for v in r["by_term"]) != 1 or
                                interval(r["by_term"][i]) is None)
                    items.append({"line": r["line"], "credits": r["by_term"][i],
                                  "labels": [] if unplaced else r["labels"],
                                  "options": [] if unplaced else r["options"]})
                terms.append({"year": None, "season": None, "ordinal": i + 1, "credits": hours, "items": items})
            result.append({**{k: s[k] for k in ("sheet", "url", "edition", "pages", "accessed_utc", "source_status")},
                           **{k: p[k] for k in ("name", "program_id", "school_id", "unit_ids")},
                           "id": f"coe:{key}:{j+1}", "track": track, "terms": terms, "rows": rows,
                           "degree_credits": degree, "unplaced_columns": held, "review": REVIEW.get(key),
                           "credit_check": audit})
    return result


def term_options(ordinal, *, program_id=None, include_review=False):
    require(type(ordinal) is int and 1 <= ordinal <= 8, "ordinal must be 1..8")
    if program_id is not None:
        require(any(p["program_id"] == program_id for p in engineering().values()), "unknown CoE program")
    for p in load_paths():
        if program_id and program_id != p["program_id"]:
            continue
        if not include_review and (p["review"] or not p["credit_check"]["term_exact_and_rows_compatible"]):
            continue
        yield {**{k: v for k, v in p.items() if k not in {"rows", "terms"}}, **p["terms"][ordinal-1]}


def build():
    facts, progs, paths = sources(), programs(), load_paths()
    keys = {s["sheet"] for s in facts}
    directory = engineering()
    require(len(directory) == 19 and directory.keys() - {p["name"] for p in progs} ==
            {"Integrated Business and Engineering"}, "directory mismatch")
    require(len(facts) == len(keys) and rules.by_sheet().keys() <= keys, "sheet links")
    for s in facts:
        require(s["url"].startswith("https://bulletin.engin.umich.edu/wp-content/")
                and s["url"].endswith(f'.pdf#page={s["page"]}'), "source")
        require(len(s["rows"]) == len({r[0] for r in s["rows"]}), "duplicate row")
    for p in paths:
        require(len(p["terms"]) == 8 and p["degree_credits"] == 128, "term count")
        require(p["review"] or p["credit_check"]["term_exact_and_rows_compatible"], f"review {p['id']}")
        require(all(t["year"] is t["season"] is None for t in p["terms"]), "unsupported year")
    policy = list(rules.cee())
    require({r["page"] for r in policy} == {197, 199}, "CEE sections")
    require(all(r["terms"] and set(r["terms"]) <= {"fall", "winter", "spring", "summer"} for r in policy),
            "CEE cycle")
    return {"schema": VERSION, "school_id": SCHOOL, "sources": SEALED,
            "summary": {"directory": len(candidates(SCHOOL)), "engineering_primary": len(directory),
                        "engineering_ids": len(progs), "missing_engineering": ["Integrated Business and Engineering"],
                        "documents": len({s["url"].split("#")[0] for s in facts}),
                        "sheets": len(facts), "source_rows": sum(len(s["rows"]) for s in facts),
                        "paths": len(paths), "paths_default": sum(not p["review"] for p in paths),
                        "sample_ids": len({p["program_id"] for p in paths}), "coded_year_ids": 0,
                        "term_positions": sum(len(p["terms"]) for p in paths),
                        "positioned_codes": len({l for p in paths for t in p["terms"] for i in t["items"]
                                                 for l in i["labels"]}),
                        "cee_rows_by_page": dict(Counter(str(r["page"]) for r in policy)),
                        "cee_subject_labels": len({r["subject"] for r in policy}),
                        "exact_term_totals_compatible_rows": sum(
                            p["credit_check"]["term_exact_and_rows_compatible"] for p in paths),
                        "modeled_programs": None, "tested_programs": None},
            "review": [{"id": p["id"], "name": p["name"], "track": p["track"], "issue": p["review"],
                        **p["credit_check"]} for p in paths if p["review"]]}


def verify():
    for name, seal in SEALED.items():
        require(digest((HOME / name).read_bytes().replace(b"\r\n", b"\n")) == seal, "transcription changed")
    report = build()
    require(report == read_json(SNAPSHOT), "snapshot changed")
    return report["summary"]


def progress_rows():
    yield {"school_id": SCHOOL, "term": "mixed_editions", "scenario_id": "ann_arbor_engineering_examples",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(SNAPSHOT)["summary"],
           "blocker": "indexed_pdf_transcription_not_enrollment_or_semester_offerings",
           "artifact_path": "university/catalogs/pathways/annarbor/coverage.json"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.out:
        require(not args.out.exists(), "fresh output required")
        write_json(args.out, build())
    else:
        print(packed(verify()))
