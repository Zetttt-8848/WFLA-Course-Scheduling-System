"""Madison faculty activity in Fall 2025 and a separate campus policy effective September 2026."""

from __future__ import annotations

import re
from copy import deepcopy

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "wisconsin_faculty.json"
REPORT = "https://www.wisconsin.edu/accountability/wp-content/uploads/sites/361/2026/08/UW-2026-Accountability-Report.pdf"
POLICY = "https://policy.wisc.edu/library/UW-1100"
TERM = "Fall 2025"
RULE = {"policy": "UW-1100", "effective": "2026-09-01", "issued": "2026-04-13",
        "annual_credit_minimum_standard_full_time": {"9": 12, "12": 15},
        "standard_full_time_courses_per_semester_minimum": 1,
        "twelve_month_summer_courses_minimum": 1, "section_v_group_credits_minimum": 3,
        "adjustments_and_exclusions": True, "individual_hours_available": None}


def _values(pattern, text):
    m = re.search(pattern, text)
    check(m, "UW accountability text changed")
    return [int(v.replace(",", "")) for v in m.groups()]


def _read_report(raw):
    import pymupdf
    check(raw.startswith(b"%PDF-"), "Expected accountability PDF")
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        p, q = [" ".join(doc[k].get_text().split()).replace("–", "-") for k in (5, 6)]
    check("University of Wisconsin-Madison Accountability Report Highlights" in p, "Campus")
    instruction = re.search(
        r"Faculty Teaching Loads In fall 2025, UW-Madison faculty members taught an average of "
        r"(\d+\.\d) group instruction course sections\. In addition, they taught an average of "
        r"(\d+\.\d) students in one-on-one directed study or research settings\..*?"
        r"each faculty member taught an average of (\d+) student credit hours", q)
    check(instruction, "Faculty activity period or units")
    new_transfers, transfer_share = _values(
        r"In 2025, UW-Madison enrolled ([\d,]+) new transfer students \((\d+)% of all new undergraduates", p)
    incoming = re.search(r"In fall 2025, (\d+) high school pupils were enrolled in coursework at UW-Madison, "
                         r"and (\d+\.\d)% of new freshmen brought in a total of ([\d,]+) transfer credits", q)
    check(incoming, "Pre-entry credits")
    total, b, ms, rd, cd = _values(
        r"In 2024-25, UW-Madison conferred a record ([\d,]+) degrees, which included ([\d,]+) bachelor’s "
        r"degrees and ([\d,]+) master’s/specialist degrees, (\d+) research doctorate degrees, and "
        r"(\d+) clinical doctorate degrees", p)
    spec, masters, professional, phd = _values(
        r"In 2024-25, UW-Madison conferred (\d+) specialist degrees, ([\d,]+) master’s degrees, "
        r"(\d+) professional/ clinical doctorate degrees, and (\d+) research doctorate degrees", q)
    earned, = _values(r"2024-25 bachelor’s graduates, the average credits- to-degree earned at UW-Madison was (\d+)", p)
    return {"pdf_pages": [6, 7], "faculty_means": {"term": TERM,
            "group_instruction_sections": instruction[1], "one_on_one_directed_study_or_research_students": instruction[2],
            "student_credit_hours": int(instruction[3]), "undergraduate_only": False,
            "faculty_denominator": None, "undergraduate_only_share": None},
            "fall_entry": {"term": TERM, "high_school_pupils": int(incoming[1]),
                           "new_freshmen_with_transfer_credits_pct": incoming[2],
                           "new_freshmen_transfer_credits": int(incoming[3].replace(",", ""))},
            "transfer_students": {"year": 2025, "new_transfers": new_transfers,
                                  "percent_of_all_new_undergraduates": transfer_share},
            "degrees": {"year": "2024-25", "total": total, "bachelors": b, "masters_specialist": ms,
                        "research_doctorate": rd, "clinical_doctorate": cd, "specialist": spec,
                        "masters": masters, "professional_clinical": professional,
                        "research_doctorate_check": phd, "mean_bachelor_credits_earned_here": earned}}


def _read_policy(raw):
    from bs4 import BeautifulSoup
    s = " ".join(BeautifulSoup(raw, "html.parser").get_text(" ").split())
    for x in ["Effective Date 09-01-2026 Date Issued 04-13-2026",
              "nine-month appointment will teach a minimum of 12 credit hours per academic year",
              "totaling 15 credit hours per academic year", "must teach at least one course per semester",
              "12-month appointment must also teach one course during the summer session",
              "equivalencies not accounted for in student credit hours must teach at least three credits of group",
              "minimum credit hours reduced proportional", "Buyout", "faculty and instructional academic staff",
              "may not have to meet the course minimums per semester",
              "Clinical appointments in health disciplines and extension appointments"]:
        check(x in s, "UW-1100 rule or scope changed")
    return deepcopy(RULE)


def collect():
    raw, h = get(REPORT), get(POLICY)
    obs, rule = _read_report(raw), _read_policy(h)
    return {"school_id": "wisc.edu", "observed": obs, "policy": rule,
            "sources": {"observed": source_record(REPORT, raw, obs), "policy": source_record(POLICY, h, rule)}}


def validate(d):
    check(d["school_id"] == "wisc.edu" and d["policy"] == RULE, "Workload policy")
    for k, url in [("observed", REPORT), ("policy", POLICY)]:
        s = d["sources"][k]
        check((s["url"], s["selected_sha256"]) == (url, digest(d[k])), k)
    obs = d["observed"]
    x = obs["degrees"]
    check(x["year"] == "2024-25" and
          x["total"] == sum(x[k] for k in ("bachelors", "masters_specialist", "research_doctorate", "clinical_doctorate"))
          and x["masters"] + x["specialist"] == x["masters_specialist"]
          and x["research_doctorate"] == x["research_doctorate_check"]
          and x["clinical_doctorate"] == x["professional_clinical"], "Degrees")
    f, entry = obs["faculty_means"], obs["fall_entry"]
    t = obs["transfer_students"]
    check(obs["pdf_pages"] == [6, 7] and
          (t["year"], t["new_transfers"], t["percent_of_all_new_undergraduates"]) == (2025, 1756, 17)
          and (entry["high_school_pupils"], entry["new_freshmen_with_transfer_credits_pct"],
               entry["new_freshmen_transfer_credits"]) == (118, "91.1", 201884), "Transfer scopes")
    check(f["term"] == entry["term"] == TERM and f["faculty_denominator"] is None and
          f["undergraduate_only_share"] is None and f["undergraduate_only"] is False, "Faculty scope")
    check((f["group_instruction_sections"], f["one_on_one_directed_study_or_research_students"],
           f["student_credit_hours"]) == ("1.8", "4.0", 158), "Fall report")
    return [{"term": TERM, "mean_group_sections_per_faculty": f["group_instruction_sections"],
             "mean_individual_students_per_faculty": f["one_on_one_directed_study_or_research_students"],
             "mean_student_credit_hours_per_faculty": f["student_credit_hours"], "ug_staff_load": None,
             "new_freshmen_transfer_credits": entry["new_freshmen_transfer_credits"]}]


def references():
    d = read(FILE)
    validate(d)
    return {"observed": d["observed"], "separate_policy": d["policy"]}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "wisconsin_reported_faculty_mean_activity", FILE,
                        "not_undergraduate_specific_policy_effective_later_no_capacity_or_staff_count")


if __name__ == "__main__":
    cli(FILE, validate, collect)
