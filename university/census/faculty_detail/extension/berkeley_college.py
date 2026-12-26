"""Berkeley Engineering Fall 2026. Distinguish program membership counts from people."""
from __future__ import annotations

import re

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "berkeley_college.json"
URL = "https://engineering.berkeley.edu/about/facts-and-figures/"
UG = ("EECS", "ECE", "Mechanical Engineering", "Bioengineering", "Civil Engineering",
      "Environmental Engineering", "Engineering Science", "IEOR", "Materials Science", "Undeclared",
      "Nuclear Engineering", "Aerospace")
GRAD = ("EECS", "CEE", "Mechanical Engineering", "IEOR", "Materials Science", "Bioengineering",
        "Design Innovation", "Nuclear Engineering", "Development Engineering", "AS&T", "MAS-E")
FAC = ("Ladder-rank faculty", "Teaching faculty (LSOE)")
NAMES = {"undergraduate": UG, "graduate": GRAD}


def _chart(soup, name):
    marker = "Highcharts.chart('container-"+name+"'"
    found = [x.get_text() for x in soup.select("script") if marker in x.get_text()]
    check(len(found) == 1, "Published graphic "+name)
    return " ".join(found[0].split())


def _pie(soup, field, chart):
    s = _chart(soup, chart)
    check("interactive chart "+field+" enrollment" in s and "pointFormat: 'Students: " in s, "Chart scope")
    m = re.search(r"name: 'Enrollment', data: \[(.*?)\]", s)
    check(m, "Chart values")
    pairs = re.findall(r"\{ name: '([^']+)', y: (\d+), color: '#[a-f0-9A-F]+' \}", m[1])
    check(tuple(k for k, _ in pairs) == NAMES[field] and len(pairs) == m[1].count("{"), "Enrollment series")
    return {k: int(n) for k, n in pairs}


def _trend(soup, chart, measure):
    s = _chart(soup, chart)
    if chart == "enroll":
        check("Combined undergraduate and graduate" in s, "Combined headcount marker")
    y = re.search(r"categories: \[([', \d]+)\]", s)
    v = re.search(r"name: '"+measure+r" headcount', type: 'column', color: '#\w+', yAxis: 1, data: \[([\d, ]+)\]", s)
    check(y and v, "Headcount series")
    years = [x.strip("' ") for x in y[1].split(",")]
    values = [int(x) for x in v[1].split(",")]
    check(list(map(int, years)) == list(range(2016, 2027)) and len(values) == len(years), "Headcount years")
    return dict(zip(years[-4:], values[-4:]))


def _table(soup, prefix):
    tables = []
    for t in soup.select("table"):
        rows = [[" ".join(c.get_text(" ").split()) for c in row.select("td,th")] for row in t.select("tr")]
        if rows and rows[0] == ["Program", "Degrees"]:
            rows = rows[1:]
        if rows and rows[0][0] == prefix:
            tables.append(rows)
    check(len(tables) == 1 and all(len(r) == 2 and r[1].isdigit() for r in tables[0]), "Table "+prefix)
    check(len({r[0] for r in tables[0]}) == len(tables[0]), "Repeated label")
    return {k: int(v) for k, v in tables[0]}


def _parse(raw):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(raw, "html.parser")
    t = " ".join(soup.get_text(" ").split())
    m = re.search(r"Enrollment: Fall 2026 Undergraduate students: ([\d,]+) Graduate students: ([\d,]+)", t)
    check(m and "Total headcount may not equal the sum of the component elements because of duplication" in t,
          "Term or overlap caution")
    bachelor = re.search(r"Degree recipients: 2025-26 Bachelor’s degrees: ([\d,]+) Program Degrees Aerospace ", t)
    check(bachelor, "Degree reference year")
    staff = re.search(r"Faculty types Ladder-rank faculty (\d+) Teaching faculty \(LSOE\) (\d+)", t)
    check(staff, "Faculty groups")
    return {
        "Fall 2026": {group: {"headcount": int(m[i+1].replace(",", "")),
                             "membership": _pie(soup, group, ("ugrad2", "grad2")[i])}
                      for i, group in enumerate(NAMES)},
        "combined_students": _trend(soup, "enroll", "Student"),
        "faculty_headcount": _trend(soup, "faculty", "Faculty"),
        "faculty_types_undated": dict(zip(FAC, map(int, staff.groups()))),
        "academic_year_2025_26_awards": {"bachelor_total": int(bachelor[1].replace(",", "")),
                                        "by_program": _table(soup, "Aerospace")},
        "publisher_warns_about_duplication": True,
    }


def collect():
    raw = get(URL)
    f = _parse(raw)
    return {"school_id": "berkeley.edu", "facts": f, "sources": {"engineering": source_record(URL, raw, f)}}


