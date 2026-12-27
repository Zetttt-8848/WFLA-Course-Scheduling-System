"""Georgetown Main Campus: catalog links, pair registration and shared TA denominator."""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import re
import time

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "hoya_links.json"
BASE = Path(__file__).resolve().parents[3] / "catalogs/pathways/georgetown/data"
URLS = {
    "linked": "https://registrar.georgetown.edu/registration/registration-resources/linked-classes/",
    "econ": "https://econ.georgetown.edu/major/",
    "ta": "https://econ.georgetown.edu/application-for-a-ta-position/",
}
MICRO, MACRO, BOTH = "ECON 1001", "ECON 1002", "ECON 1003"


def extract(key, raw):
    from bs4 import BeautifulSoup
    page = BeautifulSoup(raw, "html.parser")
    body = page.select_one("main") or page.body
    text = " ".join(body.get_text(" ").split())
    if key == "linked":
        codes = [" ".join(cell.get_text(" ").split()) for cell in body.select("table td")]
        listed = [c.replace("-", " ") for c in codes if re.fullmatch(r"[A-Z]{3,5}-\d{4}", c)]
        check(all(t in text for t in (
            "Two CRNs will be required to register", "five-digit course reference numbers",
            "Students may not only drop one class", "Students may swap a linked class section",
            "if it has open seats", "the lecture class does not have a waitlist",
            "total number of combined discussion/recitation seats equals the total lecture seats",
            "Winning a seat in a non-lecture class guarantees a seat in the matching linked lecture",
            "will not show on the transcript nor in MyDegree",
        )), "Linked class rules")
        low = sorted(c for c in listed if 1000 <= int(c.split()[1]) < 4000)
        return {"term": None, "listing_count": len(listed), "kept_1000_3999": low,
                "excluded": len(listed) - len(low), "five_digit_crns": 2, "drop_pair": True,
                "swap_open_seat": True, "waitlist": "nonlecture_only",
                "matching_lecture_seat_on_waitlist_win": True,
                "discussion_recitation_total_equals_lecture_total": True,
                "ungraded_child_on_transcript": False}
    if key == "econ":
        check(all(t in text for t in (
            "ECON 1001 (Principles of Microeconomics)", "ECON 1002 (Principles of Macroeconomics)",
            "ECON 1003 (Principles of Economics: Micro & Macro combined)",
            "who have already taken ECON 1001 and/or 1002",
            "received course credit for ECON 1001 and/or 1002 via AP or IB",
            "an additional economics elective", "five (5) economics electives",
            "a score of 5 on the AP exam in Microeconomics and/or Macroeconomics",
            "6 or 7 on the IB Higher Level (HL) exam in Economics",
        )), "Economics routes")
        return {"term": None, "ab_principles": [MICRO, MACRO], "combined_alternative": BOTH,
                "extra_elective_with_combined": 1,
                "combined_excludes_taken_or_ap_ib_credit_for_either": True,
                "ap_by_subject": 5, "ib_economics_hl_for_both": [6, 7]}
    pool = re.search(r"Most semesters, the Economics Department hires (\d+) to (\d+) "
                     r"undergraduates to serve as TAs for its Micro and Macro Principles Courses", text)
    hours = re.search(r"expect to work (\d+) to (\d+) hours per week", text)
    hiring = re.search(r"accepting applications? for the ((?:Spring|Fall) 20\d\d) semester", text)
    check(pool and hours and hiring and all(s in text for s in (
        "Holding weekly recitation/discussion sessions", "Grading", "Holding office hours each week"
    )), "TA scope and semester")
    return {"hiring_for": hiring[1], "range_period": "most semesters",
            "pool": "Micro and Macro Principles", "people": list(map(int, pool.groups())),
            "expected_weekly_hours_per_person": list(map(int, hours.groups())),
            "duties": ["weekly_recitation_or_discussion", "grading", "weekly_office_hours"],
            "observed_people": None, "observed_hours": None, "by_course": None}

