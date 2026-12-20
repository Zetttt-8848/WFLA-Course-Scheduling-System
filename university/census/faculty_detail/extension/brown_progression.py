"""Class-year shares, by subject, in a pooled set of Brown graduation cohorts."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
import re
from urllib.parse import quote

from ..common import check, digest, get, source_record
from .audit import cli, progress, read
from .brown import BASE, CSV, PDF, csv_rows

FILE = "brown_progression.json"
ROOT = BASE + "CourseProgressionDashboard/"
VIEW = {"course": "CourseView", "cs": "ConcentrationView"}
NAMES = {
    "ECON0110": "Principles of Economics", "CHEM0330": "Equilibrium, Rate, Structure",
    "MATH0520": "Linear Algebra", "APMA1650": "Statistical Inference I",
    "CHEM0350": "Organic Chemistry I", "ECON1210": "Intermediate Macroeconomics",
    "MATH0100": "Single Variable Calculus, II", "ECON1110": "Intermediate Microeconomics",
    "CSCI0320": "Intro to Software Engineering", "CSCI0220": "Discrete Structrs/Probablty",
    "CSCI0200": "Prog Des: Data Structure & Alg", "CSCI1470": "Deep Learning",
    "CSCI0150": "Intro to Programming/Comp Sci", "CSCI0330": "Intro to Computer Systems",
    "CSCI1430": "Computer Vision", "CSCI0300": "Fundamentals of Computer Sys",
    "CSCI1951A": "Data Science", "CSCI1420": "Machine Learning",
}
COURSES = {
    "course": list(NAMES)[:8],
    "cs": ["MATH0520", "APMA1650", *list(NAMES)[8:], "MATH0100", "CSCI1300"],
}
STAGES = ["First-Year", "Sophomore", "Junior", "Senior"]
META = {
    "school_id": "brown.edu",
    "landing": "https://oir.brown.edu/institutional-data/course-progression",
    "graduation_years": [2024, 2025, 2026], "class_at_enrollment": STAGES,
    "course": "Total course enrollments for these graduating classes, visible rows of Course View",
    "cs": "Students completing in Computer Science who enrolled, visible rows of Concentration View",
    "missing": {"cs/CSCI1300": "Truncated printed title. No verified year breakdown."},
    "percent_unit": "Percent from 0 to 100, exact printed decimal. Not a count.",
}


def label(code):
    return code + " -- " + NAMES[code]


def urls():
    out = {k: ROOT + view + PDF for k, view in VIEW.items()}
    for group, courses in COURSES.items():
        for code in courses:
            if code in NAMES:
                name = label(code).replace(",", "\\,")
                out[group + "/" + code] = (ROOT + VIEW[group] + CSV + "&Full%20Course%20Name%20for%20Report="
                                           + quote(name, safe=""))
    return out


def pdf(raw, group):
    import pymupdf
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        p = doc[0]
        words = p.get_text("words")
        text = " ".join(p.get_text().split())
    check("Class Year at Time of Enrollment" in text and "Select Course Department All" in text
          and "Select Course Name All" in text, "Brown year scope")
    if group == "course":
        check("Total Course Enrollments for Graduated Classes of 2024, 2025, and 2026" in text and
              "Course Selected: ECON0110" in text, group)
        top, bottom = 308, 516
    else:
        check("Undergraduates Completing in Computer Science Enrolled in These Courses" in text and
              "Total Number of Undergraduates Completing in Computer Science in Last Three Years (2024, 2025, 2026)"
              in text and "Course Selected: MATH0520" in text and "Concentrations with fewer than 5" in text, group)
        top, bottom = 428, 740
    region = [(w[0], w[1], w[4]) for w in words if top < w[1] < bottom and w[0] < 227]
    codes = sorted((y, s) for x, y, s in region if x < 60 and re.fullmatch(r"[A-Z]{4}\d{4}[A-Z]?", s))
    points = sorted((y, int(s.replace(",", ""))) for x, y, s in region if x > 143 and re.fullmatch(r"[\d,]+", s))
    check([s for _, s in codes] == COURSES[group] and len(points) == len(codes), "Visible courses")
    counts = {}
    for (y, code), (py, n) in zip(codes, points, strict=True):
        check(abs(y - py) < 9.5, "Course and count alignment")
        counts[code] = n
    # Only the default course has bars on the unfiltered dashboard page.
    y0, y1 = (250, 340) if group == "course" else (375, 440)
    right = [(w[1], w[4]) for w in words if w[0] > 239 and y0 < w[1] < y1]
    labels = sorted((y, s) for y, s in right if s in STAGES)
    bars = sorted((y, int(s[:-1])) for y, s in right if re.fullmatch(r"\d+%", s))
    check([s for _, s in labels] == STAGES and len(bars) == len(labels)
          and all(abs(l[0] - r[0]) < 2 for l, r in zip(labels, bars, strict=True)), "Stage bars")
    out = {"counts": counts, "first_row_percent_display": [v for _, v in bars]}
    if group == "cs":
        n, = [int(w[4]) for w in words if 120 < w[0] < 138 and 258 < w[1] < 269 and w[4].isdigit()]
        out["cs_completers"] = n
    return out


def percentages(raw, group, code):
    rows = csv_rows(raw)
    header = rows[0]
    check(header[0] == "Class Year when Course Taken" and "Full Course Name for Report" in header,
          "Brown CSV selection")
    values = {}
    if group == "course":
        check(len(rows) == 5 and header[1] == "% of Total Hide Count Until Course Chosen", code)
        for stage, share, course in rows[1:]:
            check(course == label(code) and share.endswith("%") and stage not in values, code)
            values[stage] = share[:-1]
    else:
        check(len(rows) == 9 and header[4] == "Final Concentration for Report" and
              header[6] == "% of Total LOD Class Year Concentration", code)
        alternate = {}
        for stage, _, share, _, concentration, course, other in rows[1:]:
            check(course == label(code) and concentration == "Computer Science" and bool(share) != bool(other),
                  "CS cohort")
            target = values if other else alternate
            check(stage not in target and (share or other).endswith("%"), stage)
            target[stage] = (share or other)[:-1]
        check(values == alternate, "Repeated CS measure")
    check(set(values) == set(STAGES), code)
    return [values[k] for k in STAGES]


def compatible(count, shares):
    """Necessary arithmetic test only. No recovered counts are stored or returned."""
    return all(abs(Decimal(pct) - Decimal(round(Decimal(pct) * count / 100) * 100) / count)
               <= Decimal("0.000000001") for pct in shares)


def reconcile(values):
    out = {}
    check(set(values) == set(urls()), "Brown course selections")
    for key, codes in COURSES.items():
        base = values[key]
        check(set(base["counts"]) == set(codes), key)
        if key == "cs":
            check(type(base["cs_completers"]) is int and base["cs_completers"] > 0, "Completers")
        rates = {}
        for code in codes:
            n = base["counts"][code]
            check(type(n) is int and n > 0 and (key != "cs" or n <= base["cs_completers"]), code)
            source = key + "/" + code
            if source in META["missing"]:
                rates[code] = None
                continue
            parts = values[source]
            check(len(parts) == 4 and all(isinstance(x, str) and re.fullmatch(r"\d+(?:\.\d+)?", x) and
                  0 <= Decimal(x) <= 100 for x in parts), source)
            check(abs(sum(map(Decimal, parts)) - 100) <= Decimal("0.000000002"), source + " sum")
            if code == codes[0]:
                check([round(Decimal(x)) for x in parts] == base["first_row_percent_display"], source + " PDF")
            rates[code] = compatible(n, parts)
        out[key] = rates
    return {"displayed_count_compatible_with_percent": out}


def collect():
    facts, sources = {}, {}
    specs = list(urls().items())
    with ThreadPoolExecutor(max_workers=2) as pool:
        for i in range(0, len(specs), 2):
            batch = specs[i:i + 2]
            for (key, url), raw in zip(batch, pool.map(get, [url for k, url in batch]), strict=True):
                facts[key] = pdf(raw, key) if key in VIEW else percentages(raw, *key.split("/"))
                sources[key] = source_record(url, raw, facts[key])
    data = {**META, "facts": facts, "sources": sources, "controls": reconcile(facts)}
    validate(data)
    return data


def validate(data):
    check(all(data[k] == v for k, v in META.items()), "Brown progression metadata")
    facts = data["facts"]
    check(set(facts) == set(data["sources"]) == set(urls()), "Progression selection")
    for k, url in urls().items():
        src = data["sources"][k]
        check(src["url"] == url and src["selected_sha256"] == digest(facts[k]), k)
    checks = reconcile(facts)
    check(checks == data["controls"], "Brown denominator checks")
    return [{"term": "graduates-2024-26", "unique_subjects": len(set(COURSES["course"] + COURSES["cs"])),
             "course_view_rows": len(COURSES["course"]), "cs_view_rows": len(COURSES["cs"]),
             "cs_completers": facts["cs"]["cs_completers"], "stage_profiles": len(facts) - 2,
             "term_specific_demand_available": False}]


def progress_rows():
    data = read(FILE)
    yield from progress(data, validate(data), "brown_completed_cohorts_subject_class_year", FILE,
                        "graduation_cohorts_no_joint_course_requests_or_confirmed_percentage_denominator")


if __name__ == "__main__":
    cli(FILE, validate, collect)
