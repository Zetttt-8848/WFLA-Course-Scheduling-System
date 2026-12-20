"""Rebuild, verify and inspect public MIT degree-chart and prerequisite evidence."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path
import re
import time
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

from .mit_subjects import NUMBER, REVIEW, codes, evaluate, extract_subjects, number, reciprocal_aliases
from .mit_charts import chart_record, gir_lists
from ..model import BASE, digest, packed, read_json, read_rows, write_json, write_rows
from ..plans.collect import AGENT, candidates, read
from ..plans.records import shards
from ..verify import require

TARGET = BASE / "requirements/mit-data"
CACHE = Path("tmp/catalogs/req-cache/mit.edu")
HOST = "catalog.mit.edu"
ROOT = "https://" + HOST
SCHOOL = "mit.edu"
GIR = ROOT + "/mit/undergraduate-education/general-institute-requirements/"
MAJORS = ROOT + "/mit/undergraduate-education/academic-programs/majors/"
SUBJECTS = ROOT + "/subjects/"
VERSION = "mit-sb-1"


def programs():
    result = defaultdict(list)
    for item in candidates(SCHOOL):
        result[item["code"]].append(item)
    for code, records in result.items():
        require(len({p["url"] for p in records}) == 1, f"ambiguous chart {code}")
    return dict(sorted(result.items()))


def urls():
    return {"gir": GIR, "majors": MAJORS, "key": SUBJECTS,
            **{"degree/" + code: entries[0]["url"] for code, entries in programs().items()}}


def subject_urls(raw):
    from lxml import html
    links = html.fromstring(raw.decode("utf8")).xpath(
        '//div[contains(@id,"textcontainer")]//a[starts-with(@href,"/subjects/")]/@href')
    require(links and all(re.fullmatch(r"/subjects/[0-9a-z]+/", p) for p in links), "review subject list")
    return {path.strip("/"): ROOT + path for path in sorted(set(links))}


def cached(folder, url):
    return folder / (digest(url.encode()) + ".html")


def collect(cache):
    """One host and one outstanding public request. Stop on a failed response."""
    require(not cache.resolve().is_relative_to(BASE), "cache must stay outside the release")
    cache.mkdir(exist_ok=True, parents=True)
    robot = RobotFileParser()
    robot.parse(read(ROOT + "/robots.txt", HOST).decode().splitlines())
    pause = max(1.8, robot.crawl_delay(AGENT) or 0)

    def download(url):
        f = cached(cache, url)
        if f.is_file():
            return
        require(url.startswith(ROOT + "/") and robot.can_fetch(AGENT, url), "not public")
        time.sleep(pause)
        raw = read(url, HOST)
        require(b"<html" in raw.lower() and b"Access Denied" not in raw, "unexpected response")
        tmp = f.with_suffix(".part")
        tmp.write_bytes(raw)
        tmp.replace(f)
    for url in urls().values():
        download(url)
    for url in subject_urls(cached(cache, SUBJECTS).read_bytes()).values():
        download(url)


def common(gir):
    """Reviewed rules apply only to the pinned text. A changed page requires re-reading."""
    return {
        "major": {
            "source": "majors", "field": "#textcontainer",
            "usual_declaration_end_year": 1, "declaration_by_end_year": 2,
            "major_count_max": 2,
            "second_major": {
                "registered_undergraduate": True, "different_area": True,
                "min_terms_at_mit": {"regular": 3, "transfer": 2},
                "min_terms_with_declared_major": 1, "both_programs_approve": True,
                "committee": "CoC", "deadline": "Add Date of penultimate term",
                "after_deadline": "case_by_case", "review_below_gpa": 4.0,
                "complete_both_departmental_programs": True, "may_return_after_single_major": False,
                "minors_outside_both_areas_max": 2,
            }
        },
        "sb": {
            "source": "gir", "field": "#textcontainer",
            "regular_terms_at_mit_min": 3, "normally_includes_graduation_term": True,
            "substitution_requires_petition": True, "gir_subjects": 17,
            "science_subjects": 6, "hass_subjects": 8, "rest_subjects": 2, "lab_equivalent": 1,
            "units": {"major": [114, 186], "unrestricted": [48, 138], "overlap": [12, 72],
                      "beyond": [180, 198], "exclude_gir_from_beyond": True, "exclude_rotc_from_beyond": True},
            "normal_load_subject_equivalents": [[6, 6, 0.5], [9, 15, 1], [18, 18, 1.5], [21, 24, 2]]
        },
        "communication": {
            "source": "gir", "field": "#communicationrequirementtextcontainer",
            "ci_h": 2, "ci_m": 2, "ci_h_counted_per_term_max": 1,
            "first_ci_h_or_ci_hw_depends_on_placement": True,
            "minimum_by_end_of_term": [[2, "CI-H or CI-HW", 1], [4, "CI", 2], [6, "CI", 3]],
            "minimum_at_graduation": 4
        },
        "hass": {
            "source": "gir", "field": "#hassrequirementtextcontainer",
            "minimum_subjects": 8, "distribution": ["humanities", "arts", "social sciences"],
            "concentration_subjects_by_field": [3, 4], "distribution_overlap_with_approval_max": 1
        },
        "physical_education": {
            "source": "gir", "field": "#physicaleducationtextcontainer",
            "first_year_entry": {"courses": 4, "points": 8},
            "transfer_entry": {"courses": 2, "points": 4},
            "swimming": ["beginning_swim_class", "pass_swim_test"]
        },
        "science": {"source": "gir", "field": "#sciencerequirementtextcontainer",
                    "one_per_area": True, "area_prefix": "@gir:"},
        "rest": {"source": "gir", "field": "#restrequirementtextcontainer",
                 "subjects": 2, "own_department_max": 1, "joint_subject_exception": True},
        "laboratory": {"source": "gir", "field": "#laboratoryrequirementtextcontainer",
                       "designated_units": 12},
        "pools": gir_lists(gir),
        "subject_key": {"source": "key", "field": "#keytextcontainer",
                        "unmet_prereq_requires_instructor_permission": True,
                        "additional_requirements_possible_in_description": True,
                        "coreq": "simultaneous", "comma_series": "all", "series_ending_or": "any"}
    }


def linked(charts, rules):
    return ({c for chart in charts for t in chart["tables"] for r in t["rows"] for c in r.get("all", ())}
            | {c for pool in rules["pools"].values() for row in pool for c in row["all"]})


def statistics(charts, rules, subjects, sources):
    tables = [t for chart in charts for t in chart["tables"]]
    rows = [r for t in tables for r in t["rows"]]
    refs = linked(charts, rules)
    subject_ids = {s["id"] for s in subjects}
    occurrences = [c for r in rows for c in r.get("all", [])]
    unresolved = {x for r in subjects for k in ["prereq", "coreq"] for x in codes(r[k])} - subject_ids
    return {
        "inventory_entries": sum(len(c["program_ids"]) for c in charts),
        "chart_pages": len(charts), "award_tables": sum(t["role"] == "award" for t in tables),
        "supplements": sum(t["role"] == "supplement" for t in tables),
        "chart_rows": len(rows), "chart_rows_by_type": dict(Counter(r["kind"] for r in rows)),
        "chart_subject_occurrences": len(occurrences), "distinct_chart_subject_ids": len(set(occurrences)),
        "chart_prose_rows_for_review": sum(bool(r.get("review")) for r in rows),
        "option_groups": dict(Counter(g["rule"] for t in tables for g in t["groups"])),
        "gir_options": {k: len(v) for k, v in rules["pools"].items()},
        "distinct_chart_and_gir_subject_ids": len(refs),
        "direct_matches": len(refs & subject_ids), "no_subject_record": sorted(refs - subject_ids),
        "subject_pages": sum(k.startswith("subjects/") for k in sources),
        "subject_records": len(subjects), "distinct_ids": len(subject_ids),
        "level": dict(Counter(r["level"] for r in subjects)),
        "subject_blocks_kept": sum(len(r["origins"]) for r in subjects),
        "explicit_year_pairs": sum(bool(r["terms"][0]["year"]) for r in subjects),
        "explicit_no_prereq": sum(r["prereq"] == "@none" for r in subjects),
        "prereq_parsed": sum(r["prereq"] not in (REVIEW, "@none") for r in subjects),
        "coreq_parsed": sum(r["coreq"] not in (None, REVIEW) for r in subjects),
        "review_needed_in_either_condition": sum(REVIEW in (r["prereq"], r["coreq"]) for r in subjects),
        "unmatched_prereq_or_coreq_ids": len(unresolved),
        "fixed_unit_records": sum(r["units"] is not None for r in subjects),
        "link_counts_by_record": {k: sum(bool(r.get(k)) for r in subjects) for k in
                                  ["same", "same_confirmed", "meets", "credit_excludes", "link_review", "repeatable"]},
        "confirmed_alias_pairs": sum(len(r.get("same_confirmed", ())) for r in subjects) // 2,
    }


def file_digests(folder):
    """Git checkouts may convert text to CRLF. Raw source hashes stay byte-exact."""
    return {p.name: digest(p.read_bytes().replace(b"\r\n", b"\n"))
            for p in sorted(folder.iterdir()) if p.name != "coverage.json"}


def build(cache, out, replay=False):
    require(not out.exists() or not any(out.iterdir()), "use an empty output directory")
    out.mkdir(parents=True, exist_ok=True)
    origin = urls()
    origin.update(subject_urls(cached(cache, SUBJECTS).read_bytes()))
    raw, sources = {}, {}
    prior = read_json(TARGET / "sources.json") if replay else {}
    for key, url in origin.items():
        path = cached(cache, url)
        raw[key] = path.read_bytes()
        access = prior[key]["accessed"] if replay else datetime.fromtimestamp(path.stat().st_mtime).date().isoformat()
        sources[key] = {"url": url, "sha256": digest(raw[key]), "accessed": access,
                        "status": "public_html", "term": None, "effective_cohort": None}
    for key, expected in {
        "gir": "ee297ed2e77d976216a30210e3a1bbc7a63ada574b87c83563f36e231f726ad2",
        "majors": "a8a96fc929a443bb488357d9aa8381bedb584099e02169bd97400001d187b27b",
        "key": "e71b998e33c8d6fafc0286aec5cbb9e447dd19da98ea3ac362ff7c125fa1f8ea",
    }.items():
        require(sources[key]["sha256"] == expected, f"review {key} before applying hand-coded rules")
    if replay:
        require(prior == sources, "changed source pages")
    charts = [chart_record(code, [p["program_id"] for p in entries], raw["degree/" + code])
              for code, entries in programs().items()]
    rules = common(raw["gir"])
    pages = {k: v for k, v in raw.items() if k.startswith("subjects/")}
    subjects, stats = extract_subjects(pages, linked(charts, rules))
    write_json(out / "sources.json", sources)
    write_json(out / "general.json", rules)
    write_rows(out / "charts.jsonl", charts)
    for i, chunk in enumerate(shards(subjects), 1):
        write_rows(out / f"subjects-{i:02d}.jsonl", chunk)
    coverage = {
        "schema": VERSION, "school_id": SCHOOL, "edition": None,
        "scope": "MIT SB charts, GIR lists, U subject IDs and G IDs explicitly in named rows",
        "evidence": "catalog_only", "student_demand": None, "current_offerings": None,
        "field": {"degree": "table.sc_courselist / tr, table.tbl_girs", "subject": "div.courseblock",
                  "general": "general.json field and source references"},
        "blocks": stats, "metrics": statistics(charts, rules, subjects, sources),
        "files": file_digests(out)
    }
    write_json(out / "coverage.json", coverage)
    if replay:
        require(coverage == read_json(TARGET / "coverage.json"), "changed normalized evidence")


def validate_tables(charts, sources):
    by_code = programs()
    require([c["code"] for c in charts] == list(by_code), "chart coverage mismatch")
    for c in charts:
        entries = by_code[c["code"]]
        require(c["program_ids"] == sorted(p["program_id"] for p in entries), "invalid inventory link")
        require(sources[c["source"]]["url"] == entries[0]["url"], "invalid degree source")
        require(any(t["role"] == "award" for t in c["tables"]), "missing award table")
        for i, t in enumerate(c["tables"], 1):
            require(t["table"] == i and t["role"] in {"award", "supplement"}, "invalid table")
            rows = {r["row"]: r for r in t["rows"]}
            require(list(rows) == list(range(1, len(t["rows"]) + 1)), "row numbering")
            for r in rows.values():
                if "units" in r:
                    low, high = r["units"]
                    require(0 <= low <= high, "invalid MIT units")
                if r["kind"] == "bundle":
                    require(r["all"] and all(NUMBER.fullmatch(c) for c in r["all"]), "invalid bundle")
            if t["role"] == "award":
                fields = {r["name"]: r["units"] for r in rows.values() if r["kind"] == "summary"}
                require(set(fields) == {"major", "overlap", "unrestricted", "beyond"}, "degree summary")
                lo, hi = fields["beyond"]
                require(180 <= lo <= hi <= 198, "unexpected beyond-GIR units")
            for g in t["groups"]:
                require(g["at"] in rows, "unresolved menu")
                if g["rule"] == "each_area":
                    require(all(rows[n]["kind"] == "heading" for n in g["headings"]), "unknown area")
                else:
                    require(g["options"] and all(rows[n]["kind"] == "bundle" for n in g["options"]), "menu rows")
                    if g["rule"] == "select" and g["measure"] == "subjects":
                        require(g["range"][1] <= len(g["options"]), "truncated options")


def read_subjects(folder=TARGET):
    return [r for path in sorted(folder.glob("subjects-*.jsonl")) for r in read_rows(path)]


def validate(folder=TARGET):
    snap = read_json(folder / "coverage.json")
    require(snap["schema"] == VERSION and snap["school_id"] == SCHOOL, "wrong release")
    require(snap["files"] == file_digests(folder), "changed artifacts")
    rules = read_json(folder / "general.json")
    sources = read_json(folder / "sources.json")
    charts = read_rows(folder / "charts.jsonl")
    subjects = read_subjects(folder)
    for key, meta in sources.items():
        date.fromisoformat(meta["accessed"])
        url = urls().get(key) if not key.startswith("subjects/") else urljoin(ROOT, key + "/")
        require(meta["url"] == url and re.fullmatch("[0-9a-f]{64}", meta["sha256"]), "invalid provenance")
    validate_tables(charts, sources)
    seen = set()
    for r in subjects:
        require(NUMBER.fullmatch(r["id"]), "invalid subject ID")
        if r["units"] is not None:
            require(len(r["unit_parts"]) == 3 and sum(r["unit_parts"]) == r["units"], "invalid workload")
        for key, i in r["origins"]:
            require(key in sources and i > 0 and (key, i) not in seen, "duplicate subject block")
            seen.add((key, i))
        for k in ("prereq", "coreq"):
            evaluate(r[k], set())
            require(all(NUMBER.fullmatch(x) for x in codes(r[k])), "invalid condition")
    check = [{k: v for k, v in r.items() if k != "same_confirmed"} for r in subjects]
    reciprocal_aliases(check)
    require(check == subjects, "not reciprocal aliases")
    b = snap["blocks"]
    require(len(seen) + b["outside_scope_blocks"] + b["non_single_id_blocks"] == b["observed_blocks"],
            "lost subject blocks")
    require(snap["metrics"] == statistics(charts, rules, subjects, sources), "coverage mismatch")
    return snap["metrics"]


def lookup(subject, completed, concurrent, folder=TARGET):
    """Check listed expressions only. Supplied facts are never stored."""
    subjects = read_subjects(folder)
    entries = {r["id"]: r for r in subjects}
    key = number(subject)
    require(key in entries and len(entries) == len(subjects), "missing or ambiguous subject")

    def expand(values):
        facts = {number(v) for v in values}
        for v in list(facts):
            facts.update(entries.get(v, {}).get("same_confirmed", []))
        for k, options in read_json(folder / "general.json")["pools"].items():
            if k.startswith("@gir:") and any(set(item["all"]) <= facts for item in options):
                facts.add(k)
        return facts
    row = entries[key]
    return {"record": row, "prereq_check": evaluate(row["prereq"], expand(completed)),
            "coreq_check": evaluate(row["coreq"], expand(concurrent)), "registration_eligibility": None}


def check_menu(code, table, at, completed, folder=TARGET):
    """Find a witness for one local chart choice, without implying degree clearance.

    Each ampersand bundle constitutes one option. A course or alias can count
    once inside the menu. Do not auto-apply unreviewed aliases or substitutions.
    """
    charts = {r["code"]: r for r in read_rows(folder / "charts.jsonl")}
    require(code in charts and 1 <= table <= len(charts[code]["tables"]), "unknown chart table")
    t = charts[code]["tables"][table - 1]
    groups = [g for g in t["groups"] if g["at"] == at]
    require(len(groups) == 1, "no unambiguous local choice at this row")
    group = groups[0]
    report = {"code": code, "table": table, "group": group, "local_check": "review",
              "witness_rows": [], "degree_eligibility": None}
    if group["rule"] not in {"select", "one_bundle"}:
        return report
    offered = {s["id"]: s for s in read_subjects(folder)}
    facts = {number(c) for c in completed}
    unit_target = group.get("measure") == "units"
    low, high = group.get("range", [1, 1])
    options = []
    unknown = False
    for row in group["options"]:
        bundle = t["rows"][row - 1]["all"]
        equivalences = [{x, *offered.get(x, {}).get("same_confirmed", ())} for x in bundle]
        if not all(facts & ids for ids in equivalences):
            continue
        subjects = set().union(*equivalences)
        if sum(map(len, equivalences)) > len(subjects):
            unknown = True
            continue
        units = [offered.get(x, {}).get("units") for x in bundle]
        if unit_target and (None in units or any(offered[x].get("repeatable") for x in bundle)):
            unknown = True
            continue
        options.append((row, sum(units) if unit_target else 1, subjects))
    # Subset sum. Remember IDs only while a future option could re-use them.
    states = {(0, frozenset()): []}
    for i, (row, amount, subjects) in enumerate(options):
        future = set().union(*(s for _, _, s in options[i + 1:]))
        new = {}
        for (count, used), witness in states.items():
            new.setdefault((count, used & future), witness)
            if used & subjects or count + amount > high:
                continue
            if count + amount >= low:
                return {**report, "local_check": "met", "witness_rows": witness + [row]}
            new.setdefault((count + amount, (used | subjects) & future), witness + [row])
        states = new
    if not unknown:
        report["local_check"] = "missing"
    return report


def main():
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("--cache", type=Path, default=CACHE)
    cmd.add_argument("--fetch", action="store_true")
    cmd.add_argument("--out", type=Path)
    cmd.add_argument("--replay", action="store_true")
    query = cmd.add_mutually_exclusive_group()
    query.add_argument("--subject")
    query.add_argument("--chart")
    cmd.add_argument("--table", type=int, default=1)
    cmd.add_argument("--row", type=int)
    cmd.add_argument("--completed", nargs="*", default=[])
    cmd.add_argument("--concurrent", nargs="*", default=[])
    args = cmd.parse_args()
    if args.replay and args.out is None:
        cmd.error("--replay needs --out to specify an empty comparison directory")
    if args.fetch:
        collect(args.cache)
    if args.out:
        build(args.cache, args.out, args.replay)
    folder = args.out or TARGET
    metrics = validate(folder)
    if args.chart:
        if not args.row:
            cmd.error("--chart requires --row")
        print(packed(check_menu(args.chart, args.table, args.row, args.completed, folder)))
    elif args.subject:
        print(packed(lookup(args.subject, args.completed, args.concurrent, folder)))
    else:
        print(packed(metrics))


if __name__ == "__main__":
    main()
