"""Fall 2026 UVA Arts & Sciences population and separately dated enrollment guidance."""
from datetime import datetime
import re

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "virginia_arts.json"
URLS = {
    "enrollment": "https://as.virginia.edu/enrollment-data",
    "advising": "https://college.as.virginia.edu/new-students",
    "transfer": "https://college.as.virginia.edu/new-transfer-student-guide",
    "registration": "https://college.as.virginia.edu/advice-selecting-and-enrolling-classes",
}


def _match(txt, pattern):
    match = re.search(pattern, txt)
    check(match is not None, pattern)
    return [int(t.replace(",", "")) for t in match.groups()]


def parse(k, raw):
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(raw, "html.parser")
    text = " ".join((soup.select_one("main") or soup.body).get_text(" ").split())
    if k == "enrollment":
        all_students, arts = _match(text, r"As of Fall 2026, of the ([\d,]+) total students [^.]*?, ([\d,]+) ")
        ug, = _match(text, r"Total Enrollment, College of Arts and Sciences: ([\d,]+)")
        gr, = _match(text, r"Total Enrollment, Graduate School of Arts and Sciences: ([\d,]+)")
        check("Undergraduate Enrollment, Fall 2026" in text and "Graduate Student Enrollment, Fall 2026" in text,
              "Year")
        return {"term": "Fall 2026", "university_all_levels": all_students, "arts_all_levels": arts,
                "arts_undergraduate": ug, "arts_graduate_control": gr}
    when = re.search(r"Last updated: ([A-Za-z]+ \d+, \d{4})", text)
    check(when is not None, "Publication date")
    updated = datetime.strptime(when[1], "%B %d, %Y").date().isoformat()
    if k == "advising":
        check("First-Year Students: Summer Advising & Enrollment for Fall 2026" in text, "Entry cohort")
        within, other = _match(text, r"complete (\d+) credits in the College of Arts & Sciences in total"
                               r" to graduate. For students with no College-equivalent transfer credit,"
                               r" this means that no more than (\d+) credits over four years")
        return {"term": "Fall 2026 entry", "updated": updated, "arts_degree_minimum": within,
                "other_uva_schools_max_if_no_college_equivalent_transfer": other}
    if k == "transfer":
        degree, avg = _match(text, r"The (\d+) credit undergraduate degree was designed [^.]*?"
                             r"eight full-time semesters [^.]*?average of (\d+) credits per semester")
        standard, minimum = _match(text, r"standard course load at our university is (\d+) credits"
                                   r" each semester; the minimum course load for a full-time student is (\d+)")
        return {"updated": updated, "degree": degree, "nominal_semesters": 8, "average": avg,
                "standard": standard, "full_time_minimum": minimum}
    initial, opened, extra = _match(text, r"limited to (\d+) credits until the open enrollment period,"
                                    r" at which point the credit cap is increased to (\d+). If you want to take"
                                    r" (\d+) or more credits")
    return {"updated": updated, "pre_open_cap": initial, "open_cap": opened, "above_ordinary": extra}


def collect():
    facts, sources = {}, {}
    for k, url in URLS.items():
        raw = get(url)
        facts[k] = parse(k, raw)
        sources[k] = source_record(url, raw, facts[k])
    return {"school_id": "virginia.edu", "facts": facts, "sources": sources}


def validate(data):
    check(data["school_id"] == "virginia.edu" and set(data["facts"]) == set(data["sources"]) == set(URLS),
          "Public sources")
    for k, url in URLS.items():
        src = data["sources"][k]
        check(src["url"] == url and src["selected_sha256"] == digest(data["facts"][k]), k)
    enroll, entry, transfer, caps = [data["facts"][k] for k in URLS]
    check(enroll["term"] == "Fall 2026" and enroll["university_all_levels"] == 26474 and
          enroll["arts_undergraduate"] + enroll["arts_graduate_control"] == enroll["arts_all_levels"] == 12081
          and enroll["arts_undergraduate"] == 10835, "A&S scope")
    check(entry["term"] == "Fall 2026 entry" and entry["updated"] == "2026-07-21" and
          entry["arts_degree_minimum"] == 108 and
          entry["other_uva_schools_max_if_no_college_equivalent_transfer"] == 12, "Entry scope")
    check(transfer["updated"] == "2026-12-18" and transfer["full_time_minimum"] == 12 and
          transfer["standard"] == transfer["average"] == 15 and
          transfer["degree"] == transfer["nominal_semesters"] * transfer["average"] == 120, "Transfer guide")
    check(caps == {"updated": "2024-06-01", "pre_open_cap": 15, "open_cap": 18, "above_ordinary": 19},
          "Dated registration guidance")
    return [enroll, entry, {"term": "Transfer guide " + transfer["updated"], **transfer},
            {"term": "Registration guidance " + caps["updated"], **caps}]


def progress_rows():
    data = read(FILE)
    yield from progress(data, validate(data), "uva_arts_enrollment_and_credit_scope", FILE,
                        "different_cohorts_advising_dates_not_actual_load_requests_or_standing_counts")


if __name__ == "__main__":
    cli(FILE, validate, collect)
