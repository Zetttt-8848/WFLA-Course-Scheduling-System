"""Tufts institutional fact book: attendance margins and undergraduate class table, with blanks."""

from __future__ import annotations

from collections import Counter
import re

from ..common import check, digest, get, read as common_read, source_record
from .audit import cli, progress, read

FILE = "tufts_program.json"
URL = "https://provost.tufts.edu/institutionalresearch/wp-content/uploads/sites/5/Fact-Book-Enrollment.pdf"
TERM = "Fall 2024"
BA, BFA, DUAL, ENG, OTHER = ("Arts & Sciences (BA/BS)", "SMFA at Tufts (BFA)",
                              "Dual Degree (BFA+BA/BS)", "Engineering", "Other- Undergraduate")
DEGREE = (BA, BFA, DUAL, ENG)
LEVELS = ("First-year", "Continuing First-year", "Sophomore", "Junior", "Senior", "5th Year")
NON, EXCHANGE, PRE, CERT, POST = (
    "Non-degree-seeking Undergraduates", "Undergraduate exchange students",
    "Postbaccalaureate Premedical Certificate Students", "MyTERN Certificate Students",
    "SMFA at Tufts postbaccalaureate certificate students")
BLOCKS = {BA: LEVELS, BFA: LEVELS[:5], DUAL: LEVELS, ENG: (LEVELS[0], *LEVELS[2:]),
          OTHER: (NON, EXCHANGE, PRE, CERT, POST)}
COLUMNS = ["campus_full_time", "campus_part_time", "campus_transfer",
           "sponsored_off_campus_full_time", "sponsored_off_campus_part_time", "total"]
CATEGORIES = ("All", "Full-Time", "Part-Time")
HISTORY = (BA, BFA, DUAL, "Arts & Sciences subtotal", ENG, "Engineering subtotal", "Bachelor's-seeking", "University")
YEARS = tuple(range(2019, 2025))


def _integer(token):
    check(re.fullmatch(r"\d{1,3}(?:,\d{3})*", token), "Printed count")
    return int(token.replace(",", ""))


def _six(words, line):
    values = sorted((x, value) for x, y, _, _, value, *_ in words if 283 < x < 565 and abs(y-line) < 1.2)
    check(len(values) == 6 and all(abs(x-301-48.8*j) < 13 for j, (x, _) in enumerate(values)), "Year columns")
    return [_integer(v) for _, v in values]


def _history(doc):
    result = {}
    for i, group in enumerate(CATEGORIES):
        p, q = doc[2*i], doc[2*i+1]
        s = " ".join(p.get_text().split())
        check("Updated through Fall 2024 Historical Enrollment Full or Part-time? "+group in s and
              " ".join(f"Fall {y}" for y in YEARS) in s and
              "Arts & Sciences (BA/BS) SMFA at Tufts (BFA) Dual Degree (BFA+BA/BS) Total Engineering Engineering Total Total" in s,
              "Historical attendance panel")
        origin, step = ((166.2, 17.4) if i == 0 else (166.9, 19.05))
        grid = {k: _six(p.get_text("words"), origin+step*j) for j, k in enumerate(HISTORY[:-1])}
        words = q.get_text("words")
        location, = [y for x, y, _, _, value, *_ in words if value == "Grand" and x < 70]
        grid["University"] = _six(words, location)
        result[group] = grid
    return result


def _grid(p):
    check(tuple(p.rect) == (0, 0, 612, 792), "Class table coordinates")
    s = " ".join(p.get_text().split()).replace("*", "")
    check("Undergraduate Enrollment by Class Academic Term Fall 2024 School All Campus-based programs "
          "Full-Time Part-Time Transfer Programs based off campus Full-Time Part-Time Grand Total" in s,
          "Tufts registration columns")
    labels = []
    for u, v in BLOCKS.items():
        check(u in s, "Missing program "+u)
        labels.extend((u, k) for k in (*v, "Total"))
    labels.append(("Grand", "Total"))
    rows = {k: {} for k in BLOCKS}
    cells, printed = [[None]*6 for _ in labels], [[] for _ in labels]
    for x, y, _, _, token, *_ in p.get_text("words"):
        if not 164 < y < 740:
            continue
        i = round((y-171.7)/17.55)
        check(0 <= i < len(labels), "Row number")
        if x < 262:
            if x >= 154 or i == len(labels)-1:
                printed[i].append(token.rstrip("*"))
            continue
        check(abs(y - 171.7 - i*17.55) < 0.85, "Printed row alignment")
        j = next((j for j, (a, b) in enumerate(
            [(276, 305), (318, 348), (365, 392), (404, 432), (444, 477), (496, 519)]) if a <= x <= b), None)
        check(j is not None and cells[i][j] is None, "Unknown or duplicated column")
        cells[i][j] = _integer(token)
    for (unit, label), names, values in zip(labels, printed, cells):
        check(" ".join(names) == (label if unit != "Grand" else "Grand Total"), "Program or class shifted")
        if unit != "Grand":
            rows[unit][label] = values
    return rows, cells[-1]