def _catalog(codes):
    def source(name):
        return [json.loads(s) for s in (BASE / name).read_text("utf8").splitlines()]

    pages = source("pages.jsonl")
    bank = {table["id"]: table for table in source("tables.jsonl")}
    check(len(pages) == 76 and len(bank) == 91, "Catalog denominator")
    counts = Counter(t for p in pages for t in p["tables"])
    links = []
    for page in pages:
        refs = {}
        for table_no, key in enumerate(page["tables"], start=1):
            for tr, _, relation, tokens, credit, signs, _ in bank[key]["rows"]:
                for course in sorted(set(tokens).intersection(codes)):
                    entry = refs.setdefault(course, {"cells": [], "context": []})
                    entry["cells"].append({"table_id": key, "table_order": table_no, "row": tr,
                                           "relation": relation, "cell_credit": credit, "signals": signs,
                                           "times_linked_by_pages": counts[key]})
        for ctx in page["context"]:
            for row in ctx["rows"]:
                for course in sorted(set(row[2]).intersection(codes)):
                    entry = refs.setdefault(course, {"cells": [], "context": []})
                    entry["context"].append({"tab": ctx["tab"], "row": row[0], "signals": row[3]})
        for course, info in sorted(refs.items()):
            links.append({"course": course, **info, **{k: page[k] for k in
                          ("url", "index_row", "name", "program_id", "degree", "campus_conflict", "degree_conflict")}})
    return links


def _diagnostics(rows):
    return {
        "degree_pages": len({r["index_row"] for r in rows}),
        "page_course_pairs": len(rows),
        "pairs_in_table": sum(bool(r["cells"]) for r in rows),
        "pairs_context_only": sum(not r["cells"] for r in rows),
        "linked_course_codes": len({r["course"] for r in rows}),
        "pairs_on_flagged_pages": sum(r["campus_conflict"] or r["degree_conflict"] for r in rows),
        "pairs_without_program_id": sum(not r["program_id"] for r in rows),
        "principles_1001_and_1002_both_in_tables": len(
            {r["index_row"] for r in rows if r["course"] == MICRO and r["cells"]} &
            {r["index_row"] for r in rows if r["course"] == MACRO and r["cells"]}),
        "table_cells_distinct_across_pages": len({(c["table_id"], c["row"], r["course"])
                                                   for r in rows for c in r["cells"]}),
    }


def collect():
    facts, sources = {}, {}
    for key, url in URLS.items():
        if sources:
            time.sleep(2)
        raw = get(url)
        facts[key] = extract(key, raw)
        sources[key] = source_record(url, raw, facts[key])
    rows = _catalog(facts["linked"]["kept_1000_3999"])
    return {"school_id": "georgetown.edu", "edition": "2026-27", "sources": sources,
            "facts": facts, "catalog_selected_sha256": digest(rows), "controls": _diagnostics(rows)}

