"""Boston University CGS linked sections. Verify six published positive/negative examples."""
from __future__ import annotations

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from itertools import combinations, product
import re

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "bu_teams.json"
BASE = "https://www.bu.edu/"
CGS = BASE + "cgs/"
GUIDE = CGS + "resources/academic-advising/registration/"
URLS = {
    "spring1": GUIDE + "class-of-2030-spring-registration-guidelines/",
    "spring2": GUIDE + "class-of-2029-spring-registration-guidelines/",
    "fall2": CGS + "news/class-of-2029/fall-2025-registration-guidelines/",
    "faq": GUIDE + "registration-faqs/", "team": CGS + "academics/the-team-system/",
    "bulletin": BASE + "academics/cgs/", "requirements": BASE + "academics/cgs/programs/program-of-study/",
    "courses": CGS + "academics/our-program/courses/",
    "summer_rules": CGS + "experiences/study-abroad/london-faqs/",
    "summer_counts": BASE + "today/close-ups/2026/cgs-london-semester/",
}
DATES = {"spring1": ("Spring 2027", 2030, "November 20, 2026"),
         "spring2": ("Spring 2027", 2029, "November 13, 2026"),
         "fall2": ("Fall 2025", 2028, "April 27, 2025")}
META = {
    "school_id": "bu.edu", "program": "College of General Studies (CGS), Boston University",
    "scope": "First two years. Published section-code examples and program rules, not a census of schedules.",
    "example_units": "One course, with a lecture and a lab or discussion. Spaces in sample section codes removed.",
    "credit_units": "Institutional units. Summer 104E suffix only in the course page. Cross-check uses bare 104.",
    "scope_of_dates": "Term and class from registration headings. Course, team and summer guidance otherwise undated.",
    "summer_counts": "Reported June 2, 2026. London Summer 1 and the college's second summer session.",
    "unknown": ["real section seat limits", "current section inventory", "per-team student counts",
                "instructor availability", "overlap across sessions", "individual credits or exemptions",
                "student course intersection", "exact section meetings and travel feasibility"],
}
CLASS = r"(?:HU|SS|RH|NS) (?:103|104|201|202)"


def one_team(cgs_sections):
    """Only the official CGS prefix test. Pass CGS elements only, excluding electives."""
    check(isinstance(cgs_sections, (tuple, list)) and cgs_sections, "CGS section codes required")
    check(all(isinstance(v, str) and re.fullmatch(r"[A-Z][A-Z0-9]", v) for v in cgs_sections),
          "Expected two-character uppercase example-style codes")
    return len({v[0] for v in cgs_sections}) == 1


def in_example(rows):
    return one_team([code for row in rows for code in [row["lecture"], row["component"]]])


def clean(el):
    return " ".join(el.get_text(" ").split())


def summer_teams(html):
    teams = {}
    for table in html.select("table"):
        if "Summer 2027 Term Dates" not in clean(table):
            continue
        for row in table.select("tr")[1:]:
            group, place, text = [clean(cell) for cell in row.select("th,td")]
            match = re.fullmatch(r"Summer ([12]): (\w+) (\d+) *[–-] *(\w+) (\d+)", text)
            session, m1, d1, m2, d2 = match.groups()
            months = {"May": 5, "June": 6, "August": 8}
            for team in re.findall(r"\b[A-Z]\b", group):
                check(team not in teams, "Multiple summer terms")
                teams[team] = {"place": place, "session": int(session),
                               "term_start": date(2027, months[m1], int(d1)).isoformat(),
                               "term_end": date(2027, months[m2], int(d2)).isoformat()}
    check(len(teams) == 7, "Spring first-year sections")
    return teams


