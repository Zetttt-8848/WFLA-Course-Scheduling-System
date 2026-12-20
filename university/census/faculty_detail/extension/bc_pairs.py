"""Boston College pilot joint-registration counts, cross terms and coordinated teaching."""
from __future__ import annotations

import re

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "bc_pairs.json"
ROOT = "https://www.bc.edu/content/dam/bc1/schools/mcas/core/pdf/stocr/"
URLS = {"2016": ROOT + "2016%20SOTC%20public.pdf", "2017": ROOT + "2017%20SOTC%20public.pdf",
        "2020": ROOT + "State%20of%20the%20Core%202020.pdf"}
META = {
    "school_id": "bc.edu", "index": "https://www.bc.edu/bc-web/schools/morrissey/undergraduate/core-curriculum/about/assessment.html",
    "report": "State of the Core",
    "pdf_pages": {"2016": [5, 6, 49, 66, 67, 68, 75, 76, 77], "2017": [25, 26, 30, 31, 32], "2020": [28]},
    "EQ": "Enduring Questions, two separate classes with the same students. Count once per pair.",
    "CP": "Complex Problems, one team-taught class with two labels. Not a pair of independently chosen courses.",
    "counts": "Printed enrolled students on each package row. Students can appear in more than one package or term.",
    "followup_columns": ["CP", "EQ", "total", "available", "reported_percent_filled"],
    "scope": "Undergraduate Core Renewal pilots. Survey invitation counts are separate from package rows.",
    "missing": ["individual schedules", "per-section student overlap beyond reported groups", "auditors",
                "graduate students in class", "actual exceptions", "current enrollment", "individual teaching loads"],
}
TERMS = ("Fall 2015", "Spring 2016")
LATER = ("Fall 2016", "Spring 2017")
SPLITS = {"Fall 2015": [2, 3], "Spring 2016": [1, 3], "Fall 2016": [2, 5], "Spring 2017": [3, 6]}
REGEX = r"\b([A-Z]{4})\s?(\d{4,6})\b"


def formatted(p):
    return " ".join(p.get_text().split())


def pairs_on_page(page, terms):
    text = formatted(page)
    matches = re.findall(REGEX, text)
    codes = [a + b for a, b in matches]
    n = sum(sum(SPLITS[term]) for term in terms)
    check(len(codes) == 2*n, "Code counts")
    out = {}
    j = 0
    for term in terms:
        cp, eq = SPLITS[term]
        out[term] = []
        for role in ["CP"]*cp + ["EQ"]*eq:
            out[term].append({"kind": role, "labels": codes[j:j+2]})
            j += 2
    classes = [kind for kind in re.findall(r"\b(Complex Problems|Enduring Questions)\b", text)]
    expected = ["Complex Problems" if row["kind"] == "CP" else "Enduring Questions"
                for lines in out.values() for row in lines]
    # Column wraps in the printed label can be normalized by the left-column word sequence.
    if classes != expected:
        markers = [w[4] for w in page.get_text("words") if w[0] < 100 and w[4] in ("Complex", "Enduring")]
        check(markers == [s.split()[0] for s in expected], "Course family order")
    return out


def by_term(page, x0):
    rows = pairs_on_page(page, TERMS)
    text = formatted(page)
    check("One student enrolled in both a CP course and an EQ course pair" in text and
          "Twenty-nine students enrolled in pilot courses in both the fall and the spring" in text, "Overlap")
    right = sorted((w[1], int(w[4])) for w in page.get_text("words")
                   if w[0] > x0 and w[1] > 85 and re.fullmatch(r"\d{2,3}", w[4]))
    check(len(right) == 11, "Course enrollments and two term totals")
    cells = iter(n for y, n in right)
    totals = {}
    for term, lines in rows.items():
        for r in lines:
            r["enrolled"] = next(cells)
        totals[term] = next(cells)
    return rows, totals


