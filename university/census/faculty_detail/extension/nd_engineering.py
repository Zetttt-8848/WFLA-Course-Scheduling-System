"""Notre Dame public engineering program tables, 2023–24 to 2026–27. No reconstructed class years."""
from __future__ import annotations

import argparse
import json
import re
from time import sleep

from ..common import check, digest, get, source_record
from .audit import progress, read

FILE = "nd_engineering.json"
YEARS = ("2023-24", "2024-25", "2025-26", "2026-27")
URLS = {
    "ceees": "https://ceees.nd.edu/undergraduate/program-outcomes-and-performance-criteria/",
    "aero": "https://ame.nd.edu/undergraduate/aerospace-engineering-accreditation/",
    "mech": "https://ame.nd.edu/undergraduate/mechanical-engineering-accreditation/",
    "cs": "https://cse.nd.edu/undergraduate/computer-science-accreditation/",
    "comp": "https://cse.nd.edu/undergraduate/computer-engineering-accreditation/",
    "ee": "https://ee.nd.edu/undergraduate/accreditation/",
    "cbe": "https://cbe.nd.edu/undergraduate/accreditation/",
}
PROGRAMS = {"ceees": ("Civil Engineering", "Environmental Engineering"),
            "aero": ("Aerospace Engineering",), "mech": ("Mechanical Engineering",),
            "cs": ("Computer Science",), "comp": ("Computer Engineering",),
            "ee": ("Electrical Engineering",), "cbe": ("Chemical Engineering",)}
LEVELS = ("aero", "mech", "ee")
LAST = {"ee": "2026-27", "cbe": "2023-24"}


def _period(text):
    m = re.fullmatch(r"(20\d\d)\s*[-–]\s*((?:20)?\d\d)", text)
    check(m and (int(m[1])+1) % 100 == int(m[2]) % 100, "Year format")
    return m[1]+"-"+m[2][-2:]


def _plain(el):
    return " ".join(el.get_text(" ", strip=True).split())


def _parse(key, raw):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(raw, "html.parser")
    out = []
    for table, name in zip(soup.select("table"), PROGRAMS[key], strict=True):
        title = _plain(table.find_previous(["h2", "h3", "h4"]))
        expected = (name if key == "ceees" else "Annual Enrollment and Graduation Data" if key == "cbe"
                    else "Program Enrollment and Degree Data")
        check(title == expected, "Heading "+key)
        head, *body = table.select("tr")
        labels = _plain(head)
        correct = ("Academic Year 2nd Year 3rd Year 4th Year Degrees Awarded" if key in LEVELS else
                   "Academic Year Total Undergraduates (2nd – 4th year) Bachelor Degrees Awarded" if key == "ceees"
                   else "Academic Year 2nd-4th Year Degrees Awarded")
        check(labels == correct, "Column headings "+key)
        extracted = {}
        for tr in body:
            cells = [_plain(c) for c in tr.select("th,td")]
            if not cells or not cells[0].startswith(("2023", "2024", "2025", "2026")):
                continue
            yr = _period(cells[0])
            check(yr in YEARS and yr not in extracted, "Period")
            n = 3 if key in LEVELS else 1
            check(len(cells) in (n+1, n+2) and all(x.isdecimal() for x in cells[1:n+1]), "Enrollment cells")
            nums = list(map(int, cells[1:n+1]))
            degree = cells[n+1] if len(cells) == n+2 else ""
            check(degree in ("", "–", "-") or degree.isdecimal(), "Degree")
            extracted[yr] = {"year_as_printed": cells[0], "enrollment": nums,
                             "degree_count": int(degree) if degree.isdecimal() else None,
                             "degree_missing_as": None if degree.isdecimal() else ("dash" if degree else "blank")}
        out.append({"program": name, "table_heading": title, "column_labels": labels,
                    "grades_separate": key in LEVELS, "records": dict(sorted(extracted.items()))})
    return out


