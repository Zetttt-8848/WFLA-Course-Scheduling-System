"""Notre Dame ACMS role descriptions and reciprocal undergraduate course components."""
from __future__ import annotations

import re
import time

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "nd_acms.json"
URLS = {
    "assignment": "https://acms.nd.edu/undergraduate/undergraduate-student-employment/",
    "catalog": "https://catalog.nd.edu/undergraduate/courses/acms/",
}
TAS = ["10140", "30440"]
GRADERS = ["20220", "20340", "20550", "20620", "20750", "30530", "30540", "30600"]
LINKS = {"20220": "21220", "20340": "21340", "20550": "22550", "20750": "22750", "30600": "31600"}
LIMITED = {"20620", "20750", "30530", "30540", "30600"}


def _plain(element):
    return " ".join(element.get_text(" ").split())


def _assignment(page):
    text = _plain(page)
    ta = re.search(r"Teaching Assistants \(TAs\) are used in ACMS (\d{5}) and ACMS (\d{5})", text)
    grader = re.search(r"Graders are used for ACMS ([\d, and]+)\.", text)
    times = re.search(r"approximately (\d+) hours per week at set times\. A TA will meet "
                      r"with students twice per week in (\d+)-hour increments, with (\d+) hour of prep time", text)
    check(ta and grader and times and all(t in text for t in (
        "Grader/TA Application Form", "Fall 2026", "always in the evening hours",
        "sometimes on a Saturday or Sunday", "A classroom will be assigned",
        "hours may vary", "number of students in the class"
    )), "Role or semester field changed")
    return {"application_term": "Fall 2026", "role_policy_term": None,
            "ta": list(ta.groups()), "grader": re.findall(r"\b\d{5}\b", grader[1]),
            "per_ta": {"typical_weekly_hours": int(times[1]), "weekly_meetings": 2,
                       "minutes": int(times[2]) * 60, "prep_minutes_per_week": int(times[3]) * 60,
                       "evening": True, "weekend_possible": True, "room_required": True},
            "grader_hours": None, "staff_headcount": None}


def _prereqs(element):
    if not element:
        return []
    text = _plain(element)
    check(text.startswith("Prerequisites: "), "Prerequisites header")
    out = []
    for item in text.removeprefix("Prerequisites: ").split(" or "):
        token = re.fullmatch(r"([A-Z]{2,5} \d{5})( \(may be taken concurrently\))?", item)
        check(token, "Inspect prerequisite logic")
        out.append({"course": token[1], "concurrent_explicitly_allowed": bool(token[2])})
    return out


def _catalog(page):
    check("2026-2027" in _plain(page), "Catalog year")
    rows = {}
    wanted = set(TAS) | set(GRADERS) | set(LINKS.values())
    for el in page.select(".courseblock"):
        full_code = _plain(el.select_one(".detail-code"))
        code = full_code.removeprefix("ACMS ")
        if code not in wanted:
            continue
        check(full_code == "ACMS " + code and code not in rows, "Course code")
        txt = _plain(el)
        credit = re.fullmatch(r"\((3\.5|3|0) Credit Hours\)", _plain(el.select_one(".detail-hours_html")))
        check(credit, "Credit hours")
        coreq = el.select_one(".detail-corequisites")
        mate = None
        if coreq:
            hit = re.fullmatch(r"Corequisites: ACMS (\d{5})", _plain(coreq))
            check(hit, "Verify course pairing")
            mate = hit[1]
        program = None
        if "Enrollment is limited to students with a program in" in txt:
            check("App & Comp Math & Stats (Supp), Applied & Comp Math and Stats, "
                  "Statistics or Statistics (Supp.)" in txt, "Program restriction changed")
            program = ["acms_supplementary", "acms", "statistics", "statistics_supplementary"]
        engineering = "Enrollment limited to students in the College of Engineering college" in txt
        exclusion = []
        if code == "20340":
            check("may not take more than one of" in txt and "BIOS 40411" in txt and "MATH 20340" in txt,
                  "Overlapping credit")
            exclusion = ["ACMS 20340", "BIOS 40411", "MATH 20340"]
        title = _plain(el.select_one(".detail-title"))
        component = "lab" if title.endswith(" Lab") else "tutorial" if title.endswith(" Tutorial") else "main"
        rows[code] = {"half_credit_units": int(2 * float(credit[1])), "component": component,
                      "corequisite": mate, "prerequisites_any": _prereqs(el.select_one(".detail-prerequisites")),
                      "program_filter": program, "college_filter": "engineering" if engineering else None,
                      "at_most_one": exclusion}
    check(set(rows) == wanted, "Missing target course")
    return {"academic_year": "2026-27", "courses": rows}