def pilots(doc):
    main, totals = by_term(doc[5], 520)
    short, repeat = by_term(doc[48], 463)
    check(totals == repeat, "Two copies of 2015/16 report")
    for term, lines in main.items():
        for item, other in zip(lines, short[term], strict=True):
            check([label[:8] for label in item["labels"]] == other["labels"] and
                  item["enrolled"] == other["enrolled"] and item["kind"] == other["kind"], term)
            item["codes"] = other["labels"]
    sections = " ".join(formatted(doc[i-1]) for i in (66, 67, 75, 76))
    check(sections.count("The same students take both classes") == 2 and
          "linked pairs of three-credit classes" in sections and "limited to 19 first-year students" in sections,
          "Meaning of EQ pair")
    for phrase in ("six-credit classes that are team-taught", "Two faculty members share the same classroom",
                   "three hours of weekly instructional time", "weekly 90-minute lab sessions",
                   "weekly one-hour evening sessions", "Lab session enrollments will be capped at 19 students",
                   "Three TA’s coordinated", "divided into four lab sections", "under the direction of three TA’s",
                   "Faculty and two TA’s"):
        check(phrase in sections, "Teaching roles " + phrase)
    check(sections.count("divided into four lab sections") >= 2, "Reported labs")
    check(main[TERMS[0]][0]["codes"][0] == "SOCY1501" and main[TERMS[0]][1]["codes"][0] == "HIST1503"
          and main[TERMS[1]][0]["codes"][0] == "HIST1501", "Teaching group order")
    for line, assistants, labs in [(main[TERMS[0]][0], 3, None), (main[TERMS[0]][1], 3, 4), (main[TERMS[1]][0], 2, 4)]:
        line.update(assistant_roles=assistants, reported_labs=labs)
    sent, unique = map(int, re.search(r"survey was sent to (\d+) students \((\d+) unique students", formatted(doc[67])).groups())
    spring = int(re.search(r"survey was sent to (\d+) students", formatted(doc[76]))[1])
    check("three Complex Problems (CP) courses and six Enduring Questions (EQ)" in formatted(doc[4]), "Pilots")
    return {"rows": main, "term_totals": totals, "fall_cp_and_eq": 1, "in_both_terms": 29,
            "fall_survey_sent": sent, "fall_survey_unique": unique, "spring_survey_sent": spring,
            "EQ": {"credits_per_class": 3, "courses": 2, "faculty_roles": 2, "pilot_limit": 19},
            "CP": {"credits": 6, "courses": 1, "faculty_roles": 2, "regular_class_hours_week": 3,
                   "lab_minutes_week": 90, "evening_minutes_week": 60, "lab_pilot_limit": 19}}


def next_pilot(doc):
    f, s = formatted(doc[24]), formatted(doc[29])
    check("The same students take both classes" in formatted(doc[30]), "Linked courses")
    sizes = list(map(int, re.search(r"(\d+) freshmen \(one enrolled in 2 pilot courses\)"
                                    r"\D{1,4}(\d+) sophomores\D{1,7}(\d+) juniors", f).groups()))
    check("December 2016" in f and "Spring 2017" in s, "Administration")
    spring = int(re.search(r"sent to all (\d+) students enrolled", s)[1])
    rows = {}
    for term, pg in zip(LATER, (26, 32), strict=True):
        check(term in formatted(doc[pg-1]), "2016–17 course table")
        rows.update(pairs_on_page(doc[pg-1], [term]))
    return {"rows": rows, "fall_survey_freshman_sophomore_junior": sizes, "freshman_two_pilots": 1,
            "spring_survey": spring, "per_package_enrollment": None,
            "irregular_code_as_published": rows["Fall 2016"][0]["labels"][0]}


def annual(doc):
    text = formatted(doc[27])
    check("Table 6: Enrollments for Complex Problem and Enduring Question Courses" in text, "Follow-up table")
    rows = re.findall(r"(AY\d\d|F21) (\d+) students (\d+) students (\d+) students ([\d,]+) seats (\d+)%", text)
    check(len(rows) == 6, "Term margins")
    return {term: [int(x.replace(",", "")) for x in counts] for term, *counts in rows}


