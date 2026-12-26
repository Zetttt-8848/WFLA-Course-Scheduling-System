"""CDS 2025-26 B1. Entry and time-basis margins kept separate from class standing."""
from __future__ import annotations

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from zipfile import ZipFile

from ..common import check, digest, get, read as archive, source_record
from .audit import progress, read

FILE = "cds_entry.json"
CATEGORIES = ("first_time_first_year", "other_first_year", "other_degree", "degree_total",
              "other_for_credit", "total")
BASIS = ("full_time", "part_time")
DETAILS = (0, 1, 2, 4)
GROUPS = ("cds", "cds_extension")
# Word top edge in unrotated PDF points. The immutable source and B1 page are specified
# in ../../cds*_sources.json. A missing row coordinate does not supply a zero.
VERTICAL = {
    "bu": (105, 115, 125, 135, 145, 156, 198, 208, 217, 228, 238, 249),
    "dartmouth": (182, None, 200, 208, 219, 230, None, None, 276, 283, 295, 306),
    "duke": (206, 220, 229, 238, 252, 266, 298, 312, 322, 331, 345, 359),
    "emory": (285, 304, 317, 330, 350, 369, 415, 435, 448, 461, 481, 500),
    "gatech": (191, 205, 215, 224, 238, 252, None, 301, 310, 320, 334, 348),
    "northwestern": (389, 408, 423, 437, 456, 479, 564, 585, 599, 613, 632, 656),
    "princeton": (225, 240, 250, 259, 274, 289, None, None, None, 357, 372, 386),
    "rice": (213, 223, 233, 246, 257, 267, 309, 319, 329, 339, 349, 359),
    "stanford": (219, None, 241, 251, None, 286, None, None, None, 374, 392, 407),
    "ucdavis": (229, 244, 254, 263, None, 292, 327, 342, 351, 361, None, 390),
    "ucsd": (209, 223, 233, 242, None, 271, 305, 319, 329, 338, None, 358),
    "ufl": (215, 226, 238, 249, 266, 284, 318, 329, 341, 352, 369, 386),
    "umich": (381, 401, 414, 427, 445, 469, 554, 574, 587, 600, 619, 642),
    "usc": (197, 210, 218, 227, 240, 252, 283, 296, 304, 313, 326, 338),
    "wustl": (201, 216, 226, 236, 250, 264, 300, 314, 324, 335, 349, 363),
    "yale": (90, 106, 122, 137, 153, 168, 230, None, 245, 261, 276, 292),
    "georgetown": (285, 300, 310, 319, 334, 348, 383, 398, 407, 417, 432, 446),
    "nd": (178, 189, 197, 204, 215, 226, 253, 264, 272, 279, 290, 301),
}
HORIZONTAL = {
    "caltech": (351, 374, 398, 422, None, 467),
    "columbia": (317, None, 371, 404, 437, 460),
    "cornell": (348, 371, 395, 419, 443, 464),
    "tufts": (350, 373, 397, 422, 445, 467),
    "ucla": (349, 372, 396, 420, 444, 465),
    "wfu": (349, 372, 396, 420, 444, 465),
    "utexas": (351, 375, 398, 423, 446, 468),
    "cmu": ((159, 184), 209, 234, 254, 272, 297),
    "upenn": (117, None, 138, 149, None, 170),
}
WORKBOOKS = {"berkeley", "illinois", "vanderbilt", "wisc"}


def _metadata():
    specs, controls = {}, {}
    for g in GROUPS:
        for r in archive("../"+g+"_sources.json"):
            check(r["school_id"] not in specs and r["edition"] == "2025–26", "CDS edition")
            specs[r["school_id"]] = (g, r)
        controls.update({r["school_id"]: r for r in archive("../"+g+".json")})
    check(set(specs) == set(controls) == {k+".edu" for k in (set(VERTICAL) | set(HORIZONTAL) | WORKBOOKS)},
          "Expected B1 archive")
    return specs, controls


def _sum(cells):
    v = [n for n in cells if n is not None]
    check(all(type(n) in (int, float) and n >= 0 and n == int(n) for n in v), "CDS B1 numeric cell")
    return int(sum(v)) if v else None


