"""Boston College Core calendar, realized seats, linked pairs and observed enrollment problems."""
from __future__ import annotations

import re

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "bc_current.json"
URL = "https://www.bc.edu/content/dam/bc1/schools/mcas/core/pdf/stocr/State%20of%20the%20Core%202025-2026.pdf"
TERMS = {"Fall 2025": "9/5/2025", "Spring 2026": "1/28/2026"}
AREAS = {"Arts": 62, "Cultural Diversity": 66, "History I": 68, "History II": 68, "Literature": 73,
         "Mathematics": 79, "Natural Science": 80, "Philosophy": 82, "Social Science": 85,
         "Theology": 88, "Writing": 91}
ANNUAL = [k for k in AREAS if k != "Cultural Diversity"]
LISTS = {"Arts": [63], "Cultural Diversity": [66, 67], "History": [69], "Literature": [74],
         "Mathematics": [79], "Natural Science": [81], "Philosophy": [83],
         "Social Science": [86], "Theology": [89], "Writing": [92]}
YRS = ["AY" + str(n) for n in range(15, 27)]
FY = [f"{x}-{x+1}" for x in range(2022, 2026)]
CODES = ["ENGL1009", "ENGL1010", "PHIL1088/THEO1088", "PHIL1089/THEO1089", "PHIL1090/THEO1090",
         "PHIL1091/THEO1091", "UNCS2201", "Complex Problem various", "Enduring Question various"]
META = {
    "school_id": "bc.edu",
    "index": "https://www.bc.edu/bc-web/schools/morrissey/undergraduate/core-curriculum/about/assessment.html",
    "report": "State of the Core 2025–2026",
    "seats_pdf_pages": {"summary": 55, "by_requirement": AREAS},
    "seat_columns": ["offered", "filled", "published_percent_filled"],
    "seats_scope": "MCAS, CSOM, CSON, LSEHD. Summary dates below. Separate by-requirement tables have no as-of dates.",
    "summary_dates": TERMS, "offerings_pdf_pages": LISTS, "pair_evidence_pdf_pages": [47, 97, 98, 99, 100],
    "annual_pdf_pages": [59, 60],
    "annual_columns": ["sections", "enrollments", "published_average_size"],
    "annual_scope": "Annual series excludes Cultural Diversity. Enrollment table footnote 37 also includes Messina.",
    "cohort_pdf_pages": [46, 138],
    "cohort_columns": ["offered", "census_enrollment", "published_percent_filled", "published_percent_first_year_full_time"],
    "cohort_scope": "First-year full-time student registrations across a selection of first-year courses, not unique people.",
    "incident_pdf_pages": [47, 48], "unobserved": ["student schedules", "class-level seat limits",
        "course-pair counts", "incident rate for one specific class", "late corrections", "instructor workload"],
}
N = r"[\d,]+"
CODE = r"[A-Z]{4}\d{4}"


def integer(n):
    return int(n.replace(",", ""))


def first_year(page):
    out = {}
    parts = re.split(r"2022-2023 2023-2024|2024-2025 2025-2026", page)
    check(len(parts) == 3 and page.count("Census Date Enrollment Count") == 4, "Cohort years")
    for i, block in zip((0, 2), parts[1:], strict=True):
        years = FY[i:i+2]
        for term in years:
            out[term] = {"courses": {}}
        for code in CODES:
            skip = code in CODES[2:4]
            pattern = rf" N/A ({N}) (\d+)%" if skip else rf" ({N}) ({N}) (\d+)% (\d+)%"
            row = re.search(re.escape(code) + pattern*2, block)
            check(row is not None, "First-year " + code)
            values = list(map(integer, row.groups()))
            if code == CODES[-1]:
                tail = block[row.end():].split("APPENDICES")[0]
            width = 2 if skip else 4
            for j, year in enumerate(years):
                xs = values[j*width:(j+1)*width]
                out[year]["courses"][code] = [None, xs[0], None, xs[1]] if skip else xs
        cells = [integer(n) for n in re.findall(r"\b[\d,]+\b", tail)]
        check(len(cells) == 8, "First-year totals and denominator")
        for j, year in enumerate(years):
            out[year].update(published_totals=cells[3*j:3*j+3], FYFT=cells[6+j])
    return out


