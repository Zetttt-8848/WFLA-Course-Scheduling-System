"""A current undated UCI group plan, catalogue units and nonadditive historical enrollment evidence."""
from __future__ import annotations

import argparse
from pathlib import Path
import re

from ..common import check, digest, get, source_record
from .audit import progress, read

FILE = "irvine_ease.json"
URLS = {
    "program": "https://undergraduate.bio.uci.edu/get-involved/ease-initiative/",
    "thesis": "https://escholarship.org/content/qt0tb169p9/qt0tb169p9.pdf",
    "article": "https://journals.plos.org/plosone/article/file?id=10.1371%2Fjournal.pone.0213827&type=printable",
    "bio": "https://catalogue.uci.edu/allcourses/bio_sci/",
    "chem": "https://catalogue.uci.edu/allcourses/chem/",
}
PLAN = {
    "Fall": ["BIO SCI 2A", "BIO SCI 93", "BIO SCI 90L", "CHEM 1A", "BIO SCI 2D"],
    "Winter": ["BIO SCI 94", "CHEM 1B", "BIO SCI 2D"],
    "Spring": ["CHEM 1C", "CHEM 1LC", "BIO SCI 2D"],
}
MANUAL = {
    "program": {"courses": PLAN, "cohort_limit": 30, "seminar_weekly_minutes": 50,
                "additional_fall_courses": 1, "additional_fall_units": None,
                "priority_subjects": ["biology", "chemistry"], "entry": "Invitation and application"},
    "thesis": {"fall_entry_years": [2016, 2017], "biological_sciences_students": 1970,
               "program_participants": None, "nominal_group_size": 30, "shared_annual_courses": 5,
               "seminar_weekly_minutes": 50, "fall_course": "Bio 93", "winter_course": "Bio 94",
               "participation_definition": "Assigned to EASE and enrolled in weekly seminar, biology and chemistry"},
}
META = {
    "school_id": "uci.edu", "program": "Enhanced Academic Success Experience (EASE)",
    "catalogue": "2026-2027", "program_applicable_year": None, "population": "Selected first-year Biological Sciences",
    "locators": {"program": "EASE Initiative, cohort definition, seminar, program courses and next step",
                 "thesis": "UCI dissertation PDF pp. 86–89, note 10, sections 3.3 and 3.4",
                 "article": "PLOS ONE 2019, pp. 5–7, program description and Table 1",
                 "bio": "2026-27 BIO SCI, course titles and 2D repeatability",
                 "chem": "2026-27 CHEM, course titles and 1C/1LC co-requisite references"},
    "manual": ["program", "thesis"],
    "scope": "Current undated program plus separately dated catalogue and two potentially overlapping historical "
             "research samples. No transfer of observed numbers to the program plan.",
    "missing": ["named course pair enrollment counts", "individual timetables", "confirmed audited participants",
                "historical cohort overlap", "current cohort and class headcounts", "seat availability",
                "individual prerequisites and exceptions", "classroom and time assignments"],
}


def article(raw):
    import pymupdf
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        p = [" ".join(doc[i].get_text().split()) for i in (4, 5, 6)]
    check("University of California, Irvine" in p[0] and "same course section" in p[0] and
          "lectures and discussion sections" in p[0] and "The majority of EASE students" in p[0], "Group definition")
    check("first-year students in the biological" in p[1] and "grouped into sixteen cohorts" in p[2]
          and "Full Student Sample EASE—No EASE—Yes" in p[2], "Sample")
    base, others, ease = map(int, re.search(r" N (\d+) (\d+) (\d+) Table 1\.", p[2]).groups())
    rate, enrolled = re.search(r"EASE group consisted of ([\d.]+)% \(N = (\d+)\)", p[2]).groups()
    check(int(enrolled) == ease, "Published EASE count")
    return {"first_year": base, "not_ease": others, "ease": ease, "reported_percent": rate,
            "cohorts": 16, "typical_group_size": int(re.search(r"roughly (\d+) students per cohort", p[0])[1]),
            "majority_annual_course_count": int(re.search(r"enrolled in (\d+) courses during their first year", p[0])[1]),
            "entry_year": None, "majority_headcount": None}


def catalogue(raw, subject):
    from bs4 import BeautifulSoup
    s = BeautifulSoup(raw, "html.parser")
    check("2026-2027 Catalogue" in " ".join(s.get_text(" ").split()), "Catalogue vintage")
    codes = {code for q in PLAN.values() for code in q if code.startswith(subject + " ")}
    selected, units = {}, {}
    for item in s.select(".courseblock"):
        block = " ".join(item.get_text(" ").split())
        code = block.split(".")[0]
        if code in codes:
            check(code not in units, "Duplicate course")
            units[code] = int(re.search(r"\.\s*(\d+) Units?\.", block)[1])
            selected[code] = block
    check(set(selected) == codes, "Course list")
    if subject == "BIO SCI":
        check("EASE Seminar" in selected["BIO SCI 2D"], "Seminar")
        repeat = re.search(r"May be taken for credit (\d+) times", selected["BIO SCI 2D"])
        return {"units": units, "seminar_for_credit_limit": int(repeat[1])}
    pair = ["CHEM 1C", "CHEM 1LC"]
    for a, b in (pair, pair[::-1]):
        check("Corequisite: " + b + " " in selected[a], "Catalog reference")
    return {"units": units, "mutual_corequisite_reference": pair}


