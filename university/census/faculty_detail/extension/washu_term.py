"""WashU registrarial Fall 2026 weeks 4 and 10, preserving award, level, school and FTE scopes."""
from __future__ import annotations

from decimal import Decimal
import re
from time import sleep

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "washu_term.json"
BASE = "https://registrar.washu.edu/app/uploads/2026/"
URLS = {"4": BASE+"09/Fall-2026-4th-Week-Enrollment.pdf",
        "10": BASE+"11/Fall-2026-10th-week-enrollment.pdf",
        "engineering": "https://engineering.washu.edu/about/enrollment-data.html"}
PREPARED = {"4": "September 23, 2026", "10": "November 4, 2026"}
AS = "Arts & Sciences"
OLIN = "Olin Business School"
FOX = "Sam Fox School of Design & Visual Arts"
ENG = "McKelvey School of Engineering"
CAPS = "School of Continuing & Professional Studies"
EXCH = "Inter-University Exchange"
AWARDS = ("Associate's Degree", "Bachelor's Degree", "Certificate", "Non-Degree")
TOTALS = ("Undergraduate Associate's Degree", *AWARDS[1:], "Total", "Graduate Certificate",
          "Doctor's Degree", "Master's Degree", "Non-Degree", "Total", "TOTAL UNIVERSITY")
# The same rendered school name sometimes wraps into the next row. Store that row's visible label too.
CELLS = (
    (2, AS, None, 1, "Arts & Sciences Undergraduate Bachelor's Degree"),
    (2, AS, None, 3, "Non-Degree"),
    (2, OLIN, None, 1, "Olin Business School Undergraduate Bachelor's Degree"),
    (2, OLIN, None, 3, "Non-Degree"),
    (2, FOX, "College of Architecture", 1, "Sam Fox School of Design & Undergraduate College of Architecture Bachelor's Degree"),
    (2, FOX, "College of Art", 1, "Visual Arts College of Art Bachelor's Degree"),
    (2, ENG, None, 1, "McKelvey School of Engineering Undergraduate Bachelor's Degree"),
    (2, ENG, None, 3, "Non-Degree"),
    (3, CAPS, None, 0, "School of Continuing & Undergraduate Associate's Degree"),
    (3, CAPS, None, 1, "Professional Studies Bachelor's Degree"),
    (3, CAPS, None, 2, "Certificate"),
    (3, CAPS, None, 3, "Non-Degree"),
    (3, EXCH, None, 3, "Inter-University Undergraduate Non-Degree"),
)


def _lines(page):
    return [" ".join(line.split()) for line in page.get_text(sort=True).splitlines() if line.strip()]


def _parse_row(line, prefix):
    match = re.fullmatch(re.escape(prefix) + r" ([\d,]+) ([\d,]+) ([\d,]+) ([\d,]+\.\d)", line)
    check(match, "Expected labeled registrar row "+prefix)
    return [int(x.replace(",", "")) for x in match.groups()[:3]]+[match[4].replace(",", "")]


def _registrar(k, raw):
    import pymupdf
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        check(len(doc) == (3 if k == "4" else 6), "Registrar file length")
        pages = {i: _lines(doc[i-1]) for i in (1, 2, 3)}
    title = "Fall 2026 "+k+"th Week Enrollment"
    check(pages[1][:2] == [title, "Full-Time Part-Time Total FTE"] and
          "Prepared by: The Office of the University Registrar | "+PREPARED[k] in pages[1], "Registrar date")
    check(all(pages[i][:2] == [title+" by School",
                                "School Academic Level Academic Unit Award Level Full-Time Part-Time Total FTE"]
              for i in [2, 3]), "School headers")
    totals = [_parse_row(row, label) for row, label in zip(pages[1][2:13], TOTALS, strict=True)]
    rows = []
    for page, school, unit, award, pattern in CELLS:
        if "Undergraduate" in pattern:
            starts = [i for i, line in enumerate(pages[page]) if line.startswith(pattern+" ")]
            check(len(starts) == 1, "School boundary")
            pos, = starts
        else:
            pos += 1
        values = _parse_row(pages[page][pos], pattern)
        rows.append({"page": page, "school": school, "academic_unit": unit, "award": AWARDS[award],
                     "full_time": values[0], "part_time": values[1], "headcount": values[2], "fte": values[3]})
    check(_parse_row(next(x for x in pages[3] if x.startswith("TOTAL UNIVERSITY ")), "TOTAL UNIVERSITY")
          == totals[-1], "Total repeated on school pages")
    return {"title": title, "prepared": PREPARED[k], "controls_p1": dict(zip(
            ("ug_associate", "ug_bachelor", "ug_certificate", "ug_non_degree", "ug_total", "grad_certificate",
             "grad_doctor", "grad_master", "grad_non_degree", "grad_total", "campus_total"), totals, strict=True)),
            "undergraduate_cells": rows}