def matrix(page, total):
    table = {}
    check(" ".join(YRS) in page, "Annual data")
    for area in ANNUAL + [total]:
        entries = [integer(x) for x in re.search(r"\b" + area + (rf" ({N})")*12, page).groups()]
        table["total" if area == total else area] = entries
    return table


def annual(p):
    avg, cls = p[59].split("Total Number of Sections")
    check("Total Enrollments37" in p[60] and "and at Messina College" in p[60], "Annual scope")
    tables = [matrix(cls, "Grand Total"), matrix(p[60], "Grand Total"), matrix(avg, "Overall Average")]
    return {year: {area: [table[area][i] for table in tables] for area in ANNUAL + ["total"]}
            for i, year in enumerate(YRS)}


def seats(p):
    summary = {}
    detail = {term: {} for term in TERMS}
    check("MCAS, CSOM, CSON, and LSEHD" in p[55] and "MCAS, CSOM, CSON, and LSEHD" in p[62], "Seat scope")
    parts = p[55].split(" UNIVERSITY CORE SEATS - Enrollment & Availability (as of ")
    for term, part in zip(TERMS, parts[1:], strict=True):
        check(part.startswith(TERMS[term] + ")"), "Terms")
        summary[term] = {}
        for area, page in AREAS.items():
            m = re.search(area + rf" ({N}) ({N}) (\d+)%", part)
            summary[term][area] = list(map(integer, m.groups()))
            panel = p[page]
            target = term
            if area.startswith("History"):
                panel = panel.split(term + " Seats Filled", 1)[1].split("Total")[0]
                target = area
            filled, pct, offered = re.search(target + rf" ({N}) \(([\d.]+)%\) ({N})", panel).groups()
            detail[term][area] = [integer(offered), integer(filled), float(pct)]
        summary[term]["total"] = list(map(integer, re.search(rf"Grand Total ({N}) ({N})", part).groups()))
    return {"summary": summary, "by_requirement": detail}


def offerings(p):
    result = {t: {} for t in TERMS}
    for subject, pages in LISTS.items():
        text = " ".join(p[x] for x in pages).split("CP/EQ Courses Offered in 2025-2026", 1)[1]
        if subject == "Mathematics":
            check(text.startswith(" NONE"), "No math offerings identified")
            continue
        fall, spring = text.split("Spring 2026", 1)
        check("Fall 2025" in fall, "Fall column")
        for term, block in zip(TERMS, (fall, spring), strict=True):
            for code, kind in re.findall(rf"\b({CODE}) (CP|EQ)\b", block):
                entry = result[term].setdefault(code, {"kind": kind, "requirements": []})
                check(entry["kind"] == kind and subject not in entry["requirements"], "Duplicate code")
                entry["requirements"].append(subject)
    return result


def linked(p, catalog):
    # Use only explicit pairs, not adjacency in the subject lists.
    seen = {}
    for page in range(97, 101):
        for a, b in re.findall(rf"\(({CODE}) \+ ({CODE})\)", p[page]):
            terms = [t for t in TERMS if {a, b} <= set(catalog[t])]
            check(len(terms) == 1, "Ambiguous term")
            term, key = terms[0], tuple(sorted([a, b]))
            check(term in p[page] and catalog[term][a]["kind"] == catalog[term][b]["kind"], "Term or kind")
            seen.setdefault((term, key), []).append(page)
    a, b = "ARTH1730", "FORM1730"
    check(f"({a}), but not its required companion course" in p[47] and f"({b})" in p[47], "Reported example")
    seen[("Spring 2026", (a, b))] = [47]
    return [{"term": term, "labels": list(pair), "pages": pages,
             "kind": catalog[term][pair[0]]["kind"], "shared_students": None}
            for (term, pair), pages in sorted(seen.items())]