def _workbook(raw):
    import openpyxl
    with ZipFile(BytesIO(raw)) as archive_file:
        check(sum(i.file_size for i in archive_file.infolist()) < 64_000_000, "Workbook too large")
    book = openpyxl.load_workbook(BytesIO(raw), data_only=True, read_only=True, keep_links=False)
    try:
        sheet = book["CDS-B"]
        v = {i: row[1:] for i, row in enumerate(sheet.iter_rows(min_row=4, max_row=26, max_col=5,
                                                                  values_only=True), 4)}
    finally:
        book.close()
    check("2025" in v[4][0], "Worksheet year")
    labels = ("degree-seeking, first-time first-year students", "other first-year, degree-seeking",
              "all other degree-seeking", "total degree-seeking", "all other undergraduates enrolled in credit courses")
    out = {}
    for basis, start, label in zip(BASIS, (12, 20), ("full-time", "part-time")):
        check(v[start][0].strip().lower() == "undergraduate students: "+label, "CDS-B header")
        expected = (*labels, "total undergraduate "+label+" students")
        for i, header in enumerate(expected, start+1):
            check(" ".join(v[i][0].lower().split()) == header, "CDS-B row "+str(i))
        out[basis] = [_sum(v[i][1:]) for i in range(start+1, start+7)]
    return out


def _numbers(words, y):
    if y is None:
        return []
    return [int(w[4].replace(",", "")) for w in sorted(words)
            if abs(w[1]-y) <= 1.65 and re.fullmatch(r"\d+(?:,\d{3})*", w[4])]


def _pdf(page, key):
    words = page.get_text("words")
    if key in VERTICAL:
        v = []
        for y in VERTICAL[key]:
            cells = _numbers(words, y)
            check(y is None or 1 <= len(cells) <= (4 if key == "rice" else 3), "B1 row "+key)
            if key == "rice":
                check(len(cells) in (3, 4) and sum(cells[:-1]) == cells[-1], "Rice last column")
                cells = cells[-1:]
            v.append(_sum(cells))
        return dict(zip(BASIS, (v[:6], v[6:])))
    out = {b: [] for b in BASIS}
    for j, target in enumerate(HORIZONTAL[key]):
        slices = {b: [] for b in BASIS}
        for y in target if isinstance(target, tuple) else (target,):
            if y is None:
                continue
            v = _numbers(words, y)
            if key == "upenn":
                check(len(v) == (2 if j == 0 else 4), "Penn column pairs")
                width = 2
            elif key == "caltech" and j < 3:
                check(len(v) == 2, "Caltech part-time blank")
                width = 3
            else:
                width = 4 if key == "cmu" else 3
                check(len(v) == 2*width, "Parallel B1 columns "+key)
            slices[BASIS[0]].extend(v[:width])
            slices[BASIS[1]].extend(v[width:])
        for b in BASIS:
            out[b].append(_sum(slices[b]))
    return out


def collect(cache=None):
    """No writes. Use a specified, hash-checked archive or retrieve public files sequentially."""
    d = {"edition": "2025–26", "columns": list(CATEGORIES), "facts": {}, "sources": {}}
    for school, (g, r) in sorted(_metadata()[0].items()):
        key = school[:-4]
        excel = r["layout"] == "xlsx"
        suffix = ".xlsx" if excel else ".pdf"
        info = r["files"][0]  # CMU's B table and I table have distinct URLs.
        raw = ((Path(cache)/g/(school+"-0"+suffix)).read_bytes() if cache is not None
               else get(info["url"], maximum=16_777_216))
        if not excel or cache is not None:
            check(sha256(raw).hexdigest() == info["sha256"], "Published B1 file changed "+school)
        if excel:
            values = _workbook(raw)
        else:
            import pymupdf
            with pymupdf.open(stream=raw, filetype="pdf") as doc:
                values = _pdf(doc[r["B1_attendance_page"]-1], key)
        d["facts"][school] = values
        d["sources"][school] = {**source_record(info["url"], raw, values), "publisher": r["publisher"],
                                 "page": r["B1_attendance_page"], "as_of": r["B1_as_of"],
                                 "table": "CDS-B B12:E26" if excel else "B1", "note": r["note"]}
    return d

def _missing(key, i):
    if key in VERTICAL:
        return {j for j, y in enumerate(VERTICAL[key][i*6:i*6+6]) if y is None}
    if key in HORIZONTAL:
        blank = {j for j, y in enumerate(HORIZONTAL[key]) if y is None}
        if i and key == "upenn":
            blank.add(0)
        if i and key == "caltech":
            blank.update((0, 1, 2))
        return blank
    return set()


