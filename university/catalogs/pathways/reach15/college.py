"""Official program links and year-by-year arithmetic for all three school pages."""
from __future__ import annotations

from ..reach14.reports import _csv, _link
from . import ordinal, usc


def csv(rows):
    def entries():
        for p in rows:
            for t in p["terms"]:
                a = ordinal.classify(t)
                yield (p["program_id"], p["degree"], p["edition"], t["year"], t["semester"], t["units"],
                       a["minimum"], a["maximum"], a["check"], a["item_count"], t["alternatives"],
                       t["footnotes"], p["source"])
    return _csv(("program_id", "degree", "edition", "year", "semester_ordinal", "printed_units", "listed_minimum",
                 "listed_maximum", "check", "unit_lines", "choice_lines", "note_lines", "source"), entries())


def amount(a):
    return str(a["minimum"]) if a["minimum"] == a["maximum"] else f"{a['minimum']}–{a['maximum']}"


def arithmetic(term):
    parts = []
    for lo, hi, count in term["unit_groups"]:
        value = str(lo) if lo == hi else f"({lo}–{hi})"
        parts.extend([value] * count)
    return " + ".join(reversed(parts))


def table(rows):
    summary = ordinal.summary(rows)
    counts = summary["status"]
    lines = [
        "# How closely do the course lines match each semester total?",
        "",
        "Three 2026–27 plans from the [USC School of Architecture](https://arch.usc.edu/) show how a "
        "degree total can hide a question in one semester. The study compares the number above each "
        "semester with the units on the lines below it.",
        "",
        f"Of **{summary['semesters']} semesters**, {counts['equal']} balance exactly. One heading lies within "
        "an elective range. Two headings exceed the listed units by one. Both differences remain open. "
        "A missing condition or a publication issue could explain them.",
        "",
        "| School plan | Years | Printed units | Sum of visible line amounts | Unresolved semesters |",
        "|---|---:|---:|---:|---:|"]
    for p in rows:
        totals = [ordinal.classify(t) for t in p["terms"]]
        annual = {key: sum(r[key] for r in totals) for key in ("minimum", "maximum")}
        unresolved = sum(r["check"] == "unexplained" for r in totals)
        lines.append(f"| {_link(p['title'], p['source'])} | {len(totals)//2} | "
                     f"{p['degree_units']} | {amount(annual)} | {unresolved} |")
    lines.extend([
        "",
        "The five-year Bachelor of Architecture and the four-year Architectural Studies BS share the same "
        "printed unit totals for the first eight semesters. Their individual courses and advancement rules "
        "can differ. An apparent match at the degree level cannot resolve a semester discrepancy.",
        "",
        "## Where the counts diverge",
        "",
        "| Degree | Year | Semester | Printed | Unit arithmetic | Listed | Check |",
        "|---|---:|---:|---:|---|---:|---|"])
    for p in rows:
        for t in p["terms"]:
            a = ordinal.classify(t)
            if a["check"] != "equal":
                label = "In range" if a["check"] == "within_range" else "Unexplained"
                lines.append(f"| {p['degree']} | {t['year']} | {t['semester']} | {t['units']} | "
                             f"{arithmetic(t)} | {amount(a)} | **{label}** |")
    lines.extend([
        "",
        "The range preserves both elective intervals. A value inside their combined bounds does not "
        "establish which courses can be combined. No units were reassigned to make a heading match.",
        "",
        "## All printed semester totals",
        "",
        "Numbers in parentheses show the summed line amounts when they differ from the heading or vary. "
        "A dash indicates a year beyond the published plan.",
        "",
        "| Year | Semester | BArch | Architectural Studies BS | Architecture + Inventive Technologies BS |",
        "|---:|---:|---:|---:|---:|"])
    keyed = {p["degree"]: p for p in rows}
    for pos in range(max(len(p["terms"]) for p in rows)):
        cells = []
        for name in ("BArch", "BSAS", "BSA+IT"):
            terms = keyed[name]["terms"]
            if pos >= len(terms):
                cells.append("—")
                continue
            a = ordinal.classify(terms[pos])
            suffix = "" if a["check"] == "equal" else f" ({amount(a)})"
            cells.append(f"{a['printed']}{suffix}")
        lines.append(f"| {pos//2 + 1} | {pos%2 + 1} | " + " | ".join(cells) + " |")
    lines.extend([
        "", "## Reading the evidence", "",
        f"The checks use {summary['unit_lines']} unit-bearing lines. On the two plans with an explicit "
        "alternative, a four-unit choice counts once. Standalone footnotes on substitutions do not add units "
        "to the standard path. Elective blocks may cover multiple courses. Neither the line count nor the "
        "printed load measures time, difficulty or student demand.",
        "",
        "These program pages label semesters by order. [The directory comparison](README.md) requires "
        "named seasons for its sample-plan counts. All three observed schedules stay separate from those "
        "counts. The two adjacent degrees already had historical links. Only the "
        f"[Architecture and Inventive Technologies BS]({usc.URL}) adds a new directory ID with evidence.",
        "",
        "The public school page is an advising example. Consult the USC Catalogue for the rules governing "
        "a particular student. This check does not certify actual course availability or campus timetables.",
        "",
        "[All 26 rows](ordinal_semesters.csv) · [Grouped numerical observations](school_loads.json) · "
        "[Source reader](ordinal.py) · [Eight course examples](evidence.md)"])
    return "\n".join(lines) + "\n"