def collect(only=None):
    d = {"school_id": "nd.edu", "facts": {}, "sources": {}}
    wanted = set(URLS) if only is None else set(only)
    check(wanted and wanted <= set(URLS), "Unknown URL group")
    for key, url in URLS.items():
        if key not in wanted:
            continue
        if d["facts"]:
            sleep(1.5)
        raw = get(url)
        facts = _parse(key, raw)
        d["facts"][key] = facts
        d["sources"][key] = source_record(url, raw, facts)
    return d


def _rows(d, yr):
    for key, tables in d["facts"].items():
        for t in tables:
            r = t["records"].get(yr)
            separate = r and t["grades_separate"]
            yield {"program": t["program"], "academic_year": yr, "published": r is not None,
                   "years_2_to_4": sum(r["enrollment"]) if r else None,
                   "year_1": None, **{f"year_{i+2}": r["enrollment"][i] if separate else None for i in range(3)},
                   "reported_years": "separate" if separate else "combined" if r else None,
                   "degree_count": r and r["degree_count"], "url": d["sources"][key]["url"]}


def validate(d):
    check(d["school_id"] == "nd.edu" and set(d["facts"]) == set(d["sources"]) == set(URLS),
          "Source coverage")
    for key, url in URLS.items():
        s, facts = d["sources"][key], d["facts"][key]
        check(url == s["url"] and s["selected_sha256"] == digest(facts) and
              re.fullmatch("[a-f0-9]{64}", s["observed_sha256"]), "Source "+key)
        check(tuple(t["program"] for t in facts) == PROGRAMS[key], "Programs "+key)
        cutoff = YEARS.index(LAST.get(key, "2024-25"))
        for t in facts:
            check(t["grades_separate"] == (key in LEVELS) and
                  set(t["records"]) == set(YEARS[:cutoff+1]), "Years reported "+key)
            for yr, r in t["records"].items():
                check(_period(r["year_as_printed"]) == yr and
                      len(r["enrollment"]) == (3 if key in LEVELS else 1) and
                      all(type(v) is int and v > 0 for v in r["enrollment"]), "Count")
                check((r["degree_count"] is None) == (yr == YEARS[cutoff]) and
                      ((r["degree_count"] is None and r["degree_missing_as"] in ("blank", "dash")) or
                       (type(r["degree_count"]) is int and r["degree_count"] > 0 and
                        r["degree_missing_as"] is None)), "Degree")
    published = []
    for yr, count, subtotal, detailed in zip(YEARS, (8, 7, 1, 1), (1464, 1258, 204, 244), (3, 3, 1, 1)):
        rows = list(_rows(d, yr))
        known = [r for r in rows if r["published"]]
        check(len(rows) == 8 and len(known) == count and sum(a["years_2_to_4"] for a in known) == subtotal and
              sum(a["reported_years"] == "separate" for a in rows) == detailed, "Program totals "+yr)
        published.append({"term": "AY "+yr, "reported_programs": count, "programs_not_reported": 8-count,
                          "reported_separate_years_2_3_4": detailed, "reported_sum_years_2_to_4": subtotal,
                          "year_one": None, "distinct_students": None, "course_registrations": None})
    check(d["facts"]["ee"][0]["records"]["2026-27"]["enrollment"] == [87, 84, 73], "Latest EE")
    return published


def rows(academic_year):
    d = read(FILE)
    validate(d)
    check(academic_year in YEARS, "Use YYYY-YY")
    return list(_rows(d, academic_year))


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "nd_engineering_abet_enrollment", FILE,
                        "annual_accreditation_tables_no_first_year_no_unduplicated_total_or_same_term_registration")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("check", "replay"))
    p.add_argument("--group", choices=tuple(URLS), action="append")
    args = p.parse_args()
    d = read(FILE)
    summary = validate(d)
    if args.mode == "replay":
        fresh = collect(args.group)
        changes = []
        for key, selection in fresh["facts"].items():
            check(digest(d["facts"][key]) == digest(selection), "Selected values changed "+key)
            if d["sources"][key]["observed_sha256"] != fresh["sources"][key]["observed_sha256"]:
                changes.append(key)
        print(json.dumps({"groups": list(fresh["facts"]), "changed_raw_same_selection": changes}))
    elif args.group:
        p.error("--group requires replay")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
