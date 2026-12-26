"""BU BME annual-report cross-check. Counts and fixed numeric transcriptions, no images."""
from __future__ import annotations

from hashlib import sha256
import re
import time

from ..common import check, digest, get, source_record
from .audit import cli, progress, read
from . import bu_engineering as upo

FILE = "bu_bme.json"
ROOT = "https://www.bu.edu/eng/files/"
LEVELS = ("Freshman", "Sophomore", "Junior", "Senior")
TERMS = ("2014-15", "2016-17", "2020-21", "2021-22", "2022-23")
SOURCES = {
    "2015": ("2018/07/BU_BME-Annual-2015.pdf", 26, "2014-15"),
    "2017": ("2023/12/bme-annual-2017.pdf", 25, "2016-17"),
    "2021": ("2026/05/BME-AR-2021.pdf", 26, "2020-21"),
    "2022": ("2026/05/BME-AR-2022.pdf", 26, "2021-22"),
    "2023": ("2026/05/BME-AR-2023.pdf", 26, "2022-23"),
    "2024": ("2026/05/BU-BME-AnnualRept_2024.pdf", 26, "2022-23"),
}
# Images above the teaching chart. Entries follow the published class order.
# The first 2021 BME cell and final 2023/24 ENG total are explicitly reconstructed below.
SCANS = {
    "2017": ("6c2e4dd5cf4aaf019759d8c8f1a3778c27306a6d9a2df2d2d3c364dddde57cbf",
             [186, 165, 161, 116], [413, 419, 431, 399], 1662),
    "2021": ("66278719a24658d0add530b581f1b0cbd374ce0380dce89c875ddb3c652c3823",
             [None, 140, 135, 146], [321, 399, 443, 449], 1612),
    "2022": ("c6f9d87fdbd4f2ae690f18a4c07877f3fb811f30d161c781bc4ba30fa70670c6",
             [189, 129, 131, 139], [500, 366, 383, 477], 1726),
    "2023": ("df82e19ee3c5a9b012c98324d80e7d9f124f349a1f1a1dda27bc4a4994221f00",
             [178, 169, 118, 137], [509, 502, 335, 406], None),
    "2024": ("094266bc656a198932c3c102ae586f3ac221bc8e5129cb359d79056a6fa1be7c",
             [178, 169, 118, 137], [509, 502, 335, 406], None),
}
TEACHING = {
    "2016-17": [63, 36, 8865],
    "2020-21": [84, 39, 10573],
    "2021-22": [89, 40, 10101],
    "2022-23": [70, 42, 9939],
}


def _text_table(s):
    marker = ("ENROLLMENT FOR AY 2014-2015 BIOMEDICAL ENGINEERING FRESHMAN SOPHOMORE JUNIOR SENIOR "
              "TOTAL COLLEGE OF ENGINEERING TOTAL ")
    check(marker in s, "AY 2014-15 table")
    items = s.split(marker)[1].split(" underGraduate enrollment")[0].split()
    check(len(items) == 31 and items[25] == "TOTAL", "2015 table structure")
    a = [int(n) for n in items if n != "TOTAL"]
    for i in range(0, 30, 5):
        check(sum(a[i:i+4]) == a[i+4], "2015 row sum")
    for i in range(5):
        check(a[i]+a[10+i] == a[25+i] and a[15+i]+a[20+i] == a[5+i], "2015 column totals")
    return {"bme": a[25:29], "eng": a[5:9], "bme_total": a[29], "eng_total": a[9],
            "table_hash": None, "sum_checks": {}, "teaching": None, "eng_pct": None}


def _table_image(doc, page):
    images = [v for v in page.get_image_info(xrefs=True)
              if 245 < v["bbox"][0] < 265 and 110 < v["bbox"][1] < 130 and 270 < v["bbox"][3] < 290]
    check(len(images) == 1 and images[0]["xref"], "Undergraduate table image")
    return sha256(doc.extract_image(images[0]["xref"])["image"]).hexdigest()


def _extract(doc, version):
    _, n, year = SOURCES[version]
    page = doc[n-1]
    s = " ".join(page.get_text().split())
    ay = year[:5]+"20"+year[-2:]
    check("ENROLLMENT FOR AY "+ay in s, "Enrollment year")
    if version == "2015":
        return _text_table(s)
    ref, bme, eng, eng_total = SCANS[version]
    table_hash = _table_image(doc, page)
    check(table_hash == ref, "Aggregate table changed. Manually recheck transcription.")
    s = s.upper()
    check("UNDERGRADUATE PROGRAM" in s and "BME TEACHING HISTORY" in s, "BME panel")
    if version != "2017":
        check("BME TEACHING HISTORY - AY "+ay in s, "Teaching year")
    note = re.search(r"(\d+) STUDENTS IN THE BME PROGRAM (\d+)% OF THE COLLEGE OF ENGINEERING", s)
    credit = re.search(r"([\d,]+) TOTAL STUDENT CREDIT HOURS", s)
    counts = re.search(r"(\d+) COURSES TAUGHT(?: DURING AY "+ay+r")? (\d+) PRIMARY FACULTY", s)
    check(note and credit and counts, "Teaching and enrollment markers")
    taught_explicit = "PRIMARY FACULTY TAUGHT DURING AY "+ay in s
    teach = {"courses": int(counts[1]), "primary_faculty": int(counts[2]), "explicitly_taught": taught_explicit,
             "student_credit_hours": int(credit[1].replace(",", ""))}
    controls = ({"bme_first_year_components_sum": 57+61} if version == "2021" else
                {"eng_total_components_sum": 604+1148} if version in ("2023", "2024") else {})
    return {"bme": bme.copy(), "eng": eng.copy(), "bme_total": int(note[1]), "eng_total": eng_total,
            "eng_pct": int(note[2]), "table_hash": table_hash, "sum_checks": controls, "teaching": teach}


