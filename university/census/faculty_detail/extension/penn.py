"""Penn fall population totals, IR&A home-school counts and a separate school profile."""
from __future__ import annotations

import re

from ..common import check, digest, get, source_record
from ..common import read as archived
from .audit import cli, progress, read

FILE = "penn.json"
PAGE = "https://ira.upenn.edu/penn-numbers/university-composition"
URLS = {
    "university": "https://www.upenn.edu/about/facts",
    "ira": "https://public.tableau.com/views/UniversityComposition-Publicv3JAN2025/Comparison.pdf?:showVizHome=no",
    "design": "https://www.design.upenn.edu/sites/default/files/uploads/WeitzmanSchoolProfileFall2025.pdf",
}
UG = [
    "The College of Arts and Sciences", "School of Engineering and Applied Science",
    "School of Nursing", "The Wharton School",
]
GRAD = [
    "Annenberg School for Communication", "School of Arts and Sciences", "School of Dental Medicine",
    "Weitzman School of Design", "Graduate School of Education", "School of Engineering and Applied Science",
    "Carey Law School", "Perelman School of Medicine", "School of Nursing",
    "School of Social Policy & Practice", "School of Veterinary Medicine", "The Wharton School",
]
STUDENTS = ["full_time", "part_time", "total", "full_time_undergraduate", "full_time_graduate_professional"]
FACULTY = ["standing", "associated", "total", "academic_support_staff"]
IRA = [
    "Traditional Undergraduates", "Other Undergraduates", "Graduate & Professional Students",
    "Postdoctoral Affiliates", "Standing Faculty", "Associated Faculty",
]
DESIGN = ["standing_tenured_tenure_track", "associated_practice_adjunct_visiting",
          "senior_lecturers", "postdoctoral_fellows", "lecturers"]
FIELDS = ["Architecture", "Fine Arts", "Design"]
META = {
    "school_id": "upenn.edu", "period": "Fall 2025", "ira_dashboard": PAGE,
    "ira_selection": "University, AY 2026, fall student/employee census, once per home school",
    "design_scope": "Weitzman School of Design, Fall 2025 per file name, school categories (overlap unknown)",
    "comparison": "cds_extension.json, upenn.edu, 2025–26",
}


def number(text):
    return int(text.replace(",", ""))


def series(text, template, keys):
    # Require the whole sequence, including the published column names.
    hits = re.findall(template.replace("#", r"([\d,]+)"), text)
    check(len(hits) == 1 and len(hits[0]) == len(keys), template)
    return dict(zip(keys, map(number, hits[0]), strict=True))


def facts(raw):
    from bs4 import BeautifulSoup
    s = " ".join(BeautifulSoup(raw, "html.parser").get_text(" ").split())
    out = {
        "students": series(s, r"Students \(Fall 2025\) # Full-time # Part-time # Total Students "
                              r"# Full-time Undergraduate # Full-time Graduate/Professional", STUDENTS),
        "faculty": series(s, r"Faculty \(Fall 2025\) Standing # Associated # Total # Academic Support Staff #",
                           FACULTY),
    }
    for group, key, schools in (("Undergraduate", "undergraduate", UG), ("Graduate", "graduate", GRAD)):
        pattern = group + r" School Populations \(Fall 2025\) "
        pattern += " ".join(re.escape(label) + " #" for label in schools) + " #"
        out[key] = series(s, pattern, schools + ["total"])
    return out


def ira(raw):
    import pymupdf
    from unicodedata import normalize
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        page = doc[0]
        s = " ".join(page.get_text().split())
        check("AY 2026 Select Area University" in s and "counted once in their home school" in s
              and "Fall Student Census" in s and "Fall Employee Census" in s, "Penn selection or denominator")
        words = page.get_text("words")
        totals = {}
        for idx, key in enumerate(IRA):
            y = 222 + 53.6 * idx
            label = sorted((round(w[1]), w[0], w[4]) for w in words
                           if 151 < w[0] < 260 and abs(w[1] - y) < 19)
            check(normalize("NFKC", " ".join(w[2] for w in label)) == key, key)
            # Whole row control from the left chart. Retain only the aggregate in the centre.
            boxes = sorted((w[0], number(w[4])) for w in words if 40 < w[0] < 139
                           and abs(w[1] - y) < 23 and re.fullmatch(r"[\d,]+", w[4]))
            check(len(boxes) == 3 and 78 < boxes[1][0] < 98 and
                  boxes[0][1] + boxes[2][1] == boxes[1][1], key)
            totals[key] = boxes[1][1]
        return totals