def validate(d):
    check((d["school_id"], d["edition"]) == ("georgetown.edu", "2026-27"), "School or edition")
    facts = d["facts"]
    check(set(facts) == set(d["sources"]) == set(URLS), "Source scope")
    for key, url in URLS.items():
        src = d["sources"][key]
        check(src["url"] == url and src["selected_sha256"] == digest(facts[key]), key)
    linked = facts["linked"]
    codes = linked["kept_1000_3999"]
    check(codes == sorted(set(codes)) and linked["listing_count"] == 55 and linked["excluded"] == 17
          and len(codes) == 38 and all(re.fullmatch(r"[A-Z]{3,5} [123]\d\d\d", c) for c in codes),
          "Scope of registration list")
    check(linked["term"] is None and linked["five_digit_crns"] == 2 and linked["drop_pair"]
          and linked["swap_open_seat"] and linked["waitlist"] == "nonlecture_only"
          and linked["matching_lecture_seat_on_waitlist_win"] and not linked["ungraded_child_on_transcript"]
          and linked["discussion_recitation_total_equals_lecture_total"], "Policy mismatch")
    econ, ta = facts["econ"], facts["ta"]
    check(econ["ab_principles"] == [MICRO, MACRO] and econ["combined_alternative"] == BOTH
          and econ["extra_elective_with_combined"] == 1
          and econ["combined_excludes_taken_or_ap_ib_credit_for_either"], "Principles alternatives")
    check(ta["hiring_for"] == "Spring 2027" and ta["range_period"] == "most semesters"
          and ta["people"] == [15, 20] and ta["expected_weekly_hours_per_person"] == [6, 8]
          and all(ta[k] is None for k in ("observed_people", "observed_hours", "by_course")),
          "Unknown actual assignments")
    rows = _catalog(codes)
    check(digest(rows) == d["catalog_selected_sha256"] and d["controls"] == _diagnostics(rows),
          "Frozen degree table changed")
    check(len(rows) == len({(x["url"], x["course"]) for x in rows}) == 348
          and sum(bool(x["cells"]) for x in rows) == 106, "Repeated or missing rows")
    check({r["course"] for r in rows if r["name"] == "Economics, AB"} >= {MICRO, MACRO, BOTH},
          "AB references")
    return [
        {"term": "Linked Classes (undated) × 2026-27 catalog", "registrar_list_count": 55,
         "in_scope": 38, "catalog_pages_total": 76, **d["controls"]},
        {"term": "Most semesters (Spring 2027 hiring page)",
         "usual_tas_low": ta["people"][0], "usual_tas_high": ta["people"][1],
         "expected_weekly_hours_low": 6, "expected_weekly_hours_high": 8},
    ]


def course_rows():
    """All 38 listed lower band codes. A missing frozen catalog hit remains visible."""
    d = read(FILE)
    validate(d)
    codes = d["facts"]["linked"]["kept_1000_3999"]
    refs = _catalog(codes)
    for course in codes:
        pages = [row for row in refs if row["course"] == course]
        yield {"course": course, "school_id": "georgetown.edu", "policy_term": None,
               "registrar_url": URLS["linked"], "catalog_edition": d["edition"],
               "catalog_refs": pages, "page_count": len(pages), "verified_crn_pairs": None,
               "observed_staff": None}


def paired_capacity(lectures, groups):
    """Test one homogeneous lecture/discussion block with one known parent per group.

    lectures: {lecture CRN: seats}, groups: {recitation CRN: [lecture CRN, seats]}.
    A partial or synthetic block is not a finding about the institution.
    """
    check(type(lectures) is dict and type(groups) is dict and lectures and groups, "Nonempty mappings")
    check(not set(lectures).intersection(groups), "A CRN cannot be its own linked partner")
    for crn in (*lectures, *groups):
        check(isinstance(crn, str) and re.fullmatch(r"[0-9]{5}", crn), "Use five digit CRN strings")
    check(all(type(n) is int and n >= 0 for n in lectures.values()), "Invalid lecture capacity")
    seats = Counter()
    for value in groups.values():
        check(isinstance(value, (tuple, list)) and len(value) == 2, "Require one confirmed parent and seats")
        parent, n = value
        check(isinstance(parent, str) and parent in lectures and type(n) is int and n >= 0,
              "Unconfirmed assignment or capacity")
        seats[parent] += n
    check(set(seats) == set(lectures), "Missing a linked group")
    deltas = {k: seats[k] - lectures[k] for k in sorted(lectures)}
    return {"lecture_seats": sum(lectures.values()), "nonlecture_seats": sum(seats.values()),
            "totals_equal": sum(deltas.values()) == 0, "group_minus_lecture": deltas,
            "min_excess_group_seats": sum(max(0, n) for n in deltas.values()),
            "min_unpaired_lecture_seats": sum(max(0, -n) for n in deltas.values()),
            "max_pairs_ignoring_other_constraints": sum(min(seats[k], n) for k, n in lectures.items())}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "georgetown_catalog_linked_components", FILE,
                        "目录引用未证实当期开班、学分抵扣、确切联选 CRN 或人数。助教为通常区间，无逐课实际登记或工时。")


if __name__ == "__main__":
    cli(FILE, validate, collect)