def _validate_vector(v, missing):
    check(len(v) == 6 and {j for j, x in enumerate(v) if x is None} == missing and
          all(x is None or type(x) is int and x >= 0 for x in v), "B1 cell or missing row")
    check(sum(n for n in v[:3] if n is not None) == v[3], "Degree subtotal")
    check(v[3]+sum(n for n in v[4:5] if n is not None) == v[5], "Time-basis subtotal")


def _summarize(fact, campus=None):
    totals = [sum(fact[b][j] for b in BASIS) if all(fact[b][j] is not None for b in BASIS) else None
              for j in range(6)]
    return {"undergraduates": totals[-1], "degree_seeking": totals[3],
            "first_time_first_year": totals[0], "other_first_year": totals[1],
            "other_degree": totals[2], "other_for_credit": totals[4],
            "unreported_detail_cells": sum(1 for b in BASIS for j in DETAILS if fact[b][j] is None),
            "uc_minus_all": None if campus is None else campus-totals[-1],
            "uc_minus_degree": None if campus is None else campus-totals[3],
            "personal_timetables": None, "registered_units": None}


def validate(d):
    specs, controls = _metadata()
    uc = {r["school_id"]: r["undergraduates"] for r in archive("../uc.json") if r["fall_year"] == 2025}
    check(d["edition"] == "2025–26" and d["columns"] == list(CATEGORIES) and
          set(d["sources"]) == set(d["facts"]) == set(specs), "B1 schools")
    result = {}
    for school, (_, r) in sorted(specs.items()):
        key, raw = school[:-4], r["files"][0]
        s, f = d["sources"][school], d["facts"][school]
        check(s["url"] == raw["url"] and s["publisher"] == r["publisher"] and s["note"] == r["note"]
              and s["page"] == r["B1_attendance_page"] and s["as_of"] == r["B1_as_of"] and
              s["table"] == ("CDS-B B12:E26" if key in WORKBOOKS else "B1") and
              (s["observed_sha256"] == raw["sha256"] or key in WORKBOOKS) and
              s["selected_sha256"] == digest(f) and set(f) == set(BASIS), "Evidence "+school)
        for i, b in enumerate(BASIS):
            _validate_vector(f[b], _missing(key, i))
            check(f[b][-1] == controls[school]["undergraduates_"+b], "Archived time-basis total")
        summary = _summarize(f, uc.get(school))
        check(summary["undergraduates"] == controls[school]["undergraduates"], "Archived undergraduate total")
        summary["year_qualification"] = {
            "usc": "2024-25_header_2025_question", "bu": "edition_only",
            "caltech": "edition_only_encoding", "tufts": "edition_only_encoding",
        }.get(key, "2025_B1")
        result[school] = summary
    check(result["berkeley.edu"]["uc_minus_degree"] == 2 and result["berkeley.edu"]["uc_minus_all"] == -391
          and sum(r["unreported_detail_cells"] for r in result.values()) == 29, "Scope control")
    return result


def rows(school_id):
    """Return eight (time basis, entry group, count or None) cells. No additive totals."""
    d = read(FILE)
    check(school_id in validate(d), "Missing institution")
    return [(b, CATEGORIES[j], d["facts"][school_id][b][j]) for b in BASIS for j in DETAILS]


def summary(school_id):
    stats = validate(read(FILE))
    check(school_id in stats, "Missing institution")
    return stats[school_id]


def progress_rows():
    d = read(FILE)
    for k, stats in validate(d).items():
        term = "CDS 2025-26" if stats["year_qualification"].startswith("edition") else "Fall 2025"
        yield from progress({"school_id": k}, [{"term": term, **stats}], "cds_B1_degree_and_first_year",
                            FILE, "entry_is_not_standing_no_student_credit_load_or_course_pairs")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("check", "replay"))
    p.add_argument("--cache", help="Read existing pinned files under cds/ and cds_extension/. No writes.")
    args = p.parse_args()
    old = read(FILE)
    summaries = validate(old)
    changed = []
    if args.mode == "replay":
        new = collect(args.cache)
        check(validate(new) == summaries and old["facts"] == new["facts"], "Enrollment cells changed")
        changed = [k for k, v in old["sources"].items()
                   if v["observed_sha256"] != new["sources"][k]["observed_sha256"]]
    print(json.dumps({"mode": args.mode, "schools": len(summaries),
                      "full_panels": sum(not s["unreported_detail_cells"] for s in summaries.values()),
                      "changed_raw_same_cells": changed}))


if __name__ == "__main__":
    main()