def collect():
    import pymupdf
    raw = get(URL)
    check(raw.startswith(b"%PDF-"), "Expected OIR fact book")
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        check(len(doc) == 26, "Updated book")
        history = _history(doc)
        classes, grand = _grid(doc[6])
        s = " ".join(doc[7].get_text().split())
        for piece in ("Includes only Tufts-sponsored off-campus programs", "does not include students enrolled in "
                      "non-Tufts study abroad programs", "remain in first-year class",
                      "Postbaccalaureate Premedical Certificate Students", "In Federal IPEDS reporting, "
                      "they are considered graduate students", "certificate is a 4-course undergraduate-level program"):
            check(piece.lower() in s.lower(), "Tufts scope notes")
    f = {"pdf_pages": list(range(1, 9)), "history_years": list(YEARS), "history": history,
         "columns": COLUMNS, "classes": classes, "grand_total": grand,
         "scope": {"sponsored_off_campus_only": True, "premed_ipeds_level": "graduate",
                   "smfa_postbac_ipeds_level": None, "mytern_program_course_count": 4}}
    return {"school_id": "tufts.edu", "term": TERM, "facts": f, "sources": {"factbook": source_record(URL, raw, f)}}


def _sum(values):
    visible = [n for n in values if n is not None]
    return sum(visible) if visible else None


def _add(rows):
    return [_sum(values) for values in zip(*rows)]


def _ipeds():
    h = next(x for x in common_read("../institutions.json") if x["school_id"] == "tufts.edu")
    check(h["enrollment_year"] == 2024 and h["unitid"] == 168148, "IPEDS period and unit")
    return h


def _transfer(f):
    out = {}
    h = f["history"]
    for unit in DEGREE:
        grid = f["classes"][unit]
        ft, pt, n, off_ft, off_pt, total = grid["Total"]
        check(total == h["All"][unit][-1] and n is not None, "Degree margin")
        residual_ft = h["Full-Time"][unit][-1] - (ft or 0) - (off_ft or 0)
        residual_pt = h["Part-Time"][unit][-1] - (pt or 0) - (off_pt or 0)
        check(min(residual_ft, residual_pt) >= 0 and residual_pt + residual_ft == n, "Conditional transfer margin")
        intervals = {}
        for cls in BLOCKS[unit]:
            t = grid[cls][2]
            if t is None:
                continue
            intervals[cls] = {"transfer": t,
                              "part_time": [max(0, residual_pt-(n-t)), min(t, residual_pt)]}
        out[unit] = {"transfer": n, "conditional_ft": residual_ft, "conditional_pt": residual_pt,
                     "part_time_by_standing": intervals}
    return out


def _validate_history(h):
    check(set(h) == set(CATEGORIES), "Panels")
    for panel in h.values():
        check(set(panel) == set(HISTORY) and all(len(row) == len(YEARS) and all(
            type(n) is int and n >= 0 for n in row) for row in panel.values()), "Historical report")
        for j in range(len(YEARS)):
            check(sum(panel[u][j] for u in DEGREE[:3]) == panel["Arts & Sciences subtotal"][j]
                  and panel[ENG][j] == panel["Engineering subtotal"][j]
                  and sum(panel[u][j] for u in DEGREE) == panel["Bachelor's-seeking"][j], "Bachelors totals")
    for u in HISTORY:
        check(_add([h["Full-Time"][u], h["Part-Time"][u]]) == h["All"][u], "FT+PT")
    ih = _ipeds()
    check([h[k]["University"][-1] for k in CATEGORIES] ==
          [ih["students_total"], ih["students_full_time"], ih["students_part_time"]], "University totals")