def validate(d):
    f = d["facts"]
    check(d["school_id"] == "berkeley.edu" and set(d["sources"]) == {"engineering"} and
          d["sources"]["engineering"]["url"] == URL and d["sources"]["engineering"]["selected_sha256"] == digest(f),
          "Berkeley Engineering facts")
    enrollment = f["Fall 2026"]
    check(set(enrollment) == set(NAMES) and f["publisher_warns_about_duplication"] is True, "College scope")
    for name, count, diff in (("undergraduate", 4268, 60), ("graduate", 2368, 3)):
        v = enrollment[name]["membership"]
        check(set(v) == set(NAMES[name]) and enrollment[name]["headcount"] == count and
              all(type(n) is int and 0 < n <= count for n in v.values()) and sum(v.values())-count == diff,
              "Program membership vs college "+name)
    students, staff = f["combined_students"], f["faculty_headcount"]
    check(students == dict(zip(("2023", "2024", "2025", "2026"), (6651, 6749, 6833, 6636))) and
          staff == dict(zip(("2023", "2024", "2025", "2026"), (247, 248, 258, 260))), "Combined headcount")
    check(students["2026"] == sum(v["headcount"] for v in enrollment.values()), "College combined students")
    check(f["faculty_types_undated"] == dict(zip(FAC, (248, 12))) and
          sum(f["faculty_types_undated"].values()) == staff["2026"], "Faculty type comparison")
    dgr = f["academic_year_2025_26_awards"]
    check(dgr["bachelor_total"] == 1156 and len(dgr["by_program"]) == 14 and
          sum(dgr["by_program"].values())-dgr["bachelor_total"] == 27 and
          dgr["by_program"]["Electrical Engineering & Computer Sciences"] == 517, "Published degrees")
    u, g = enrollment["undergraduate"], enrollment["graduate"]
    check([u["membership"][k] for k in ("EECS", "ECE", "Undeclared")] == [1373, 156, 80],
          "EECS, ECE and unknown majors")
    return [{"term": "Fall 2026", "engineering_undergraduate": u["headcount"],
             "undergraduate_memberships": sum(u["membership"].values()), "undergraduate_excess": 60,
             "undeclared": u["membership"]["Undeclared"], "graduate": g["headcount"],
             "graduate_memberships": sum(g["membership"].values()), "graduate_excess": 3,
             "known_students_in_both_eecs_and_ece": None, "observed_unit_load": None},
            {"term": "2026", "engineering_faculty_headcount": staff["2026"], "undated_type_sum": 260,
             "known_teaching_assignments": None, "known_instructor_fte": None},
            {"term": "AY 2025-26", "bachelor_total": dgr["bachelor_total"], "bachelor_program_sum": 1183,
             "award_excess_not_allocated": 27}]


def _facts():
    d = read(FILE)
    validate(d)
    return d["facts"]


def panel(level="undergraduate"):
    """Membership targets only. There is no implied allocation of overlap."""
    check(level in NAMES, "Unknown college level")
    x = _facts()["Fall 2026"][level]
    return {"term": "Fall 2026", "college": "Engineering", "level": level, **x,
            "excess": sum(x["membership"].values())-x["headcount"]}


def bounds(programs, level="undergraduate", *, assume_exhaustive=False):
    """Bounds conditional on unique students within each reported program and a common population."""
    p = panel(level)
    check(isinstance(programs, (list, tuple)) and programs and all(k in NAMES[level] for k in programs) and
          len(set(programs)) == len(programs) and type(assume_exhaustive) is bool, "Distinct program list")
    counts = [p["membership"][k] for k in programs]
    lower = max(counts)
    if assume_exhaustive:
        lower = max(lower, sum(counts)-p["excess"])
    return {"level": level, "assume_exhaustive": assume_exhaustive, "membership_sum": sum(counts),
            "union_lower": lower, "union_upper": min(sum(counts), p["headcount"]), "observed_union": None}


def compare(histogram, level="undergraduate"):
    """Compare nonoverlapping anonymous counts by set of reported labels. Keep unassigned people."""
    p = panel(level)
    seen = set()
    predicted = dict.fromkeys(p["membership"], 0)
    total = missing = overlap = 0
    for labels, n in histogram:
        check(isinstance(labels, (list, tuple)) and all(k in predicted for k in labels)
              and len(set(labels)) == len(labels), "Program set")
        key = frozenset(labels)
        check(key not in seen and type(n) is int and n >= 0, "Duplicate cell or invalid count")
        seen.add(key)
        total += n
        if not labels:
            missing += n
        if len(labels) > 1:
            overlap += n
        for k in labels:
            predicted[k] += n
    check(total > 0, "No simulated roster")
    return {"headcount_delta": total-p["headcount"], "membership_delta": {
                k: predicted[k]-target for k, target in p["membership"].items()},
            "simulated_students_without_labels": missing, "simulated_students_with_multiple_labels": overlap,
            "excess_delta": sum(predicted.values())-total-p["excess"], "course_eligibility": None}


def faculty():
    f = _facts()
    return {"annual_headcount": f["faculty_headcount"], "undated_types": f["faculty_types_undated"],
            "term_or_department_teaching_load": None}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "berkeley_engineering_membership",
                        FILE, "program_overlap_not_identified_faculty_headcount_not_course_supply")


if __name__ == "__main__":
    cli(FILE, validate, collect)