def collect():
    from bs4 import BeautifulSoup
    sources, facts = {}, {}
    for k, url in URLS.items():
        if sources:
            time.sleep(2)
        raw = get(url)
        p = BeautifulSoup(raw, "html.parser")
        facts[k] = _catalog(p) if k == "catalog" else _assignment(p)
        sources[k] = source_record(url, raw, facts[k])
    return {"school_id": "nd.edu", "facts": facts, "sources": sources}

def validate(d):
    check(d["school_id"] == "nd.edu" and set(d["facts"]) == set(d["sources"]) == set(URLS), "Scope")
    for k, url in URLS.items():
        src = d["sources"][k]
        check(src["url"] == url and src["selected_sha256"] == digest(d["facts"][k]), k)
    a = d["facts"]["assignment"]
    check(a["application_term"] == "Fall 2026" and a["role_policy_term"] is None
          and a["ta"] == TAS and a["grader"] == GRADERS
          and a["grader_hours"] is None and a["staff_headcount"] is None, "Assignment scope")
    h = a["per_ta"]
    check((h["weekly_meetings"], h["minutes"], h["prep_minutes_per_week"]) == (2, 120, 60)
          and h["evening"] and h["weekend_possible"] and h["room_required"]
          and h["weekly_meetings"] * h["minutes"] + h["prep_minutes_per_week"]
          == h["typical_weekly_hours"] * 60 == 300, "Teaching vs preparation")
    c = d["facts"]["catalog"]
    rows = c["courses"]
    check(c["academic_year"] == "2026-27" and set(rows) == set(TAS + GRADERS) | set(LINKS.values()),
          "Catalog coverage")
    check({k for k, v in rows.items() if v["program_filter"]} == LIMITED and
          [k for k, v in rows.items() if v["college_filter"]] == ["30440"]
          and rows["30440"]["college_filter"] == "engineering", "Enrollment exclusions")
    check(rows["20340"]["at_most_one"] == ["ACMS 20340", "BIOS 40411", "MATH 20340"],
          "Duplicate credit group")
    for k, r in rows.items():
        if k in LINKS:
            mate = LINKS[k]
            check(r["corequisite"] == mate and rows[mate]["corequisite"] == k,
                  "Pair must be explicit in both directions")
            check(r["half_credit_units"] == 7 and rows[mate]["half_credit_units"] == 0
                  and rows[mate]["component"] == ("tutorial" if mate in ("22550", "22750") else "lab"),
                  "Credit and component")
        elif k not in LINKS.values():
            check(r["corequisite"] is None and r["half_credit_units"] == 6, "Unlinked course")
        for pre in r["prerequisites_any"]:
            check(pre["concurrent_explicitly_allowed"] ==
                  (k == "20220" and pre["course"] != "MATH 10092"), "Concurrent permission")
    edges = sum(len(v["prerequisites_any"]) for v in rows.values())
    check(edges == 33, "Prerequisite alternatives")
    return [{"term": "2026–27 ACMS undergraduate catalog", "main_codes": 10,
             "zero_credit_labs": 3, "zero_credit_tutorials": 2, "prerequisite_alternatives": edges,
             "program_filtered": len(LIMITED), "restricted_to_engineering": 1},
            {"term": "ACMS undergraduate work (Fall 2026 application)", "ta_course_labels": 2,
             "grader_course_labels": 8, "usual_ta_weekly_contact_minutes": 240,
             "usual_ta_weekly_preparation_minutes": 60}]


def rows():
    d = read(FILE)
    validate(d)
    assignment = d["facts"]["assignment"]
    for code, item in sorted(d["facts"]["catalog"]["courses"].items()):
        role = "ta" if code in TAS else "grader" if code in GRADERS else None
        yield {"subject": "ACMS", "number": code, **item, "role_mentioned": role,
               "per_ta": assignment["per_ta"] if role == "ta" else None,
               "verified_staff_count": None, "assigned_room": None, "available_times": None}


def bundles():
    """One row per listed main course, with any mandatory partner."""
    catalog = {r["number"]: r for r in rows()}
    for number, row in catalog.items():
        if row["component"] == "main":
            partner = catalog.get(row["corequisite"])
            yield {"main": row, "attached": partner,
                   "half_credit_units": row["half_credit_units"] +
                   (partner["half_credit_units"] if partner else 0)}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "nd_acms_ugta_assignments", FILE,
                        "岗位说明与目录，未见实际分班号、到岗人数、占用教室或助教个人时刻。")


if __name__ == "__main__":
    cli(FILE, validate, collect)