def controls(facts):
    one, two, years = [facts[key] for key in URLS]
    checks = {}
    for term in (*TERMS, *LATER):
        line = (one if term in TERMS else two)["rows"][term]
        check([sum(r["kind"] == role for r in line) for role in ("CP", "EQ")] == SPLITS[term], term)
        for r in line:
            check(len(set(r["labels"])) == 2 and all(re.fullmatch(r"[A-Z]{4}\d{4,6}", k) for k in r["labels"]),
                  "Labels")
            if term in TERMS:
                check(type(r["enrolled"]) is int and r["enrolled"] > 0 and
                      [k[:8] for k in r["labels"]] == r["codes"], term)
            else:
                check("enrolled" not in r, "Unreported by package")
        if term not in TERMS:
            continue
        cp = sum(r["enrolled"] for r in line if r["kind"] == "CP")
        eq = sum(r["enrolled"] for r in line if r["kind"] == "EQ")
        check(cp + eq == one["term_totals"][term], term)
        exceed = {}
        for r in line:
            if r["kind"] == "CP":
                labs = r["reported_labs"]
                exceed["/".join(r["codes"])] = None if labs is None else r["enrolled"] - labs*one["CP"]["lab_pilot_limit"]
        checks[term] = {"CP": cp, "EQ": eq, "implied_course_occurrences": cp + 2*eq,
                        "enrolled_minus_nominal_lab_places": exceed}
    check(one["fall_survey_sent"] == one["term_totals"]["Fall 2015"] and
          one["fall_survey_sent"] - one["fall_cp_and_eq"] == one["fall_survey_unique"] and
          one["spring_survey_sent"] == one["term_totals"]["Spring 2016"], "Duplicate students")
    check(0 < one["in_both_terms"] <= min(one["term_totals"].values()), "Interterm overlap")
    pair_count = sum(v["EQ"] for v in checks.values())
    row_count = sum(one["term_totals"].values())
    survey2017 = sum(two["fall_survey_freshman_sophomore_junior"]) + two["spring_survey"]
    check(set(years) == {"AY16", "AY17", "AY18", "AY19", "AY20", "F21"}, "Reported dates")
    for cp, eq, enrolled, seats, pct in years.values():
        check(cp + eq == enrolled and 0 < enrolled <= seats and 0 < pct <= 100, "Follow-up totals")
    return {"terms": checks, "pair_registrations": pair_count,
            "annual_packages": row_count,
            "annual_unique_if_spring_survey_unique": one["fall_survey_unique"] + one["spring_survey_sent"] - one["in_both_terms"],
            "annual_pairs_minus_followup_EQ": pair_count - years["AY16"][1],
            "annual_packages_minus_followup_total": row_count - years["AY16"][2],
            "survey2017_people_terms_minus_AY17": survey2017 - years["AY17"][2],
            "annual_pct_recomputed": {yr: round(row[2]*100/row[3], 4) for yr, row in years.items()}}


def collect():
    import pymupdf
    facts, sources = {}, {}
    for key, parser in [("2016", pilots), ("2017", next_pilot), ("2020", annual)]:
        raw = get(URLS[key], maximum=6_000_000)
        with pymupdf.open(stream=raw, filetype="pdf") as doc:
            facts[key] = parser(doc)
        sources[key] = source_record(URLS[key], raw, facts[key])
    d = {**META, "facts": facts, "sources": sources, "controls": controls(facts)}
    validate(d)
    return d


def validate(d):
    check(all(d[key] == val for key, val in META.items()) and set(d["facts"]) == set(d["sources"]) == set(URLS),
          "BC evidence scope")
    for name, url in URLS.items():
        src = d["sources"][name]
        check(src["url"] == url and src["selected_sha256"] == digest(d["facts"][name]), "Source " + name)
    check(d["controls"] == controls(d["facts"]), "BC enrollment checks")
    out = []
    for term, margins in SPLITS.items():
        totals = d["controls"]["terms"].get(term, {})
        out.append({"term": term, "joint_eq_pairs": margins[1], "single_cp_classes": margins[0],
                    "EQ_pair_registrations": totals.get("EQ"), "CP_registrations": totals.get("CP")})
    return out


def pair_rows():
    d = read(FILE)
    validate(d)
    for year in ("2016", "2017"):
        for term, rows in d["facts"][year]["rows"].items():
            for row in rows:
                if row["kind"] == "EQ":
                    yield {"term": term, "school_id": d["school_id"], "course1": row["labels"][0],
                           "course2": row["labels"][1], "shared_students": row.get("enrolled"), "source": URLS[year]}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "bc_core_joint_enrollment_pilots", FILE,
                        "historical_specific_pairs_only_not_current_demand_or_instructor_availability")


if __name__ == "__main__":
    cli(FILE, validate, collect)