def _engineering(raw):
    from bs4 import BeautifulSoup
    t = " ".join(BeautifulSoup(raw, "html.parser").get_text(" ", strip=True).split())
    m = re.search(r"Engineering Students \(Fall 2026\) Undergraduate Master's Doctoral Total ([\d,]+) (\d+) (\d+) ", t)
    check(m and "the above counts and percentages are based on the fall fourth-week census" in t,
          "Engineering scope")
    return {"period": "Fall 2026 fourth-week census", "undergraduate": int(m[1].replace(",", "")),
            "master": int(m[2]), "doctoral": int(m[3])}


def collect():
    d = {"school_id": "wustl.edu", "facts": {}, "sources": {}}
    for k, url in URLS.items():
        if d["facts"]:
            sleep(1.5)
        raw = get(url)
        facts = _engineering(raw) if k == "engineering" else _registrar(k, raw)
        d["facts"][k] = facts
        d["sources"][k] = source_record(url, raw, facts)
    return d


def _balance(values, control):
    check(all(sum(t[i] for t in values) == control[i] for i in range(3)), "Full/part headcount control")
    diff = sum(Decimal(t[3]) for t in values) - Decimal(control[3])
    check(abs(diff) <= Decimal("0.05")*(len(values)+1), "FTE residual beyond displayed precision")
    return format(diff, ".1f")


def _values(row):
    return [row[k] for k in ("full_time", "part_time", "headcount", "fte")]


def validate(d):
    f = d["facts"]
    check(d["school_id"] == "wustl.edu" and set(d["sources"]) == set(f) == set(URLS), "Campus files")
    for k, url in URLS.items():
        s = d["sources"][k]
        check(s["url"] == url and digest(f[k]) == s["selected_sha256"] and
              re.fullmatch("[a-f0-9]{64}", s["observed_sha256"]), "Source "+k)
    eng = f["engineering"]
    check([eng[k] for k in ("undergraduate", "master", "doctoral")] == [1492, 679, 605], "School census")
    output = []
    for k in ("4", "10"):
        scope = f[k]
        rows = scope["undergraduate_cells"]
        c = scope["controls_p1"]
        check(scope["title"] == "Fall 2026 "+k+"th Week Enrollment" and scope["prepared"] == PREPARED[k] and
              [(r["page"], r["school"], r["academic_unit"], r["award"]) for r in rows] ==
              [(p, s, u, AWARDS[j]) for p, s, u, j, _ in CELLS], "Cell scope")
        values = [_values(row) for row in rows]
        for v in values+list(c.values()):
            check(len(v) == 4 and all(type(x) is int and x >= 0 for x in v[:3]) and v[0]+v[1] == v[2] and
                  re.fullmatch(r"\d+\.\d", v[3]), "Cell arithmetic")
        for i, code in enumerate(("ug_associate", "ug_bachelor", "ug_certificate", "ug_non_degree")):
            _balance([_values(r) for r in rows if r["award"] == AWARDS[i]], c[code])
        grad_diff = _balance([c["grad_"+s] for s in ("certificate", "doctor", "master", "non_degree")], c["grad_total"])
        all_diff = _balance([c["ug_total"], c["grad_total"]], c["campus_total"])
        diff = _balance(values, c["ug_total"])
        head = sum(r["headcount"] for r in rows if r["school"] == ENG)
        check((c["ug_total"], head) == (([7498, 686, 8184, "7726.4"], eng["undergraduate"]) if k == "4"
                                        else ([7489, 679, 8168, "7715.1"], 1491)), "Undergraduate control")
        output.append({"term": scope["title"], "school_unit_award_cells": len(rows),
                       "full_time": c["ug_total"][0], "part_time": c["ug_total"][1],
                       "undergraduates": c["ug_total"][2], "undergraduate_fte": c["ug_total"][3],
                       "bachelor": c["ug_bachelor"][2], "engineering_ug": head,
                       "school_cell_fte_sum_minus_ug_fte": diff, "graduate_award_fte_minus_total": grad_diff,
                       "academic_level_fte_minus_campus": all_diff, "person_level_changes": None})
    return output


def rows(week):
    check(type(week) is int and week in (4, 10), "Use week 4 or 10")
    d = read(FILE)
    validate(d)
    return [{"week": week, "url": URLS[str(week)], **r} for r in d["facts"][str(week)]["undergraduate_cells"]]


def changes():
    records = []
    for a, b in zip(rows(4), rows(10), strict=True):
        keys = ("school", "academic_unit", "award")
        check(all(a[k] == b[k] for k in keys), "Unmatched population")
        records.append({**{k: a[k] for k in keys}, **{k: b[k]-a[k] for k in ("full_time", "part_time", "headcount")},
                        "fte": format(Decimal(b["fte"])-Decimal(a["fte"]), ".1f")})
    return records


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "washu_2026_fall_registrar_enrollment", FILE,
                        "cross_sectional_week_counts_no_student_paths_or_teaching_load")


if __name__ == "__main__":
    cli(FILE, validate, collect)
