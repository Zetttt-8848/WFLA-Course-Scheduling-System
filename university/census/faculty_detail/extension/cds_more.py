"""Further CDS B1 groups. Require actual year in the key, keep old census and missing panels separate."""
from __future__ import annotations

import argparse
import json
import re

from ..common import check, digest, get, read as archive, source_record
from . import cds_entry, sections
from .audit import progress, read

FILE = "cds_more.json"
BASIS = cds_entry.BASIS
COLUMNS = cds_entry.CATEGORIES
PAIR = {
    "bc.edu": (184, 191, 198, 205, None, 219, None, None, None, 269, None, 283),
    "harvard.edu": (303, 322, 335, 348, 368, 388, None, None, 467, 479, None, 519),
    "uchicago.edu": (217, 232, 242, 252, 267, 282, None, None, None, 352, 367, 382),
    "unc.edu": (263, 277, 292, 306, 335, 350, 393, 408, 422, 437, 466, 480),
    "virginia.edu": (204, 216, 227, 239, 250, 262, 296, 308, 320, 331, 343, 354),
}
OTHER = {
    "brown.edu": ("https://tableau.brown.edu/t/PublicContent/views/CommonDataSet/B-Enrollment.pdf?%3AshowVizHome=no", 1),
    "mit.edu": ("https://ir.mit.edu/projects/2025-26-common-data-set/", None),
    "jhu.edu": ("https://oira.jhu.edu/wp-content/uploads/2025-2026-CDS-Johns-Hopkins-University-v2.pdf", 4),
}
NYU = "nyu.edu"
JHU = "jhu.edu"
# Aggregate transcription from the public PDF text layer. No claim of raw byte replay.
JHU_CELLS = {"full_time": [1389, 3, 4229, 5621, 58, 5679], "part_time": [None, None, 30, 30, 645, 675]}
DIRECT = (*PAIR, "uci.edu", "brown.edu", "mit.edu")
EXTRA = (*DIRECT, JHU, NYU)
TOTALS = {"bc.edu": 9654, "brown.edu": 7951, "harvard.edu": 6738, JHU: 6354, "mit.edu": 4561,
          NYU: 29471, "uchicago.edu": 7453, "uci.edu": 30260, "unc.edu": 22007, "virginia.edu": 17901}


def _location(k):
    if k in OTHER:
        url, page = OTHER[k]
        return url, 2025, page
    url, year, *_ = sections.specs()[k]
    return url, year, (None if k == NYU else 5 if k == "uci.edu" else 3)


def _paired(words, k):
    v = []
    for y in PAIR[k]:
        values = cds_entry._numbers(words, y)
        check(y is None or 1 <= len(values) <= 4, "Number of B1 columns")
        v.append(cds_entry._sum(values))
    return dict(zip(BASIS, (v[:6], v[6:])))