def collect():
    import pymupdf
    d = {"school_id": "bu.edu", "levels": list(LEVELS), "facts": {}, "sources": {}}
    for version, (path, n, year) in SOURCES.items():
        if d["facts"]:
            time.sleep(1)
        url = ROOT+path
        raw = get(url, maximum=11_000_000)
        with pymupdf.open(stream=raw, filetype="pdf") as doc:
            facts = {"page": n, "year": year, **_extract(doc, version)}
        d["facts"][version] = facts
        d["sources"][version] = source_record(url, raw, facts)
        del raw
    return d


def _detail(f):
    bme = f["bme"].copy()
    if bme[0] is None:
        bme[0] = f["sum_checks"]["bme_first_year_components_sum"]
    total = f["eng_total"] if f["eng_total"] is not None else f["sum_checks"]["eng_total_components_sum"]
    return bme, f["eng"], total


def _delta(year, bme_total, total):
    if year not in upo.YEARS:
        return None
    p = dict(upo.rows(year))
    return [bme_total-p["Biomedical"], total-sum(p.values())]


def _indicators(f, version):
    year = f["year"]
    bme, eng, total = _detail(f)
    check(len(bme) == len(eng) == 4 and all(type(x) is int and x > 0 for x in bme+eng+[f["bme_total"], total]),
          "Four levels")
    check(sum(bme) == f["bme_total"] and sum(eng) == total and all(x <= y for x, y in zip(bme, eng)),
          "BME and ENG totals")
    t = f["teaching"]
    if version == "2015":
        check(t is None and f["eng_pct"] is None and f["table_hash"] is None and not f["sum_checks"],
              "2015 coverage")
    else:
        h, m, a, college = SCANS[version]
        check((f["table_hash"], f["bme"], eng, f["eng_total"]) == (h, m, a, college), "Scan transcription")
        check([t[k] for k in ("courses", "primary_faculty", "student_credit_hours")] == TEACHING[year] and
              t["explicitly_taught"] is (year == "2016-17"), "Teaching panel")
        check(abs(f["eng_pct"]*total - 100*sum(bme))*2 <= total, "Rounded BME share")
    delta = _delta(year, sum(bme), total)
    check(delta == {"2014-15": [0, 0], "2016-17": [0, 0], "2020-21": [1, -13]}.get(year), "UPO scope check")
    return {"term": "AY "+year, "eng_students": total, "bme_students": sum(bme), "bme_and_other_cells": 8,
            "bme_and_eng_minus_upo": delta, "courses": t and t["courses"], "primary_faculty": t and t["primary_faculty"],
            "explicit_primary_who_taught": t and t["primary_faculty"] if year == "2016-17" else None,
            "student_credit_hours": t and t["student_credit_hours"], "undergraduate_only_sch": None}


def validate(d):
    check(d["school_id"] == "bu.edu" and d["levels"] == list(LEVELS) and
          set(d["sources"]) == set(d["facts"]) == set(SOURCES), "BME editions")
    result = {}
    for edition, (path, page, year) in SOURCES.items():
        f, s = d["facts"][edition], d["sources"][edition]
        check(f["page"] == page and f["year"] == year and s["url"] == ROOT+path and
              s["selected_sha256"] == digest(f), "Report source")
        r = _indicators(f, edition)
        if year in result:
            check(result[year] == r and edition == "2024", "Repeated AY panel")
            continue
        result[year] = r
    check(list(result) == list(TERMS), "Fiscal and academic years")
    return list(result.values())


def _load(year):
    check(year in TERMS, "No matched BME panel for year")
    d = read(FILE)
    validate(d)
    return next(d["facts"][k] for k, v in SOURCES.items() if v[-1] == year)


def rows(year=TERMS[-1]):
    """(class, BME or remainder of engineering, students). Nonoverlapping within this source."""
    bme, eng, _ = _detail(_load(year))
    return [(level, unit, n) for level, a, b in zip(LEVELS, bme, eng)
            for unit, n in (("BME", a), ("ENG less BME", b-a))]


def teaching(year=TERMS[-1]):
    """No conversion of teaching-history figures to faculty availability or student load."""
    return _load(year)["teaching"]


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "bu_bme_class_and_teaching", FILE,
                        "one_scope_mismatch_no_sch_split_or_individual_workload")


if __name__ == "__main__":
    cli(FILE, validate, collect)