def incident(p):
    issue = p[47].split("Overall Enrollment Issues", 1)[1]
    check("freshmen course registration period for Spring 2026" in issue and
          "two 3-credit courses into one 6-credit whole" in issue and
          "dual registration of the same students in both courses" in issue and
          "one side of the course, but not the other" in issue and "dropped the course entirely" in issue and
          "first-year, full-time (FYFT)" in p[46] and "Student Services" in p[48], "Dual registration")
    count, pct = map(int, re.search(r"At minimum, (\d+) students were affected, representing around (\d+)%", issue).groups())
    return {"term": "Spring 2026", "affected_at_least": count, "approx_percent_spring_seats": pct,
            "scope": "CP and EQ registration issues of several kinds during freshman registration",
            "frequent_problem": "one-sided enrollment", "example_registered": "ARTH1730",
            "example_missing": "FORM1730", "credits": [3, 3], "students_on_one_side_only": None,
            "affected_in_example_pair": None, "actual_seat_denominator": None, "affected_after_correction": None}


def controls(d):
    result = {}
    seats_ = d["seats"]
    check(set(seats_) == {"summary", "by_requirement"} and all(set(v) == set(TERMS) for v in seats_.values()),
          "Term series")
    for term in TERMS:
        grand = seats_["summary"][term]
        detail = seats_["by_requirement"][term]
        check(set(grand) == {*AREAS, "total"} and set(detail) == set(AREAS), term)
        for row in [i for a in AREAS for i in (grand[a], detail[a])]:
            check(len(row) == 3 and all(0 < x for x in row), "Seats")
        check([sum(grand[k][i] for k in AREAS) for i in (0, 1)] == grand["total"], "Grand total " + term)
        deltas = {k: [detail[k][i] - grand[k][i] for i in (0, 1)] for k in AREAS}
        result[term] = {"panel_minus_summary": deltas,
                        "delta_totals": [sum(row[i] for row in deltas.values()) for i in (0, 1)],
                        "above_offered": {method: [k for k in AREAS if tab[term][k][1] > tab[term][k][0]]
                                          for method, tab in seats_.items()}}
    check(set(d["annual"]) == set(YRS) and set(d["cohort"]) == set(FY), "Year series")
    annual_gaps = {}
    for year, annual_table in d["annual"].items():
        check(set(annual_table) == {*ANNUAL, "total"}, "Areas " + year)
        check(all(len(row) == 3 and all(type(v) is int and v > 0 for v in row)
                  for row in annual_table.values()), "Annual enrollment " + year)
        annual_gaps[year] = {
            "detail_minus_published": [sum(annual_table[k][i] for k in ANNUAL)-annual_table["total"][i] for i in (0, 1)],
            "mean_over_half_off": [k for k, (n, enrolled, avg) in annual_table.items() if abs(enrolled/n - avg) > .5],
        }
    cohort_gaps = {}
    for year, table in d["cohort"].items():
        rows = table["courses"]
        check(set(rows) == set(CODES) and table["FYFT"] > 0, "Cohort codes")
        for code, (seats, enrolled, filled, share) in rows.items():
            check((seats is None) == (filled is None) == (code in CODES[2:4]), "Cohort missing")
            check(0 < enrolled <= table["FYFT"] and 0 < share <= 100, "Cohort counts")
        cohort_gaps[year] = {
            "visible_minus_published": [sum(r[i] for r in rows.values() if r[i] is not None)
                                        - table["published_totals"][i] for i in (0, 1)],
            "cohort_percent_over_half_off": [k for k, r in rows.items() if abs(r[1]/table["FYFT"]*100 - r[3]) > .5],
            "percent_filled_over_half_off": [k for k, r in rows.items() if r[0] and abs(r[1]/r[0]*100 - r[2]) > .5],
        }
    check(set(d["offerings"]) == set(TERMS), "Term lists")
    for term, entries in d["offerings"].items():
        check(all(re.fullmatch(CODE, key) and v["kind"] in ("CP", "EQ") and set(v["requirements"]) <= set(LISTS)
                  and len(set(v["requirements"])) == len(v["requirements"]) > 0 for key, v in entries.items()),
              "Offerings " + term)
        pairs = [entry for entry in d["linked"] if entry["term"] == term]
        labels = [code for pair in pairs for code in pair["labels"]]
        check(len(labels) == len(set(labels)) == 2*len(pairs) and all(
            set(pair["pages"]) <= set(META["pair_evidence_pdf_pages"]) and pair["pages"] and
            pair["shared_students"] is None and all(entries[x]["kind"] == pair["kind"] for x in pair["labels"])
            for pair in pairs), "Linked labels " + term)
        result[term].update(listings=sum(len(row["requirements"]) for row in entries.values()),
                            labels=len(entries), labels_without_matched_partner=len(entries)-len(labels),
                            explicit_pairs={k: sum(p["kind"] == k for p in pairs) for k in ("CP", "EQ")})
    incident_ = d["incident"]
    check(incident_["term"] == "Spring 2026" and incident_["affected_at_least"] > 0 and
          all(incident_[k] is None for k in ["students_on_one_side_only", "affected_in_example_pair",
                                             "actual_seat_denominator", "affected_after_correction"]), "Incident")
    check(any(r["term"] == incident_["term"] and
              r["labels"] == [incident_["example_registered"], incident_["example_missing"]]
              for r in d["linked"]), "Incident pair")
    check(len(d["linked"]) == sum(sum(result[t]["explicit_pairs"].values()) for t in TERMS), "Known terms")
    return {"terms": result, "annual": annual_gaps, "cohort": cohort_gaps}