def examples(key, text, html):
    term, year, opened = DATES[key]
    check(term.lower() in text.lower() and f"Class of {year}" in text and opened in text, "Applicable class")
    check("All your CGS course sections must start with the same letter!" in text and
          "your elective classes do not need to start with the same letter" in text, "Prefix rule")
    before, cases = text.split("Correct CGS course registration:", 1)
    primary, rejected = cases.split("Incorrect CGS course registration:", 1)
    tail = re.split(r"numbers for (?:Spring 2027|Fall 2025) CGS courses", before, flags=re.I)[-1]
    courses = re.findall(r"CGS (" + CLASS + r")\b", tail)
    check(len(courses) == 3, "Courses in guidance " + key)
    out = {"term": term, "class_of": year, "registration_opens": opened, "course_options": courses}
    pattern = (r"CGS ([A-Z]{2}) *(\d{3}) ([A-Z]) ([A-Z]) \(lecture\) and "
               r"([A-Z]) (\d) \((lab|discussion)\)")
    for expected, excerpt in [("correct", primary), ("incorrect", rejected)]:
        out[expected] = [{"course": f"{a} {n}", "lecture": b+c, "component": d+e, "kind": kind}
                         for a, n, b, c, d, e, kind in re.findall(pattern, excerpt)]
    if key == "spring1":
        check("HU 103" in text and "AP English Literature (score of 4 or 5)" in text and
              "IB English Language A – Literature Higher Level (score of 5 or above)" in text,
              "Advanced credits")
        out.update(summer=summer_teams(html), prior_credit={"AP English Literature 4–5": ["HU 103"],
                                                          "IB English A Literature HL 5–7": ["HU 103"]})
    if key == "spring2":
        check("AP Biology (Score of 4)* NS 201" in text and
              "AP Biology (score of 5) IB Biology Higher Level (score of 5 or above)* NS 201 (Biology I) and NS 202" in text
              and "IB Philosophy Higher Level (score of 5 or above) HU 201" in text and
              "does not exempt students from CGS HU 202" in text, "Advanced second-year credits")
        out["prior_credit"] = {"AP Biology 4": ["NS 201"], "AP Biology 5": ["NS 201", "NS 202"],
                               "IB Biology HL 5–7": ["NS 201", "NS 202"], "IB Philosophy HL 5–7": ["HU 201"]}
    if key.startswith("spring"):
        check("class passing time is 15 minutes" in text and "not considered a time conflict" in text, "Passing time")
        out["passing_minutes"] = 15
    return out