def verify_program(text):
    clean = " ".join(text.replace("|", " ").split())
    for label in ("no more than 30 first year students", "50 minute session a week",
                  "priority enrollment into Biology and Chemistry", "Invitation based process",
                  "1 additional course for Fall quarter"):
        check(label in clean, label)
    table = clean.split("What courses will the EASE Initiative include?", 1)[1].split("How will I know", 1)[0]
    check(re.findall(r"\b(?:Bio Sci|Chem) \d+[A-Z]*", table.upper(), re.I) ==
          ["BIO SCI 2A", "BIO SCI 94", "CHEM 1C", "BIO SCI 93", "BIO SCI 90L", "CHEM 1B", "CHEM 1LC",
           "CHEM 1A", "BIO SCI 2D", "BIO SCI 2D", "BIO SCI 2D"] and "Fall Winter Spring" in table,
          "EASE course grid in page row order")


def verify_thesis(text):
    clean = " ".join(text.replace("50-\n", "50-").split())
    for phrase in ("cohorts of 30 students", "same five biology and chemistry courses",
                   "assigned to the EASE program", "enrolled in both first-year biology and chemistry",
                   "fall 2016 (cohort 1)", "2017 (cohort 2)", "1970", "UCI Registrar",
                   "Bio 93 grade", "fall quarter for both cohorts", "Bio 94 grade", "winter quarter for both cohorts"):
        check(phrase in clean, phrase)
    check(re.search(r"weekly 50- ?minute seminar", clean), "Seminar")


def controls(facts):
    paper = facts["article"]
    n, h = paper["first_year"], paper["ease"]
    check(n == h + paper["not_ease"] and 0 < h < n and paper["majority_headcount"] is None, "Table 1 groups")
    check(facts["program"] == MANUAL["program"] and facts["thesis"] == MANUAL["thesis"], "Undated program")
    units = {**facts["bio"]["units"], **facts["chem"]["units"]}
    check(set(units) == set(sum(PLAN.values(), [])) and all(type(k) is int and k > 0 for k in units.values()),
          "Unit coverage")
    check(facts["bio"]["seminar_for_credit_limit"] >= sum(terms.count("BIO SCI 2D") for terms in PLAN.values()),
          "Repeated seminars")
    check(facts["chem"]["mutual_corequisite_reference"] == ["CHEM 1C", "CHEM 1LC"] and
          set(PLAN["Spring"]).issuperset({"CHEM 1C", "CHEM 1LC"}), "Spring")
    return {"historical_group_mean": h / paper["cohorts"], "historical_percent_recomputed": round(100*h/n, 6),
            "historical_percentage_agrees_nearest_tenth": round(100*h/n, 1) == float(paper["reported_percent"]),
            "conditional_program_units": {term: sum(units[c] for c in codes) for term, codes in PLAN.items()},
            "observed_same_term_pair_counts": None}


def collect():
    facts, sources = {}, {}
    for name, url in URLS.items():
        if name in MANUAL:
            facts[name] = MANUAL[name]
            sources[name] = {"url": url, "accessed_utc": "2026-12-20", "observed_sha256": None,
                             "selected_sha256": digest(facts[name])}
        else:
            raw = get(url)
            facts[name] = article(raw) if name == "article" else catalogue(raw, "CHEM" if name == "chem" else "BIO SCI")
            sources[name] = source_record(url, raw, facts[name])
    d = {**META, "sources": sources, "facts": facts, "controls": controls(facts)}
    validate(d)
    return d


def validate(d):
    check(all(d[k] == v for k, v in META.items()) and set(d["sources"]) == set(d["facts"]) == set(URLS), "Scope")
    for name, url in URLS.items():
        src = d["sources"][name]
        check(src["url"] == url and src["selected_sha256"] == digest(d["facts"][name]) and
              (src["observed_sha256"] is None) == (name in MANUAL), name)
    f = d["facts"]
    check(d["controls"] == controls(f), "Units and historical group sizes")
    return [{"term": "undated-program/2026-27-catalogue", "quarters": 3, "course_occurrences": sum(map(len, PLAN.values())),
             "distinct_codes": len(set(sum(PLAN.values(), []))), "cohort_limit": f["program"]["cohort_limit"],
             "measured_requests": False},
            {"term": "published-2019/entry-unspecified", "research_participants": f["article"]["first_year"],
             "ease": f["article"]["ease"], "cohorts": f["article"]["cohorts"]},
            {"term": "Fall 2016 and 2017 pooled", "research_participants": f["thesis"]["biological_sciences_students"],
             "actual_ease_participants_known": False}]


def progress_rows():
    d = read(FILE)
    for label, row in zip(("plan", "article", "thesis"), validate(d), strict=True):
        yield from progress(d, [row], "irvine_ease_" + label, FILE,
                            "cohort_plan_and_nonadditive_historical_samples_no_current_pair_counts")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["check", "replay", "compare"])
    parser.add_argument("--program", type=Path, help="UTF-8 program text in page row order")
    parser.add_argument("--thesis", type=Path, help="UTF-8 dissertation excerpt, PDF pages 86–89")
    args = parser.parse_args()
    prior = read(FILE)
    validate(prior)
    if args.mode == "compare":
        if not (args.program or args.thesis):
            parser.error("compare requires --program or --thesis")
        for path, fn in ((args.program, verify_program), (args.thesis, verify_thesis)):
            if path:
                fn(path.read_text(encoding="utf8"))
    elif args.mode == "replay":
        fresh = collect()
        check(prior["facts"] == fresh["facts"] and prior["controls"] == fresh["controls"], "Selection changed")
        changed = [k for k in URLS if prior["sources"][k]["observed_sha256"] != fresh["sources"][k]["observed_sha256"]]
        print("raw_changed_selection_same", changed, "manual_excluded", list(MANUAL))
    print(args.mode, validate(prior))


if __name__ == "__main__":
    main()