def collect():
    import pymupdf
    raw = get(URL, maximum=19_000_000)
    pages = {46, 47, 48, 55, 59, 60, 97, 98, 99, 100, 138, *AREAS.values(), *sum(LISTS.values(), [])}
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        p = {n: " ".join(doc[n-1].get_text().split()) for n in pages}
    catalog = offerings(p)
    facts = {"seats": seats(p), "annual": annual(p), "cohort": first_year(p[138]), "incident": incident(p),
             "offerings": catalog, "linked": linked(p, catalog)}
    d = {**META, "facts": facts, "sources": {"core": source_record(URL, raw, facts)}, "controls": controls(facts)}
    validate(d)
    return d


def validate(d):
    facts, src = d["facts"], d["sources"]["core"]
    check(all(d[k] == v for k, v in META.items()) and src["url"] == URL and
          digest(facts) == src["selected_sha256"], "Report scope and published fields")
    check(controls(facts) == d["controls"], "BC cross-checks")
    rows = []
    for term in TERMS:
        term_info = d["controls"]["terms"][term]
        offered, filled = facts["seats"]["summary"][term]["total"]
        rows.append({"term": term, "core_summary_offered": offered, "core_summary_filled": filled,
                     "CP_EQ_course_labels": term_info["labels"], "explicit_CP_EQ_pairs": sum(term_info["explicit_pairs"].values()),
                     "registration_issues_affected_at_least": facts["incident"]["affected_at_least"]
                     if term == facts["incident"]["term"] else None, "per_pair_headcounts": None})
    return rows


def linked_rows():
    d = read(FILE)
    validate(d)
    for row in d["facts"]["linked"]:
        yield {**row, "school_id": "bc.edu", "source": URL}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "bc_core_seats_and_linked_registration", FILE,
                        "explicit_companions_and_reported_incident_no_named_pair_sizes_no_repair_outcomes")


if __name__ == "__main__":
    cli(FILE, validate, collect)