def design(raw):
    import pymupdf
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        s = " ".join(doc[0].get_text().split())
    check("Weitzman School of Design" in s and "Undergraduate Students Architecture:" in s,
          "School and population")
    out = {}
    for field in FIELDS:
        out[field] = series(s, field + r": #/# \(Majors/Minors\)", ["majors", "minors"])
    out["faculty"] = series(
        s, r"Standing Faculty \(Tenured & Tenure-Track\): #,.*?Associated Faculty "
        r"\(Practice, Adjunct and Visiting\): # Senior Lecturers: # Post-Doctoral Fellows: # Lecturers: # ",
        DESIGN,
    )
    return out


def checked(row, keys):
    check(set(row) == set(keys) and all(type(n) is int and n >= 0 for n in row.values()), keys)


def reconcile(values):
    school = values["university"]
    students, faculty = school["students"], school["faculty"]
    checked(students, STUDENTS)
    checked(faculty, FACULTY)
    checked(values["ira"], IRA)
    checked(values["design"]["faculty"], DESIGN)
    check(set(values["design"]) == set(FIELDS + ["faculty"]), "Weitzman scope")
    for field in FIELDS:
        checked(values["design"][field], ["majors", "minors"])
    for group, labels in (("undergraduate", UG), ("graduate", GRAD)):
        checked(school[group], labels + ["total"])
        check(sum(school[group][k] for k in labels) == school[group]["total"], group)
    under = school["undergraduate"]["total"]
    grad = school["graduate"]["total"]
    traditional, other, professional, _, standing, associated = [values["ira"][k] for k in IRA]
    check(students["full_time"] + students["part_time"] == students["total"] == under + grad, "Students")
    check(students["full_time_undergraduate"] + students["full_time_graduate_professional"]
          == students["full_time"], "Full time")
    check(faculty["standing"] + faculty["associated"] == faculty["total"], "Faculty")
    check((under, grad, faculty["standing"], faculty["associated"])
          == (traditional + other, professional, standing, associated), "IR&A reconciliation")
    cds, = [r for r in archived("../cds_extension.json") if r["school_id"] == META["school_id"]
            and r["edition"] == "2025–26"]
    return {
        "university_ug_minus_cds_ug": under - cds["undergraduates"],
        "university_ug_minus_cds_b2_ug": under - cds["b2_undergraduates"],
        "ira_traditional_minus_cds_ug": traditional - cds["undergraduates"],
        "ira_traditional_minus_cds_b2_degree_seeking": traditional - cds["b2_degree_seeking"],
        "university_grad_minus_cds_grad": grad - cds["graduates"],
        "university_total_minus_cds_total": students["total"] - cds["students_total"],
    }


def collect():
    sources, values = {}, {}
    for key, extract in (("university", facts), ("ira", ira), ("design", design)):
        raw = get(URLS[key])
        values[key] = extract(raw)
        sources[key] = source_record(URLS[key], raw, values[key])
    data = {**META, "facts": values, "sources": sources, "differences": reconcile(values)}
    validate(data)
    return data


def validate(data):
    check(all(data[k] == v for k, v in META.items()), "Penn metadata")
    values = data["facts"]
    check(set(values) == set(data["sources"]) == set(URLS), "Source selection")
    for k, url in URLS.items():
        src = data["sources"][k]
        check(src["url"] == url and src["selected_sha256"] == digest(values[k]), k)
    check(data["differences"] == reconcile(values), "Penn differences")
    return [{"term": "2025-fall", "undergraduate_schools": len(UG), "graduate_schools": len(GRAD),
             "undergraduates": values["university"]["undergraduate"]["total"],
             "traditional_undergraduates": values["ira"][IRA[0]],
             "other_undergraduates": values["ira"][IRA[1]],
             "faculty": values["university"]["faculty"]["total"],
             "school_profiles": 1, "design_staff_categories": len(DESIGN),
             "direct_ug_instruction_available": False}]


def progress_rows():
    data = read(FILE)
    yield from progress(data, validate(data), "penn_home_school_census", FILE,
                        "school_aggregates_and_design_categories_without_ug_teaching_assignments")


if __name__ == "__main__":
    cli(FILE, validate, collect)