def validate(d):
    f, s = d["facts"], d["sources"]["factbook"]
    check(d["school_id"] == "tufts.edu" and d["term"] == TERM and s["url"] == URL and
          s["selected_sha256"] == digest(f) and f["pdf_pages"] == list(range(1, 9)), "Fact book")
    check(f["columns"] == COLUMNS and f["history_years"] == list(YEARS) and
          f["scope"]["smfa_postbac_ipeds_level"] is None and f["scope"]["premed_ipeds_level"] == "graduate"
          and f["scope"]["sponsored_off_campus_only"] is True, "Scope")
    grid = f["classes"]
    check(set(grid) == set(BLOCKS), "Class table")
    for u, labels in BLOCKS.items():
        block = grid[u]
        check(set(block) == {*labels, "Total"}, u)
        for v in block.values():
            check(len(v) == 6 and type(v[-1]) is int and all(n is None or type(n) is int and n >= 0 for n in v)
                  and _sum(v[:-1]) == v[-1], "Row count")
        check(_add([block[label] for label in labels]) == block["Total"], "Column totals")
    check(_add([g["Total"] for g in grid.values()]) == f["grand_total"] == [6686, 162, 124, 146, 38, 7156],
          "Grand total")
    _validate_history(f["history"])
    conditional = _transfer(f)
    check(sum(g["conditional_pt"] for g in conditional.values()) == 8, "Transfer attendance")
    ipeds = _ipeds()
    cls = Counter()
    for u in DEGREE:
        for label in BLOCKS[u]:
            cls[label] += grid[u][label][-1]
    delta = f["grand_total"][-1] - ipeds["undergraduates"]
    check(delta == 30 and delta-grid[OTHER][PRE][-1] == 7, "Federal and local boundaries")
    return [{"term": f"Fall {year}", "bachelor_programs": len(DEGREE),
             "bachelors_seeking": f["history"]["All"]["Bachelor's-seeking"][j],
             "bachelors_seeking_ft": f["history"]["Full-Time"]["Bachelor's-seeking"][j],
             **({"local_ug_table": f["grand_total"][-1], "other_no_standing": grid[OTHER]["Total"][-1],
                 "continuing_first_year": cls[LEVELS[1]], "fifth_year": cls[LEVELS[-1]],
                 "transfer_column": f["grand_total"][2], "minus_ipeds_ug": delta,
                 "unresolved_after_premed": delta-grid[OTHER][PRE][-1]} if year == 2024 else {})}
            for j, year in enumerate(YEARS)]


def _load():
    d = read(FILE)
    validate(d)
    return d["facts"]


def rows(include_blank=False):
    """Non-total cells as (program_or_other_category, standing_or_None, column, n_or_None)."""
    grid = _load()["classes"]
    out = []
    for u, labels in BLOCKS.items():
        for label in labels:
            for col, n in zip(COLUMNS[:-1], grid[u][label][:-1]):
                if n is not None or include_blank:
                    pair = (u, label) if u != OTHER else (label, None)
                    out.append((*pair, col, n))
    return out


def transfer_bounds():
    """Conditional if both panels use the same program populations and attendance basis."""
    return _transfer(_load())


def possible_transfer_splits(program):
    """Enumerate conditional aggregate (standing, FT, PT) possibilities, never individuals."""
    check(program in DEGREE, "Bachelors program required")
    conditions = transfer_bounds()[program]
    block = list(conditions["part_time_by_standing"].items())

    def visit(i, remaining_pt, counts):
        if i == len(block):
            if remaining_pt == 0:
                yield tuple(counts)
            return
        label, counts_here = block[i]
        n = counts_here["transfer"]
        other = sum(b["transfer"] for _, b in block[i+1:])
        for pt in range(max(0, remaining_pt-other), min(n, remaining_pt)+1):
            yield from visit(i+1, remaining_pt-pt, counts + [(label, n-pt, pt)])

    yield from visit(0, conditions["conditional_pt"], [])


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "tufts_program_standing_offcampus", FILE,
                        "bachelor_program_and_ug_table_differ_no_grade_imputation_or_course_edges")


if __name__ == "__main__":
    cli(FILE, validate, collect)
