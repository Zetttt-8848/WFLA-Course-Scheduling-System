"""Selected Fall 2025 school-specific breakdowns. PDF access is opt-in only."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

from .cds import fetch
from .source import read

ATTENDANCE = ["full_time", "part_time", "total"]


def check(condition, label):
    if not condition:
        raise ValueError(f"校方细表未通过核对 {label}")


def lines(doc, page):
    return [" ".join(line.split()) for line in doc[page - 1].get_text(sort=True).splitlines()
            if line.strip()]


def number(token):
    check(re.fullmatch(r"\d+(?:,\d{3})*", token), token)
    return int(token.replace(",", ""))


def table(page, columns, rows, total):
    out = dict(pdf_page=page, columns=columns, rows=rows, total=total)
    validate_table(out)
    return out


def validate_table(t, *, blanks=False):
    cols, rows, totals = t["columns"], t["rows"], t["total"]
    n = len(cols)
    check(n and cols[-1] == "total" and len(set(cols)) == n and rows, cols)
    for label, cells in [*rows.items(), ("total", totals)]:
        check(label and len(cells) == n and cells[-1] is not None, label)
        check(all((blanks and x is None and label != "total")
                  or (type(x) is int and x >= 0) for x in cells), label)
        if n > 1:
            check(sum(x for x in cells[:-1] if x is not None) == cells[-1], label)
    for i, col in enumerate(cols):
        present = [row[i] for row in rows.values() if row[i] is not None]
        check(sum(present) == totals[i], col)


def numeric_rows(doc, page, start, stop, count, *, discard=0):
    result = {}
    for line in lines(doc, page)[start:stop]:
        parts = line.split()
        if discard:
            parts = parts[:-discard]
        name = " ".join(parts[:-count])
        check(name and name not in result, line)
        result[name] = [number(token) for token in parts[-count:]]
    check(len(result) == stop - start, page)
    return result


def attendance(doc, page, start, stop, total_label, *, fte_cols=1):
    rows = numeric_rows(doc, page, start, stop, 3, discard=fte_cols)
    total = rows.pop(total_label)
    return table(page, ATTENDANCE, rows, total)


def wash_u(doc):
    check("Fall 2025 10th Week" in lines(doc, 6)[0], "Washington University")
    return {
        "school": attendance(doc, 6, 2, 10, "Total"),
        "award": attendance(doc, 1, 2, 7, "Total"),
    }


def wake_forest(doc):
    check("September 30, 2025" in lines(doc, 1), "Wake Forest")
    return {"class": attendance(doc, 1, 4, 10, "* UG TOTAL", fte_cols=3)}


def columbia(doc):
    check("10-14-2025" in lines(doc, 1)[0], "Columbia")
    rows = numeric_rows(doc, 1, 4, 8, 7)
    columns = ["bachelor", "master", "doctoral_research", "doctoral_professional",
               "certificate", "non_degree", "total"]
    total = rows.pop("UNDERGRADUATE SCHOOLS")
    return {"school": table(1, columns, rows, total)}


def columbia_staff(doc):
    panels = {}
    columns = ["professor", "associate_professor", "assistant_professor_or_instructor",
               "special_instructional_faculty", "total"]
    for page in range(1, 6):
        header = lines(doc, page)
        check("Fall 2025" in header[1], "Columbia staff")
        rows = numeric_rows(doc, page, 4, 12 if page == 2 else 27, 5)
        labels = list(rows)
        all_rows = {}
        groups = ((0, 5),) if page == 2 else ((0, 6), (6, 15), (15, 20))
        for start, end in groups:
            division = labels[start]
            units = {s: rows[s] for s in labels[start+1:end]}
            table(page, columns, units, rows[division])
            all_rows.update({division + " / " + s: counts for s, counts in units.items()})
        morning = ([0]*5 if page == 2 else [a+b for a, b in zip(rows[labels[0]], rows[labels[6]])])
        check(morning == rows["Subtotal, Morningside Campus"], "Morningside")
        check(rows[labels[groups[-1][0]]] == rows["Subtotal, Medical Center Campus"], "Medical Center")
        panels[header[2]] = table(page, columns, all_rows, rows["UNIVERSITY TOTAL"])
    return panels


def northwestern(doc):
    # Numeric columns are sparse. Project each cell onto the matching school's
    # printed total in that panel, retaining blanks (even if a sum implies 0).
    header = lines(doc, 1)
    check(header[4] == "FALL 2025" and "Medill Music SoC McCormick Kellogg" in header[6],
          "Northwestern")
    columns = ["WCAS", "SESP", "Medill", "Bienen Music", "SoC", "McCormick", "Kellogg",
               "Pritzker Law", "FSM", "Other Depts (1)", "total"]
    words = doc[0].get_text("words")
    ranks = ("Professor", "Associate Professor", "Assistant Professor", "Instructor",
             "Senior Lecturer and Lecturer")
    totals = sorted(w[1] for w in words if w[4] == "TOTAL")
    check(len(totals) == 2, "Northwestern totals")
    panels = {}

    def cells(y):
        return sorted((w[2], number(w[4])) for w in words
                      if abs(w[1] - y) < 2 and re.fullmatch(r"[\d,]+", w[4]))

    for i, name in enumerate(("Tenure-line", "Instructional/Clinical/Research")):
        ys = sorted({round(w[1], 1) for w in words if w[0] < 170 and
                     (totals[i-1] if i else 0) + 2 < w[1] < totals[i] - 2
                     and w[4] in ("Professor", "Instructor", "Senior")})
        selected = ranks[:3] if not i else ranks
        reference = cells(totals[i])
        check(len(ys) == len(selected) and len(reference) == len(columns), name)
        rows = {}
        for rank, y in zip(selected, ys):
            label = " ".join(w[4] for w in sorted(words) if w[0] < 170 and abs(w[1] - y) < 2)
            check(label == rank, label)
            values = [None] * len(columns)
            for x, count in cells(y):
                hits = [j for j, (ref, _) in enumerate(reference) if abs(x - ref) < 12]
                check(len(hits) == 1 and values[hits[0]] is None, rank)
                values[hits[0]] = count
            rows[rank] = values
        panel = dict(pdf_page=1, columns=columns, rows=rows, total=[x[1] for x in reference])
        validate_table(panel, blanks=True)
        panels[name] = panel
    return panels


def princeton(doc):
    panels = {}
    check("October15th" in "".join(lines(doc, 1)), "Princeton date")
    classes = lines(doc, 2)
    check("2025-26" in classes[6], "Princeton year")

    def latest(line):
        tokens = re.findall(r"(?<!\S)[\d,]+(?!\S)", line)
        check(len(tokens) == 5, line)
        return number(tokens[4])

    for degree, indexes in (("AB", (7, 8, 10, 11)), ("BSE", (13, 14, 15, 16))):
        rows = {}
        for i, label in zip(indexes, ("FirstYear", "Sophomore", "Junior", "Senior")):
            check(label in classes[i], label)
            rows[label] = [latest(classes[i])]
        panels[degree+"_class"] = table(2, ["total"], rows, [latest(classes[indexes[-1]+1])])
    check(sum(t["total"][0] for t in panels.values()) == latest(classes[18])
          == latest(lines(doc, 1)[9]), "Undergraduate")

    # This page has a blank in an earlier year. Select the rightmost column
    # geometrically rather than counting the values after each label.
    words = doc[9].get_text("words")
    year, = [w[2] for w in words if w[4] == "2025-26"]
    values = sorted((w[1], number(w[4])) for w in words if abs(w[2]-year) < 2
                    and re.fullmatch(r"[\d,]+", w[4]))
    check(len(values) == 42, "Princeton majors")
    for degree, cells in (("AB", values[:34]), ("BSE", values[34:-1])):
        rows = {}
        for y, count in cells[:-1]:
            label = " ".join(w[4] for w in sorted(words) if 76 < w[0] < 155 and abs(w[1]-y) < 1)
            check(label and label not in rows, label)
            rows[label] = [count]
        panels[degree+"_major"] = table(10, ["total"], rows, [cells[-1][1]])
    check(sum(panels[d+"_major"]["total"][0] for d in ("AB", "BSE")) == values[-1][1],
          "Princeton majors")
    return panels


def vanderbilt(doc):
    panels = {}
    report = lines(doc, 1)
    degree = lines(doc, 3)
    check("Non-Duplicated" in degree[0] and "9/17/25" in degree[2], "Vanderbilt")
    totals = [line for line in report if " Undergraduate " in line]
    overall, = [line for line in report if line.startswith("Undergraduate ")]
    check(len(totals) == 4, "Vanderbilt schools")

    def summary(line):
        # Current-year men, women, total precede the prior-year comparison.
        m, f, n = [number(x) for x in line.split()[-5:-2]]
        check(m + f == n, line)
        return n

    for page, college in zip((12, 13, 14, 22), totals):
        heading = lines(doc, page)
        check(heading[0].replace("&", "and") == college.split(" Undergraduate ")[0], college)
        counts = numeric_rows(doc, page, 4, 9, 3)
        rows = {}
        for label, (m, f, n) in counts.items():
            check(m + f == n, label)
            rows[label] = [n]
        panels[heading[0]] = table(page, ["total"], rows, [summary(college)])
    summary_rows = {label: t["total"] for label, t in panels.items()}
    for label in ("Exchange/Overseas Program", "Transient Students", "DUS Students"):
        summary_rows[label] = [sum(summary(line) for line in report if label in line)]
    panels["summary"] = table(1, ["total"], summary_rows, [summary(overall)])
    check(number(degree[-2].split()[-7]) == summary(overall), "Vanderbilt unduplicated")
    return panels


# Additional pages supply the dates, labels and row/column checks described
# in DETAIL.md, not necessarily a separate panel in the numeric output.
SPECS = {
    ("columbia.edu", "enrollment"): (columbia, "census 2025-10-14", [1], 9833),
    ("columbia.edu", "staff"): (columbia_staff, "Fall 2025", [1, 2, 3, 4, 5, 6], 4881),
    ("northwestern.edu", "staff"): (northwestern, "Fall 2025", [1], [1469, 2925]),
    ("princeton.edu", "enrollment"): (princeton, "census 2025-10-15", [1, 2, 10], 5825),
    ("vanderbilt.edu", "enrollment"): (vanderbilt, "report 2025-09-17", [1, 3, 12, 13, 14, 22], 7366),
    ("wfu.edu", "enrollment"): (wake_forest, "report 2025-09-30", [1], 5595),
    ("wustl.edu", "enrollment"): (wash_u, "Fall 2025 week 10", [1, 6], 8164),
}


def metadata(key):
    school_id, subject = key
    _, basis, pages, _ = SPECS[key]
    row, = [r for r in read("discovery.json") if r["school_id"] == school_id]
    source = row[subject]
    return dict(school_id=school_id, subject=subject, term="Fall 2025", basis=basis,
                pages=pages, url=source["url"], checked_utc=row["checked_utc"], sha256=source["sha256"])


def extract(key, cache):
    import pymupdf
    meta = metadata(key)
    path = cache / (key[0].split(".")[0] + (".e.pdf" if key[1] == "enrollment" else ".f.pdf"))
    raw = fetch(path, meta["url"])
    check(sha256(raw).hexdigest() == meta["sha256"], path)
    if not path.exists():
        path.write_bytes(raw)
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        return dict(**meta, panels=SPECS[key][0](doc))


def reconcile(key, panels):
    parser, _, _, expected = SPECS[key]
    for t in panels.values():
        validate_table(t, blanks=parser == northwestern)
    if parser == columbia_staff:
        all_staff = panels["All faculty"]
        check(set(panels) == {"Tenured", "Tenure of title", "Tenure-track", "Nontenured",
                              "All faculty"}, "Columbia panels")
        for label, t in panels.items():
            med = label == "Tenure of title"
            units = {u for u in all_staff["rows"] if not med or u.startswith("MEDICAL CENTER")}
            check(t["columns"] == all_staff["columns"] and t["rows"].keys() == units
                  and len(t["rows"]) == (4 if med else 17), "Columbia units")
        for unit, counts in all_staff["rows"].items():
            parts = [t["rows"][unit] for name, t in panels.items() if name != "All faculty" and unit in t["rows"]]
            check([sum(c) for c in zip(*parts)] == counts, unit)
        check(all_staff["total"][-1] == expected, key)
        return {}
    if parser == northwestern:
        check([panels[name]["total"][-1] for name in
               ("Tenure-line", "Instructional/Clinical/Research")] == expected, key)
        return {}

    diffs = {}
    if parser == princeton:
        total = 0
        for degree, size in (("AB", 33), ("BSE", 6)):
            cls = panels[degree+"_class"]
            majors = panels[degree+"_major"]
            check(len(cls["rows"]) == 4 and len(majors["rows"]) == size, degree)
            upper = cls["rows"]["Junior"][0] + cls["rows"]["Senior"][0]
            diffs[degree+"_upper_class_minus_majors"] = upper - majors["total"][0]
            total += cls["total"][0]
    elif parser == vanderbilt:
        total = panels["summary"]["total"][0]
        for label, t in panels.items():
            if label != "summary":
                check(len(t["rows"]) == 5 and panels["summary"]["rows"][label] == t["total"], label)
        diffs["all_minus_four_class_tables"] = total - sum(
            t["total"][0] for label, t in panels.items() if label != "summary")
    else:
        source = panels["class" if parser == wake_forest else "school"]
        total = source["total"][-1]
        if parser == wash_u:
            check(source["total"] == panels["award"]["total"], "WashU schools and awards")
    check(total == expected, key)
    cds, = [r for r in read("cds.json") if r["school_id"] == key[0] and r["edition"] == "2025–26"]
    diffs["local_minus_cds_undergraduates"] = total - cds["undergraduates"]
    return diffs


def verify(rows):
    check(len(rows) == len(SPECS), "number of documents")
    for key, row in zip(SPECS, rows):
        check({k: v for k, v in row.items() if k not in ("panels", "differences")}
              == metadata(key), key)
        check(all(t["pdf_page"] in row["pages"] for t in row["panels"].values()), key)
        check(reconcile(key, row["panels"]) == row["differences"], key)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("check", "replay", "export"))
    cli.add_argument("--cache", default=Path("tmp/census/detail"), type=Path)
    args = cli.parse_args()
    if args.mode == "check":
        verify(read("detail.json"))
    else:
        args.cache.mkdir(parents=True, exist_ok=True)
        rows = []
        for key in SPECS:
            result = extract(key, args.cache)
            result["differences"] = reconcile(key, result["panels"])
            rows.append(result)
        verify(rows)
        if args.mode == "replay":
            check(rows == read("detail.json"), "published data")
        else:
            Path(__file__).with_name("detail.json").write_text(
                json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"OK: {len(SPECS)} school reports")


if __name__ == "__main__":
    main()
