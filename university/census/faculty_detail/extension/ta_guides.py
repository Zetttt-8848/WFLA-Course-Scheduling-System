"""Wake Forest Economics and Emory College undergraduate TA role policies, not payroll or headcounts."""
from __future__ import annotations

import re

from ..common import check, digest, get, source_record
from .audit import progress, read

FILE = "ta_guides.json"
URLS = {
    "wfu.edu": "https://economics.wfu.edu/students/teaching-assistant/",
    "emory.edu": "https://oue.college.emory.edu/faculty-resources/policies/undergrad-ta.pdf",
}


def _wake(raw):
    from bs4 import BeautifulSoup

    page = BeautifulSoup(raw, "html.parser")
    text = " ".join(page.get_text(" ").split())
    maximum = re.search(r"expected to work a maximum of (\d+) hours per week", text)
    check(maximum and all(t in text for t in (
        "completed the course for which they wish to serve as a TA before starting",
        "It is also strongly encouraged", "with the instructor they are assigned to",
        "will not count towards the 4 hours of paid work a week",
        "Preference will be given to economics majors and minors",
        "in the fall for the spring semester and in the spring for the following fall semester"
    )), "Wake Forest TA requirements changed")
    return {"scope": "Economics", "period": None, "same_course_previously_completed": True,
            "economics_major_or_minor": "preferred", "paid_hours_per_week_max": int(maximum[1]),
            "attendance_with_different_instructor": "strongly_encouraged_outside_paid_hours",
            "applying_semester": {"fall": "next_spring", "spring": "next_fall"},
            "number_employed": None, "courses": None}


def _emory(raw):
    import pymupdf

    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        check(len(doc) == 3, "Check revised policy")
        intro, rules, comp = [" ".join(p.get_text(sort=True).split()) for p in doc]
    check("Undergraduate Teaching Assistants" in intro and "Emory College" in intro
          and "never proctor examinations or quizzes on their own" in rules
          and "may not receive both academic credit and payment in the same semester" in comp
          and "graded S/U" in comp and "April 22, 2022" in comp, "College policy changed")
    paid = re.findall(r"(?:work|spend) between (\d+)-(\d+) hours per week on UTA related responsibilities", comp)
    credits = re.findall(r"~(\d+)-(\d+) hours per week on TA related responsibilities, (\d+) credit "
                         r"hours? (should|may) be awarded", comp)
    check(len(paid) == len(credits) == 2 and comp.index("Hourly paid UTAs") < comp.index("Semester paid UTAs"),
          "Policy mapping")
    return {"scope": "Emory College", "approved": "2022-04-22", "pages": [1, 2, 3],
            "solo_exam_proctor": False, "credit_and_payment_same_term": False,
            "paid_typical_weekly_hours": {k: [int(lo), int(hi)] for k, (lo, hi)
                                          in zip(("hourly", "per_semester"), paid)},
            "academic_credit": [{"hours_per_week_approx": [int(lo), int(hi)], "credits": int(c),
                                 "wording": verb, "grade_basis": "S/U"} for lo, hi, c, verb in credits],
            "number_employed": None, "courses": None}


def collect():
    d = {"facts": {}, "sources": {}}
    for school, url in URLS.items():
        raw = get(url)
        d["facts"][school] = (_wake if school == "wfu.edu" else _emory)(raw)
        d["sources"][school] = source_record(url, raw, d["facts"][school])
    return d

def validate(d):
    check(set(URLS) == set(d["facts"]) == set(d["sources"]), "Source coverage")
    for school, url in URLS.items():
        src = d["sources"][school]
        fact = d["facts"][school]
        check(src["url"] == url and src["selected_sha256"] == digest(fact), school)
        check(fact["courses"] is None and fact["number_employed"] is None, school)
    w = d["facts"]["wfu.edu"]
    check(w["scope"] == "Economics" and w["period"] is None and w["same_course_previously_completed"]
          and w["economics_major_or_minor"] == "preferred" and w["paid_hours_per_week_max"] == 4
          and w["attendance_with_different_instructor"] == "strongly_encouraged_outside_paid_hours"
          and w["applying_semester"] == {"fall": "next_spring", "spring": "next_fall"}, "Wake TA")
    e = d["facts"]["emory.edu"]
    check(e["scope"] == "Emory College" and e["approved"] == "2022-04-22" and not e["solo_exam_proctor"]
          and not e["credit_and_payment_same_term"] and e["pages"] == [1, 2, 3]
          and e["paid_typical_weekly_hours"] == {"hourly": [2, 8], "per_semester": [4, 8]}, "Emory TA")
    check([(a["hours_per_week_approx"], a["credits"], a["wording"], a["grade_basis"])
           for a in e["academic_credit"]] == [([3, 4], 1, "should", "S/U"), ([6, 8], 2, "may", "S/U")],
          "Credit qualification")
    return {"wfu.edu": {"term": "Economics (undated)", "paid_weekly_max": 4},
            "emory.edu": {"term": "Emory College (policy approved 2022-04-22)",
                          "typical_hourly_pay_min_hours": 2, "typical_hourly_pay_max_hours": 8,
                          "typical_semester_pay_min_hours": 4, "typical_semester_pay_max_hours": 8,
                          "credit_guidelines": 2}}


def rows():
    d = read(FILE)
    validate(d)
    for school in URLS:
        yield {"school_id": school, "source": URLS[school], **d["facts"][school]}


def progress_rows():
    for school, row in validate(read(FILE)).items():
        yield from progress({"school_id": school}, [row], "undergraduate_ta_workload_guidance",
                            FILE, "部门或学院岗位规则，没有核实当期到岗、具体课程、人员时段或实际工作量。")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "replay"))
    mode = parser.parse_args().mode
    d = read(FILE)
    summary = validate(d)
    changed = []
    if mode == "replay":
        new = collect()
        check(validate(new) == summary and new["facts"] == d["facts"], "Reread differs")
        changed = [k for k in URLS if d["sources"][k]["observed_sha256"] !=
                   new["sources"][k]["observed_sha256"]]
    print({"mode": mode, "schools": len(summary), "changed_raw_same_selected": changed})