def parse(key, html):
    text = clean(html)
    if key in DATES:
        return examples(key, text, html)
    if key == "faq":
        check("no waitlist for CGS teams" in text and "must remain on the same CGS team for all CGS courses" in text
              and "does not guarantee placement in other sections on that team" in text and
              "does not accurately reflect the actual capacity of the section" in text and
              "all available sections of a required course conflict with all open CGS sections" in text and
              "automatically enrolled in their summer semester courses" in text, "Registration conditions")
        a, b = map(float, re.search(r"First semester CGS students can enroll in up to ([\d.]+) units\. "
                                    r"Continuing CGS students can enroll in up to ([\d.]+) units", text).groups())
        return {"summer": summer_teams(html), "automatic_summer_registration": True, "team_waitlist": False,
                "seat_display_confirms_capacity": False, "one_course_secures_all": False,
                "spring_first_semester_unit_limit": a, "spring_continuing_unit_limit": b,
                "conflict_condition": "all available sections of a required course conflict with all open CGS sections"}
    if key == "courses":
        check("same team of CGS faculty and students you had in Boston and earning 14 credits over six weeks" in text,
              "Summer course scope")
        return {"units": {code: int(n) for code, n in re.findall(r"CGS (" + CLASS + r"E?) .{0,140}?(\d+) credits\.", text)},
                "london_units": 14, "london_weeks": 6}
    if key == "requirements":
        check("students must take HU 104 and select at least two other CGS HU courses" in text and
              "students must take SS 104 and select at least two other CGS SS courses" in text and
              "Rhetoric (required)" in text and "Natural Sciences (required)" in text and
              "minimum of 43 unit hours" in text and "minimum of 20 elective unit hours" in text and
              "total minimum of 63 units" in text, "Program rules")
        rows = [clean(row) for row in html.select("li")]
        pairs = [re.fullmatch(r"CGS (" + CLASS + r") .{0,144}?\((\d+) units\)(?: \(London term\))?", r) for r in rows]
        return {"units": {m[1]: int(m[2]) for m in pairs if m}, "min_cgs": 43, "min_other": 20, "min_total": 63,
                "required": ["RH 103", "RH 104", "NS 201", "NS 202", "HU 104", "SS 104"],
                "additional_per_area": {"HU": 2, "SS": 2}}
    if key == "summer_rules":
        block = text.split("What will the Summer Semester in New England be like?", 1)[1]
        check("three CGS classes for a total of 14 credits" in block and "2 of their 14 credits from these experiences" in block
              and "will register you for the three CGS courses" in block, "New England summer")
        return {"new_england_courses": [a + " 104" for a in re.findall(r"\b([A-Z]{2})104:", block)],
                "units": 14, "offsite_units_included": 2}
    if key == "team":
        check("Three CGS professors, one academic advisor, and 80 CGS students" in text and
              "Each week, your faculty meet" in text and "full-time BU faculty" in text, "Team design")
        return {"professors": 3, "advisors": 1, "illustrative_students": 80, "faculty_meeting": "weekly"}
    if key == "bulletin":
        check("Three professors on a team teach three cross-disciplinary courses to a team of 70–85 students" in text
              and "social sciences, humanities, and rhetoric" in text and
              "natural sciences and mathematics, humanities, and social sciences" in text, "Team ranges")
        return {"professors": 3, "courses": 3, "students_range": [70, 85],
                "first_year_areas": ["social sciences", "humanities", "rhetoric"],
                "second_year_areas": ["natural sciences and mathematics", "humanities", "social sciences"]}
    check(key == "summer_counts" and "June 2, 2026" in text, "Reported enrollment")
    first = int(re.search(r"(\d+) students enrolled in CGS’ Summer 1 session in London", text)[1])
    second = int(re.search(r"Another (\d+) students are enrolled in the college’s second summer session", text)[1])
    return {"published": "2026-06-02", "summer_1_london": first, "summer_2": second,
            "new_england": None, "exact_joint_course_counts": None}


def extract(item):
    from bs4 import BeautifulSoup
    key, url = item
    raw = get(url)
    html = BeautifulSoup(raw, "html.parser")
    for node in html.select("header,footer,script,style,nav"):
        node.decompose()
    data = parse(key, html)
    return key, data, source_record(url, raw, data)


def options(study):
    """Enumerate only the named curriculum and 43-unit check. No timing, exemptions or electives."""
    units = study["units"]
    required = set(study["required"])
    menus = []
    for area, minimum in study["additional_per_area"].items():
        courses = sorted(code for code in units if code.startswith(area + " ") and code not in required)
        menus.append([opt for take in range(minimum, len(courses)+1) for opt in combinations(courses, take)])
    for picks in product(*menus):
        chosen = sorted(required.union(*picks))
        by_part = {n: sum(units[k] for k in chosen if k.endswith(n)) for n in ("103", "104", "201", "202")}
        count = sum(by_part.values())
        yield {"courses": chosen, "cgs_units": count, "units_by_number": by_part,
               "cgs_units_short": max(0, study["min_cgs"] - count)}


