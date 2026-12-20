"""Past UW–Madison program reports. Keep reported cohort sizes separate from course enrollment totals."""
from __future__ import annotations

import argparse
from itertools import combinations
from pathlib import Path
import re

from ..common import check, digest, get, source_record
from .audit import progress, read

FILE = "wisconsin_history.json"
URLS = {
    "Fall 2020": "https://news.wisc.edu/native-november-in-new-first-year-interest-group-students-connect-with-the-land-through-indigenous-lens/",
    "Fall 2024": "https://psych.wisc.edu/news/first-year-students-explore-language-learning-through-small-seminar-in-psychology/",
}
META = {
    "school_id": "wisc.edu", "program": "First-Year Interest Groups",
    "unit": "Reported cohort participating in a shared three-course package. Not full section or course enrollment.",
    "population": "UW–Madison first-year students in the reported group. Other students in linked classes not covered.",
    "status": "University news accounts, not a registrar extract. Pair and triple counts are implied by reported "
              "same-group participation. Not independent measurements.",
    "not_observed": ["individual registrations", "census-date enrollment", "withdrawals", "exceptions",
                     "unserved demand", "auditors and graduate students in linked classes", "capacity",
                     "actual workload minutes", "Fall 2026 group headcounts"],
}
PSYCH = {"population": 20, "basis": "reported_completion", "term_basis": "group caption",
         "labels": ["Language and the Human Experience", "Biological Anthropology", "Linguistics"],
         "codes": [None, None, None], "main_weekly_meetings": None, "main_teaching_roles": None}


def land(raw):
    from bs4 import BeautifulSoup
    page = " ".join(BeautifulSoup(raw, "html.parser").get_text(" ").split())
    check(all(phrase in page for phrase in ("November 17, 2020", "this fall for the first time",
              "all of the students in each FIG enroll in all of the classes",
              "other two linked courses in the FIG", "co-teaching a course", "twice-weekly class")),
          "2020 course scope")
    size = int(re.search(r"The (\d+) students in the class", page)[1])
    check(f"{size} first-year students" in page, "Report corroboration")
    labels = ["Land Education", "First Semester Ojibwe", "Principles of Environmental Science"]
    codes = [re.search(re.escape(name) + r"” \(([A-Za-z ]+ \d+)\)", page)[1] for name in labels]
    return {"population": size, "basis": "reported_group_enrollment", "term_basis": "publication date and text",
            "labels": labels, "codes": codes, "main_weekly_meetings": 2, "main_teaching_roles": 2}


def verify_psych(text):
    page = " ".join(text.split())
    check("Fall 2024" in page and "20 first-year UW" in page and "cohort of 20 students completed" in page
          and "two other courses" in page and "together as a cohort" in page, "Cohort and caption")
    check(all(item in page for item in PSYCH["labels"]), "Three classes")


def controls(facts):
    check(set(facts) == set(URLS) and facts["Fall 2024"] == PSYCH, "Histories")
    out = {}
    for term, f in facts.items():
        n = f["population"]
        check(type(n) is int and n > 0 and len(f["labels"]) == len(set(f["labels"])) == len(f["codes"]) == 3,
              "Cohort")
        check((term == "Fall 2024" and all(code is None for code in f["codes"])) or
              (term == "Fall 2020" and all(re.fullmatch(r"[A-Za-z ]+ \d+", code) for code in f["codes"])),
              "Do not guess missing codes")
        out[term] = {"implied_group_course_occurrences": 3*n, "implied_group_pair_occurrences": 3*n,
                     "all_students_taking_each_course": None, "all_students_sharing_all_three": None}
    return out


def collect():
    raw = get(URLS["Fall 2020"])
    facts = {"Fall 2020": land(raw), "Fall 2024": PSYCH}
    doc = {**META, "facts": facts, "controls": controls(facts),
           "sources": {"Fall 2020": source_record(URLS["Fall 2020"], raw, facts["Fall 2020"]),
                       "Fall 2024": {"url": URLS["Fall 2024"], "accessed_utc": "2026-12-20",
                                     "observed_sha256": None, "selected_sha256": digest(PSYCH)}}}
    validate(doc)
    return doc


def validate(d):
    check(all(d[k] == v for k, v in META.items()) and set(d["sources"]) == set(URLS), "Metadata")
    for term, url in URLS.items():
        src = d["sources"][term]
        check(src["url"] == url and src["selected_sha256"] == digest(d["facts"][term])
              and (src["observed_sha256"] is None) == (term == "Fall 2024"), term)
    check(controls(d["facts"]) == d["controls"], "Implied occurrences")
    return [{"term": term, "first_year_group": f["population"], "known_codes": sum(bool(k) for k in f["codes"]),
             "reported_joint_classes": 3, "basis": f["basis"], "independent_pair_counts": False}
            for term, f in d["facts"].items()]


def pair_rows():
    d = read(FILE)
    validate(d)
    for term, f in d["facts"].items():
        for i, j in combinations(range(3), 2):
            yield {"school_id": d["school_id"], "term": term, "basis": f["basis"],
                   "label1": f["labels"][i], "label2": f["labels"][j],
                   "course1": f["codes"][i], "course2": f["codes"][j], "shared_group_size": f["population"],
                   "independent_pair_total": None, "source": URLS[term]}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "wisconsin_historical_shared_group_reports", FILE,
                        "institutional_news_cohort_size_not_course_totals_or_current_requests")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["check", "replay", "compare"])
    p.add_argument("--text", type=Path, help="Indexed Psychology article text with caption")
    args = p.parse_args()
    d = read(FILE)
    rows = validate(d)
    if args.mode == "replay":
        new = collect()
        check(d["facts"] == new["facts"], "Published facts changed")
        key = "Fall 2020"
        print("online_Fall_2020_raw_changed",
              new["sources"][key]["observed_sha256"] != d["sources"][key]["observed_sha256"])
    elif args.mode == "compare":
        if not args.text:
            p.error("compare requires --text")
        verify_psych(args.text.read_text(encoding="utf8"))
    print(args.mode, rows)


if __name__ == "__main__":
    main()