def _irvine(words):
    out = {b: [] for b in BASIS}
    for y in (349, 372, 396, 420, None, 465):
        v = cds_entry._numbers(words, y)
        check(len(v) == (0 if y is None else 6 if y in (420, 465) else 4), "Irvine columns")
        for i, b in enumerate(BASIS):
            out[b].append(cds_entry._sum(v[i*(len(v)//2):(i+1)*(len(v)//2)]))
    return out


def _brown(page):
    s = re.sub(r"[ \t]+", " ", page.get_text("text", sort=True))
    check("BrownUniversityCommonDataSet2025-2026" in s and "Undergraduate 7,951" in s, "Brown version")
    s = s.split("UndergraduateInstitutionalEnrollment", 1)[1].split("GraduateandProfessionalInstitutionalEnrollment")[0]
    check("Full-time Part-time" in s and "Otherfirst-year,degree-seeking" in s and
          "Allotherundergraduatesenrolledincreditcourses" in s, "Brown groups")
    v = [list(map(int, r.replace(",", "").split()))
         for r in re.findall(r"((?:[\d,]+ ){5}[\d,]+)\s*(?=\n|$)", s)]
    check(len(v) == 6 and v[4] == v[5], "Brown separate nondegree total")
    out = {}
    for i, b in enumerate(BASIS):
        vec = [sum(line[i*3:i*3+3]) for line in v[:5]]
        out[b] = vec+[vec[3]+vec[4]]
    return out


def _mit(raw):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(raw, "html.parser")
    candidates = [" ".join(t.get_text(" ").split()) for t in soup.select("table")
                  if "other undergraduates" in t.get_text().lower()]
    check(len(candidates) == 1 and "2025" in soup.get_text(), "MIT B1")
    heading = "FULL-TIME PART-TIME Men Women Unknown Men Women Unknown Undergraduates "
    s = candidates[0]
    check(s.startswith(heading), "MIT B1 columns")
    s = s[len(heading):].split(" Graduate Degree-seeking")[0]
    out = {b: [] for b in BASIS}
    for label in ("Degree-seeking, first-time first-year students", "Other first-year, degree-seeking",
                  "All other degree-seeking", "Total degree-seeking",
                  "All other undergraduates enrolled in credit courses", "Total undergraduates"):
        check(s.startswith(label+" "), "MIT B1 label")
        cells = s[len(label)+1:].split()
        nums = [int(v.replace(",", "")) if v != "–" else None for v in cells[:6]]
        check(len(nums) == 6, "MIT row")
        for i, b in enumerate(BASIS):
            out[b].append(cds_entry._sum(nums[i*3:i*3+3]))
        s = " ".join(cells[6:])
    check(not s, "MIT unidentified fields")
    return out


def _read_one(k):
    import pymupdf
    url, year, page_num = _location(k)
    raw = get(url, maximum=6_000_000)
    if k == "mit.edu":
        f = _mit(raw)
    else:
        with pymupdf.open(stream=raw, filetype="pdf") as doc:
            page = doc[page_num-1]
            if k == "brown.edu":
                f = _brown(page)
            else:
                s = " ".join(page.get_text("text", sort=True).split())
                check("October 15, "+str(year) in s and "All other degree-seeking" in s, "B1 population")
                if k == "uchicago.edu":
                    check("Common Data Set 2024-2025" in s, "Chicago heading ambiguity")
                f = _paired(page.get_text("words"), k) if k in PAIR else _irvine(page.get_text("words"))
    return f, {**source_record(url, raw, f), "mode": "direct", "year": year, "page": page_num}


def _review():
    return {r["school_id"]: r["panels"][0]["rows"]["CDS 报告单位"][:3]
            for r in archive("../review.json") if r["subject"] == "enrollment" and
            "CDS" in r["series"] and r["school_id"] in EXTRA and r["fall_year"] == 2025}


def _indirect(k):
    url, year, page_num = _location(k)
    f = JHU_CELLS if k == JHU else None
    return f, {"url": url, "year": year, "page": page_num, "accessed_utc": "2026-12-26",
               "mode": "official_pdf_text_transcription" if k == JHU else "totals_only_earlier_review",
               "bytes": None, "observed_sha256": None, "selected_sha256": digest(f)}


def collect():
    d = {"columns": list(COLUMNS), "facts": {}, "sources": {}}
    for k in EXTRA:
        d["facts"][k], d["sources"][k] = _read_one(k) if k in DIRECT else _indirect(k)
    return d


def _blanks(k, i):
    if k in PAIR:
        return {j for j, y in enumerate(PAIR[k][i*6:i*6+6]) if y is None}
    return {"uci.edu": {4}, "mit.edu": {0, 1, 4} if i else {4},
            JHU: {0, 1} if i else set(), "brown.edu": set()}[k]


def validate(d):
    prior = _review()
    controls = {r["school_id"]: r["undergraduates"] for r in archive("../institutions.json")}
    irvine = next(r["undergraduates"] for r in archive("../uc.json")
                  if r["school_id"] == "uci.edu" and r["fall_year"] == 2025)
    check(set(controls)-set(cds_entry.validate(read(cds_entry.FILE))) == set(EXTRA), "School coverage")
    check(d["columns"] == list(COLUMNS) and set(d["facts"]) == set(d["sources"]) == set(EXTRA), "CDS supplement")
    result = {}
    for k in EXTRA:
        url, year, page = _location(k)
        f, s = d["facts"][k], d["sources"][k]
        check((s["url"], s["year"], s["page"]) == (url, year, page) and s["selected_sha256"] == digest(f),
              "Source "+k)
        if k not in DIRECT:
            check((f, s) == _indirect(k), "Indirect source")
        else:
            check(s["mode"] == "direct" and re.fullmatch("[a-f0-9]{64}", s["observed_sha256"]), "Public source")
        if k == NYU:
            check(sum(prior[k][:2]) == prior[k][2] == TOTALS[k], "Earlier NYU totals")
            r = {"undergraduates": TOTALS[k], "unreported_detail_cells": 8, "degree_seeking": None}
        else:
            check(set(f) == set(BASIS), "Attendance groups")
            for i, b in enumerate(BASIS):
                cds_entry._validate_vector(f[b], _blanks(k, i))
            r = cds_entry._summarize(f, irvine if k == "uci.edu" else None)
            check(r["undergraduates"] == TOTALS[k], "Undergraduate total")
            if k in prior:
                check([f[b][-1] for b in BASIS]+[TOTALS[k]] == prior[k], "Previously read B1")
        result[k] = {**r, "term": "Fall "+str(year), "mode": s["mode"],
                     "header_conflict": k == "uchicago.edu",
                     "minus_same_fall_ipeds": TOTALS[k]-controls[k] if year == 2024 else None}
    return result


def rows(school_id, year):
    """Read these ten supplements only. An unavailable panel gives eight nulls, never eight zeros."""
    d = read(FILE)
    check(school_id in validate(d) and _location(school_id)[1] == year, "Missing school or period")
    f = d["facts"][school_id]
    return [(b, COLUMNS[j], f[b][j] if f else None) for b in BASIS for j in cds_entry.DETAILS]


def inventory():
    """All 41, keyed by stable school domain. Years and evidence modes are explicit."""
    core = cds_entry.validate(read(cds_entry.FILE))
    return {**{k: {**v, "term": "CDS 2025-26" if v["year_qualification"].startswith("edition") else "Fall 2025",
                   "mode": "published_archive"} for k, v in core.items()}, **validate(read(FILE))}


def progress_rows():
    for k, info in validate(read(FILE)).items():
        yield from progress({"school_id": k}, [info], "cds_B1_degree_supplement", FILE,
                            "NYU_detail_unverified" if k == NYU else "entry_is_not_standing_no_credit_load_or_pairs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["check", "replay"])
    parser.add_argument("--school", choices=sorted(DIRECT))
    args = parser.parse_args()
    old = read(FILE)
    validate(old)
    changed, checked = [], []
    if args.mode == "replay":
        for k in ([args.school] if args.school else DIRECT):
            f, s = _read_one(k)
            check(f == old["facts"][k], "Changed B1 rows "+k)
            if s["observed_sha256"] != old["sources"][k]["observed_sha256"]:
                changed.append(k)
            checked.append(k)
    print(json.dumps({"mode": args.mode, "checked_direct": checked, "changed_raw_same_selected": changed,
                      "manually_checked_pdf_only": JHU, "no_detail": NYU}))


if __name__ == "__main__":
    main()