def controls(f):
    margins = {}
    for key, (term, cls, opened) in DATES.items():
        t = f[key]
        check((t["term"], t["class_of"], t["registration_opens"]) == (term, cls, opened), "Cohort scope")
        n = 3 if key == "spring1" else 2
        check(len(set(t["course_options"])) == 3 and set(t["course_options"]) <= set(f["requirements"]["units"]),
              "Listed classes")
        for field in ("correct", "incorrect"):
            rows = t[field]
            check(len(rows) == len({r["course"] for r in rows}) == n, "Published sample size")
            check(all(r["course"] in t["course_options"] and
                      r["kind"] == ("lab" if r["course"].startswith("NS ") else "discussion") for r in rows),
                  "Components")
            check(in_example(rows) == (field == "correct"), "Published team-prefix result")
        margins[key] = {"correct_team": t["correct"][0]["lecture"][0],
                        "rejected_teams": sorted({v["lecture"][0] for v in t["incorrect"]})}
    check(f["spring1"]["summer"] == f["faq"]["summer"] and set(f["spring1"]["summer"]) == set("ACDEFGH"),
          "Both summer schedules")
    check(f["spring1"]["passing_minutes"] == f["spring2"]["passing_minutes"] == 15, "Spring guidance")
    check(f["team"]["professors"] == f["bulletin"]["professors"] and
          f["bulletin"]["students_range"][0] <= f["team"]["illustrative_students"] <= f["bulletin"]["students_range"][1],
          "Team scale")
    study, courses = f["requirements"], f["courses"]
    check(len(study["units"]) == len(courses["units"]) == 12 and
          {k.removesuffix("E"): n for k, n in courses["units"].items()} == study["units"], "Course units")
    summer = f["summer_rules"]
    check(sorted(summer["new_england_courses"]) == ["HU 104", "RH 104", "SS 104"] and
          sum(study["units"][c] for c in summer["new_england_courses"]) == summer["units"] == courses["london_units"],
          "Summer load")
    check(study["min_cgs"] + study["min_other"] == study["min_total"], "Minimums")
    check(f["summer_counts"]["new_england"] is f["summer_counts"]["exact_joint_course_counts"] is None, "Unknown summer counts")
    sample = list(options(study))
    return {"examples": margins, "cgs_units_by_selection": dict(sorted(Counter(str(v["cgs_units"]) for v in sample).items())),
            "below_cgs_unit_minimum": [v for v in sample if v["cgs_units_short"]],
            "summer_2026_reported_registration_sum": f["summer_counts"]["summer_1_london"] + f["summer_counts"]["summer_2"]}


def collect():
    facts, sources = {}, {}
    with ThreadPoolExecutor(max_workers=2) as pool:
        for key, values, source in pool.map(extract, URLS.items()):
            facts[key] = values
            sources[key] = source
    d = {**META, "facts": facts, "sources": sources, "controls": controls(facts)}
    validate(d)
    return d


def validate(d):
    f = d["facts"]
    check(all(d[k] == val for k, val in META.items()) and set(f) == set(d["sources"]) == set(URLS), "Scope")
    for k, url in URLS.items():
        src = d["sources"][k]
        check(src["url"] == url and src["selected_sha256"] == digest(f[k]), "Source " + k)
    check(d["controls"] == controls(f), "CGS checks")
    return [{"term": "Fall 2025", "official_prefix_examples": 2, "class_of": 2028},
            {"term": "Summer 2026", "london_first_session": f["summer_counts"]["summer_1_london"],
             "second_session": f["summer_counts"]["summer_2"], "verified_course_intersections": None},
            {"term": "Spring 2027", "official_prefix_examples": 4, "class_of": [2029, 2030],
             "first_year_linked_summer_teams": len(f["faq"]["summer"]), "actual_participants": None}]


def example_rows():
    d = read(FILE)
    validate(d)
    for key in DATES:
        t = d["facts"][key]
        for verdict in ("correct", "incorrect"):
            yield {"term": t["term"], "school_id": d["school_id"], "class_of": t["class_of"], "source": URLS[key],
                   "published_prefix_ok": verdict == "correct", "recomputed_prefix_ok": in_example(t[verdict]),
                   "components": t[verdict], "verified_full_schedule": None}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "bu_cgs_teams_and_summer", FILE,
                        "official_rule_examples_and_session_totals_only_no_real_student_schedule_or_paired_counts")


if __name__ == "__main__":
    cli(FILE, validate, collect)
