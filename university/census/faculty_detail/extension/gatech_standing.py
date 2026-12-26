"""USG classification of Georgia Tech students, kept separate from the GT registrar counts."""

from __future__ import annotations

import re

from ...source import read as data_file
from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "gatech_standing.json"
LANDING = "https://www.usg.edu/research/enrollment-reports/"
URLS = {
    "Fall 2024": "https://pxl-usgedu.terminalfour.net/prod01/channel_4/media/usg/research/documents/Fall_2024_SER_-_December_2025_Update.pdf",
    "Fall 2025": "https://pxl-usgedu.terminalfour.net/prod01/channel_4/media/usg/research/documents/Fall_2025_SER_-_December_2025_Update.pdf",
    "Fall 2026": "https://pxl-usgedu.terminalfour.net/prod01/channel_4/media/usg/research/documents/Fall-2026-SER.pdf",
    "definitions": "https://pxl-usgedu.terminalfour.net/prod01/channel_4/media/usg/research/documents/SER_Definitions_062026.pdf",
    "campus": "https://irp.gatech.edu/disclosures/student-demographics",
}
TERMS = tuple(URLS)[:3]
PAGES = {"standing": 4, "level": 5, "new": 7}
COLUMNS = {
    "standing": ["Dual Enrollment", "Freshman", "Sophomore", "Junior", "Senior", "Graduate",
                 "First Professional", "Transient", "Residents and Interns", "All Others", "Total"],
    "level": ["Lower Level", "Upper Level", "Graduate, Professional, & Residents", "Transients and Other",
              "Non-Degree Seeking", "Masters", "Educ. Spec.", "Doctorate", "First Prof."],
    "new": ["Dual Enrollment", "Beginning Freshman", "Transfer Freshman", "Transfer Sophomore",
            "Transfer Junior", "Transfer Senior", "Graduate", "First Professional", "Transient",
            "All Others", "Total"],
}
HEADINGS = {
    "standing": ("Classification of Current Enrollment", "Dual Enrollment* Freshman Sophomore Junior Senior "
                 "Graduate First Professional Transient Residents and Interns All Others Total Current Enrollment"),
    "level": ("Enrollment by Level of Classification", "Lower Level Upper Level Graduate, Professional, "
              "& Residents Transients and Other Non- Degree Seeking Masters Educ. Spec. Doctorate First Prof."),
    "new": ("New Student Enrollment by Classification", "Transfer Dual Enrollment* Beginning Freshman "
            "Freshman Sophomore Junior Senior Graduate First Professional Transient All Others Total"),
}
LEVELS = COLUMNS["standing"][1:5]
DEF = {"edition": "June 2026", "current_codes": {
    "Dual Enrollment": 11, "Freshman": 10, "Sophomore": 20, "Junior": 30, "Senior": 40},
       "beginning_freshman_eligible_codes": [10, 20, 30, 40]}
GT = "Georgia Institute of Technology"


def _p(doc, n):
    return " ".join(doc[n-1].get_text().split())


def parse_doc(doc, term):
    check(term in TERMS and term + " mid-term Academic Data Collection" in _p(doc, 2), "Publication period")
    out = {}
    for label, p in PAGES.items():
        s = _p(doc, p)
        check(term in s and all(x in s for x in HEADINGS[label]), (label, "Header"))
        check(s.count(GT) == 1 and " Georgia State University " in s, "Institution anchor")
        fields = s.split(GT)[1].split(" Georgia State University ")[0].split()
        check(len(fields) == len(COLUMNS[label]) and
              all(re.fullmatch(r"\d{1,3}(?:,\d{3})*", v) for v in fields), (term, label, fields))
        out[label] = dict(zip(COLUMNS[label], (int(v.replace(",", "")) for v in fields)))
    return out


def definitions(doc):
    check("Last Update: June 2026" in _p(doc, 1), "Definitions edition")
    for key, code in DEF["current_codes"].items():
        check(f"{key} The number of students with Student Level {code}" in _p(doc, 4), key)
    check("Student Level 10, 11, or 20" in _p(doc, 5) and "Student Level 30 or 40" in _p(doc, 5), "Levels")
    text = _p(doc, 7)
    check("Fall 2022-Present" in text and "Student Level 10, 20, 30, or 40" in text, "Beginning students")
    return DEF


def campus_totals(raw):
    from bs4 import BeautifulSoup
    rows = {}
    for table in BeautifulSoup(raw, "html.parser").select("table"):
        s = " ".join(table.get_text(" ").split())
        if "as of Census, Fall 2026" not in s:
            continue
        key = s.split(" Enrollment by ")[0]
        a = re.search(r"Institute Total ([\d,]+) [\d.]+% ([\d,]+) [\d.]+% ([\d,]+) 100\.0%$", s)
        check(key not in rows and a, "Campus total")
        m, f, total = [int(v.replace(",", "")) for v in a.groups()]
        check(m + f == total, "Campus total components")
        rows[key] = total
    check(set(rows) == {"Undergraduate", "Graduate"}, "Separate published totals")
    return rows


