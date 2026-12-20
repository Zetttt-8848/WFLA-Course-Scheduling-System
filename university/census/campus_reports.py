"""School-specific counts with separate appointment, person, and enrollment scopes."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

from .cds import fetch
from .detail import check, lines, number
from .source import read


def add(*vectors):
    # Sum only printed cells. The source vector retains every blank.
    check(len({len(t) for t in vectors}) == 1, "column count")
    return [sum(c for c in col if c is not None) for col in zip(*vectors)]


def visible(v):
    return add(v)


def tufts_rows(doc, n):
    # The second page is a continuation without its own column headers.
    words = doc[n-1].get_text("words")
    title = doc[0].get_text("words") if n == 2 else words

    def x(w):
        return (w[0]+w[2])/2

    header = sorted((x(w), w[4]) for w in title if w[4] in ("T", "TT", "NTT"))
    check([c for _, c in header] == "T NTT T TT NTT TT NTT NTT".split(), n)
    columns = [v for v, _ in header] + [520]
    stops = [w[1] for w in words if w[4] == "Three"]
    bottom = min(stops) if stops else 754
    numbers = [w for w in words if (n == 2 or w[1] > 220) and w[1] < bottom and w[4].isdigit()
               and x(w) > columns[0] - 6]
    ys = sorted(w[1] for w in numbers if abs(x(w) - columns[-1]) < 8)
    result = []
    for y in ys:
        cells = [None] * len(columns)
        for w in numbers:
            if abs(w[1] - y) < 2:
                matches = [i for i, ref in enumerate(columns) if abs(x(w)-ref) < 8]
                check(len(matches) == 1 and cells[matches[0]] is None, (n, y))
                cells[matches[0]] = number(w[4])
        check(sum(visible(cells[:-1])) == cells[-1], (n, y))
        parts = [w for w in words if (135 if n in (1, 2) else 132) < w[0] < 227
                 and abs(w[1]-y) < 7]
        label = " ".join(w[4] for w in sorted(parts, key=lambda w: (w[1], w[0])))
        result.append((label, cells))
    check(sum(sum(c is not None for c in row) for _, row in result) == len(numbers), n)
    return result


RANKS = [
    "professor_T", "professor_NTT", "associate_T", "associate_TT", "associate_NTT",
    "assistant_TT", "assistant_NTT", "instructor_lecturer_practice_NTT", "total",
]
UNITS = {
    "Arts & Sciences": 32, "Engineering": 7, "Cummings": 4, "Dental": 11,
    "Fletcher": 0, "Friedman SNSP": 0, "Medical": 8, "Tisch College": 0,
}


def tufts(doc):
    check("11/1/24" in lines(doc, 1)[5], "Tufts census date")
    a, b = tufts_rows(doc, 1), tufts_rows(doc, 2)
    check(len(a) == 29 and len(b) == 17, "Tufts AS&E")
    check(add(*(v for _, v in a[:27])) == visible(a[27][1]), "A&S departments")
    check(add(a[28][1], *(v for _, v in b[:3])) == visible(b[3][1]), "A&S programs")
    check(b[4][1] == b[5][1] and b[14][1] == b[15][1], "Tufts repeated totals")
    units = {}

    def school(key, pages, total, rows=()):
        units[key] = {"pdf_pages": pages, "rows": dict(rows), "total": total}

    school("Arts & Sciences", [1, 2], b[6][1], a[:27] + [a[28]] + b[:3] + [b[4]])
    school("Engineering", [2], b[15][1], b[7:14])
    for name, n in (("Cummings", 5), ("Dental", 7)):
        data = tufts_rows(doc, n)
        check(data[-2][1] == data[-1][1], name)
        school(name, [n], data[-1][1], data[:-2])
    for name, n in (("Fletcher", 9), ("Friedman SNSP", 11), ("Tisch College", 15)):
        (_, row), = tufts_rows(doc, n)
        school(name, [n], row)
    medical = tufts_rows(doc, 13)
    check(add(*(v for _, v in medical[:5])) == visible(medical[5][1]), "Medical Basic Science")
    check(add(*(v for _, v in medical[6:9])) == visible(medical[9][1]), "Medical Other")
    school("Medical", [13], medical[-1][1], medical[:5]+medical[6:9])
    (_, grand), = tufts_rows(doc, 17)
    tenure = [number(x) for x in lines(doc, 18)[10].split()[-4:]]
    return dict(columns=RANKS, schools=units, ase_unique=b[-1][1], university_unique=grand,
                university_t_tt_ntt_total=tenure)


def verify_tufts(data):
    schools = data["schools"]
    check(data["columns"] == RANKS and schools.keys() == UNITS.keys(), "Tufts panels")
    for name, school in schools.items():
        rows, totals = school["rows"], school["total"]
        check(len(rows) == UNITS[name] and all(rows), name)
        for v in [*rows.values(), totals]:
            check(len(v) == len(RANKS) and all(x is None or (type(x) is int and x >= 0) for x in v)
                  and sum(visible(v[:-1])) == v[-1], name)
        if rows:
            check(add(*rows.values()) == visible(totals), name)
    # Three joint tenured professors count once each in the published AS&E total.
    gross = add(schools["Arts & Sciences"]["total"], schools["Engineering"]["total"])
    net = data["ase_unique"]
    check([a-b for a, b in zip(gross, visible(net))] == [3, 0, 0, 0, 0, 0, 0, 0, 3], "Tufts joint")
    others = [t["total"] for k, t in schools.items() if k not in ("Arts & Sciences", "Engineering")]
    total = data["university_unique"]
    check(add(net, *others) == total, "Tufts unique")
    check([total[0]+total[2], total[3]+total[5], total[1]+total[4]+total[6]+total[7],
           total[8]] == data["university_t_tt_ntt_total"] == [395, 115, 461, 971], "Tufts tenure")


MICHIGAN = [
    "tenure_line_professor", "tenure_line_associate", "tenure_line_assistant", "tenure_line_instructor",
    "tenure_line_total", "regular_instructional_not_on_tenure_track", "lecturer_excluding_adjunct",
    "regular_clinical_instructional", "regular_instructional_total", "research",
    "librarian_curator_archivist", "regular_total", "supplemental_instructional",
    "supplemental_research_librarian_curator_archivist", "emeritus", "faculty_total",
]


def michigan(doc):
    result = {}
    for page, label in enumerate(MICHIGAN, 1):
        data = lines(doc, page)
        check(data[3] == "Ann Arbor Campus Faculty" and data[4].endswith("2022 2023 2024 2025")
              and data[43].startswith("Total "), page)
        result[label] = [number(t) for t in data[43].split()[-4:]]
    return dict(years=[2022, 2023, 2024, 2025], by_pdf_page=result)


def verify_michigan(data):
    p = data["by_pdf_page"]
    check(data["years"] == [2022, 2023, 2024, 2025] and list(p) == MICHIGAN, "UMich labels")
    values = list(p.values())
    check(all(len(row) == 4 and all(type(i) is int and i >= 0 for i in row) for row in values),
          "UMich counts")
    for i, j in ((0, 4), (4, 8), (8, 11), (11, 15)):
        check(add(*values[i:j]) == values[j], MICHIGAN[j])
    check(values[-1] == [7954, 8189, 8426, 8526], "UMich totals")


def duke(doc):
    data = lines(doc, 5)
    check("11/1/2025" in data[0], "Duke date")

    def count(i):
        total, a, b = [number(token) for token in re.findall(r"[\d,]+", data[i])[:3]]
        check(a+b == total, data[i])
        return total

    return dict(columns=["professor", "associate", "assistant", "instructor_or_lecturer", "total"],
                tenured_and_tenure_track=[count(i) for i in (6, 7, 8)] + [None, count(5)],
                regular_instructional_and_research=[count(i) for i in (12, 13, 14, 15, 10)],
                regular_clinical=[count(i) for i in (19, 20, 21, 22, 17)],
                regular_total=count(4), non_regular_total=count(24), faculty_total=count(3))


def verify_duke(data):
    names = ["tenured_and_tenure_track", "regular_instructional_and_research", "regular_clinical"]
    for name in names:
        cells = data[name]
        check(len(cells) == 5 and sum(visible(cells[:-1])) == cells[-1], name)
    check(sum(data[n][-1] for n in names) == data["regular_total"] == 4029, "Duke regular")
    check(data["regular_total"] + data["non_regular_total"] == data["faculty_total"] == 4427,
          "Duke total")


def enrollment_reference(school_id, year):
    if year == 2026:
        return None
    ref = "institutions.json" if year == 2024 else "cds.json"
    match, = [row for row in read(ref) if row["school_id"] == school_id]
    check((year == 2024 and match["enrollment_year"] == year) or
          (year == 2025 and match["edition"] == "2025–26"), ref)
    return match["undergraduates"]


def northwestern(doc):
    schools, summary = lines(doc, 1), lines(doc, 3)
    check("10/30/2026" in schools[-2] and summary[4].startswith("UNDERGRADUATE HEADCOUNT"),
          "Northwestern term")
    out = []
    for year in (2024, 2025, 2026):
        def latest(line):
            parts = line.split()
            check(len(parts) > 23, line)
            return number(parts[year - 2027])

        rows = {}
        for i in range(5, 11):
            name = schools[i].rsplit(" ", 23)[0]
            check(schools[i+8].rsplit(" ", 23)[0] == name, name)
            rows[name] = [latest(schools[i]), latest(schools[i+8])]
        total = latest(summary[4])
        ref = enrollment_reference("northwestern.edu", year)
        out.append(dict(fall_year=year, evanston=rows, evanston_total=[latest(schools[i]) for i in (11, 19)],
                        professional_studies=[latest(schools[i]) for i in (21, 22)], undergraduate_total=total,
                        local_minus_reference=total-ref if ref is not None else None))
    return dict(columns=["full_time", "part_time"], years=out)


def verify_northwestern(data):
    check(data["columns"] == ["full_time", "part_time"] and len(data["years"]) == 3, "Northwestern")
    for year, row in zip((2024, 2025, 2026), data["years"]):
        check(row["fall_year"] == year and len(row["evanston"]) == 6, year)
        check(add(*row["evanston"].values()) == row["evanston_total"], year)
        check(sum(row["evanston_total"]) + sum(row["professional_studies"]) == row["undergraduate_total"],
              year)
        ref = enrollment_reference("northwestern.edu", year)
        check(row["local_minus_reference"] == (row["undergraduate_total"] - ref if ref is not None else None),
              year)


SPECS = {
    "tufts.edu": ("staff", "2024-11-01", [1, 2, 5, 7, 9, 11, 13, 15, 17, 18], tufts, verify_tufts),
    "umich.edu": ("staff", "2022–25, November 1", list(range(1, 17)), michigan, verify_michigan),
    "duke.edu": ("staff", "2025-11-01", [5], duke, verify_duke),
    "northwestern.edu": ("enrollment", "2024–26, fall openings as of 2026-10-30", [1, 3],
                         northwestern, verify_northwestern),
}


def metadata(school_id):
    subject, basis, pages, _, _ = SPECS[school_id]
    entry, = [s for s in read("discovery.json") if s["school_id"] == school_id]
    src = entry[subject]
    return dict(school_id=school_id, subject=subject, basis=basis, pdf_pages=pages,
                checked_utc=entry["checked_utc"], url=src["url"], sha256=src["sha256"])


def extract(school_id, cache):
    import pymupdf
    meta = metadata(school_id)
    file = school_id.split(".")[0] + (".enr.pdf" if meta["subject"] == "enrollment" else ".f.pdf")
    path = cache / file
    raw = fetch(path, meta["url"])
    check(sha256(raw).hexdigest() == meta["sha256"], path)
    if not path.exists():
        path.write_bytes(raw)
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        return dict(**meta, data=SPECS[school_id][-2](doc))


def verify(rows):
    check(len(rows) == len(SPECS), "report count")
    for school_id, report in zip(SPECS, rows):
        check({k: v for k, v in report.items() if k != "data"} == metadata(school_id), school_id)
        SPECS[school_id][-1](report["data"])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("check", "replay", "export"))
    cli.add_argument("--cache", default=Path("tmp/census/reports"), type=Path)
    args = cli.parse_args()
    if args.mode == "check":
        verify(read("campus_reports.json"))
    else:
        args.cache.mkdir(parents=True, exist_ok=True)
        rows = [extract(s, args.cache) for s in SPECS]
        verify(rows)
        if args.mode == "replay":
            check(rows == read("campus_reports.json"), "reproduced reports")
        else:
            Path(__file__).with_suffix(".json").write_text(
                json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"OK: {len(SPECS)} official reports")


if __name__ == "__main__":
    main()