def _controls(term, row, campus):
    check(set(row) == set(COLUMNS), "Selected tables")
    for k, cols in COLUMNS.items():
        check(set(row[k]) == set(cols) and all(type(v) is int and v >= 0 for v in row[k].values()), k)
    s, l, n = ([row[k][c] for c in cols] for k, cols in COLUMNS.items())
    check(sum(s[:-1]) == s[-1] == sum(l[:4]), "All students")
    check(l[:4] == [sum(s[:3]), sum(s[3:5]), s[5] + s[6] + s[8], s[7] + s[9]], "Student levels")
    check(s[8] == 0 and sum(l[4:]) == l[2] and l[8] == s[6], "Graduate subgroups")
    check(sum(n[:-1]) == n[-1] <= s[-1], "New students")
    check(all(new <= current for new, current in zip(n[2:6], s[1:5])), "New transfer subset")
    four = sum(s[1:5])
    non_gp = four + s[0] + l[3]
    by_position = None
    if term == "Fall 2026":
        ug, grad = campus["Undergraduate"], campus["Graduate"]
        reference = "IRP census"
    else:
        detail, = (x["enrollment"] for x in data_file("gatech.json") if x["term"] == term)
        a = detail["by_standing"]
        ug, grad = detail["undergraduates"], detail["graduates"]
        by_position = {k: row["standing"][k] - a[k] for k in [*LEVELS, "Dual Enrollment"]}
        by_position["four_level_sum"] = four - sum(a[k] for k in LEVELS)
        by_position["transient_other_minus_special_ug"] = l[3] - a["Special Undergraduate"]
        check(ug + grad == detail["students_total"], "Fact Book total")
        reference = "GT Fact Book"
    return {"four_standings": four, "new_transfer_four_levels": sum(n[2:6]),
            "non_grad_prof_resident_residual": non_gp, "comparison": reference,
            "usg_minus_campus": {"residual_vs_ug": non_gp - ug, "grad_prof_resident_vs_grad": l[2] - grad,
                                 "all": s[-1] - ug - grad, "by_label": by_position}}


def collect():
    import pymupdf
    selected, sources = {}, {}
    for name, url in URLS.items():
        raw = get(url, maximum=12_000_000)
        if name == "campus":
            row = campus_totals(raw)
        else:
            check(raw.startswith(b"%PDF-"), name)
            with pymupdf.open(stream=raw, filetype="pdf") as doc:
                row = definitions(doc) if name == "definitions" else parse_doc(doc, name)
        sources[name] = source_record(url, raw, row)
        selected[name] = row
    return {"school_id": "gatech.edu", "landing": LANDING, "sources": sources, "pages": PAGES,
            "columns": COLUMNS, "facts": selected, "controls":
            {y: _controls(y, selected[y], selected["campus"]) for y in TERMS}}


def validate(d):
    check((d["school_id"], d["landing"], d["pages"], d["columns"]) == ("gatech.edu", LANDING, PAGES, COLUMNS),
          "Scope")
    facts = d["facts"]
    check(set(d["sources"]) == set(facts) == set(URLS) and set(d["controls"]) == set(TERMS), "Source list")
    for name, url in URLS.items():
        ref = d["sources"][name]
        check(ref["url"] == url and ref["selected_sha256"] == digest(facts[name]), name)
    check(facts["definitions"] == DEF and facts["campus"] == {"Undergraduate": 21320, "Graduate": 36952},
          "Independent campus totals")
    result = []
    for term in TERMS:
        c = _controls(term, facts[term], facts["campus"])
        check(c == d["controls"][term], term)
        result.append({"term": term, "usg_four_standings": c["four_standings"],
                       "dual_enrollment": facts[term]["standing"]["Dual Enrollment"],
                       "transient_and_other": facts[term]["level"]["Transients and Other"],
                       "new_transfers_four_standings": c["new_transfer_four_levels"],
                       "all_minus_campus": c["usg_minus_campus"]["all"], "major_by_standing": None})
    return result


def standings(term="Fall 2026"):
    d = read(FILE)
    validate(d)
    check(term in TERMS, term)
    s = d["facts"][term]["standing"]
    return {"term": term, "source": "USG SER", "four_standings": {k: s[k] for k in LEVELS},
            "others": {k: v for k, v in s.items() if k not in LEVELS + ["Total"]},
            "total": s["Total"], "new_students": d["facts"][term]["new"], "checks": d["controls"][term]}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "gatech_usg_midterm_standing", FILE,
                        "system_and_registrar_classifications_differ_no_program_cross_table")


if __name__ == "__main__":
    cli(FILE, validate, collect)
