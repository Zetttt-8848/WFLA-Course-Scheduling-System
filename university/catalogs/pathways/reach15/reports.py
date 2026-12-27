"""Publish selected facts, term examples and the complete source review."""
from __future__ import annotations

from ..reach14.reports import _csv, _link, _safe, remaining
from . import decisions, usc

TABLE = usc.ROOT / "evidence.md"
OPEN = usc.ROOT / "remaining.csv"
PLANS = usc.ROOT / "anchors.csv"
ACCESS = {"index": "Index only", "page_read": "Page read", "page_object": "Page verified"}
STATUS = {"index_only": "Index only", "unresolved": "Unresolved", "excluded": "Outside scope",
          "linked": "Linked"}


def anchors(facts):
    return _csv(("school_id", "program_id", "edition", "year", "semester_ordinal", "semester_units",
                 "illustrative_number", "listed_course_url", "source"),
                (("usc.edu", facts["program_id"], facts["edition"], t["year"], t["semester"], t["units"],
                  t["example_number"], t["course_url"], facts["source"]) for t in facts["terms"]))


def table(rows, facts):
    stats = decisions.summary(rows)
    missing = len(rows) - stats["credited_references"]
    lines = [
        "# Eight semesters in a USC design degree",
        "",
        f"USC lists its [Architecture and Inventive Technologies BS]({rows[usc.PID]['url']}) in its "
        "undergraduate directory. The [School of Architecture](https://arch.usc.edu/) links to the "
        f"[2026–27 program curriculum]({facts['source']}). The school’s standard example spans four years. "
        "Its semester totals match the published degree breakdown.",
        "",
        "![The standard plan allocates 34, 33, 36 and 25 units in years one through four.](semesters.svg)",
        "",
        "| Year | Semester 1 · units | Example number | Semester 2 · units | Example number | Year units |",
        "|---:|---:|---|---:|---|---:|"]
    for y in range(1, 5):
        first, second = [r for r in facts["terms"] if r["year"] == y]
        f = _link(first["example_number"], first["course_url"])
        s = _link(second["example_number"], second["course_url"])
        lines.append(f"| {y} | {first['units']} | {f} | {second['units']} | {s} | "
                     f"**{first['units'] + second['units']}** |")
    lines.extend([
        "",
        f"**{facts['degree_units']} units** include {facts['core_and_major_electives']} in core subjects "
        f"and major electives, {facts['general_education']} in general education and "
        f"{facts['free_electives']} in free electives. The school’s minimum of "
        f"{facts['school_elective_minimum']} architecture elective units falls within the degree total. "
        f"The optional {facts['optional_units']}-unit track is outside this table.",
        "",
        "Each link follows one course number printed in the school sample. The unit counts cover complete "
        "semesters. The page uses semester numbers, so the table preserves those labels. It assigns no "
        "calendar seasons or times. The USC Catalogue takes precedence over the school page.",
        "",
        "The directory’s [prior comparison rules](../reach14/README.md) count samples only with named "
        "academic seasons. This school example changes the program-link and named-course counts only. "
        "All eight semesters remain available as a separate observation. "
        "[Compare three USC plans](college.md) to see two semesters where the listed units differ from the heading.",
        "",
        f"The heading was edited on {facts['heading_edited']}. The plan and requirements blocks each show "
        f"{facts['sample_edited']}. The academic year comes from the explicit heading. Edit dates alone "
        "cannot establish the applicable year or whether each course will run.",
        "",
        "## Ten previously unlinked directory entries",
        "",
        f"Reviewed on {facts['checked']}. The new USC evidence leaves **{missing} entries without a direct "
        "curriculum link**. A university search result alone earns no credit. A link identifies the "
        "candidate reviewed, including mismatches and documents that may no longer resolve.",
        "",
        "| Directory entry | Candidate source | Result | What the evidence establishes |",
        "|---|---|---|---|"])
    for item in rows.values():
        check = item["review"]
        home = _link(item["name"], item["url"])
        checked = _link(ACCESS[check["access"]], check["url"])
        lines.append(f"| {_safe(item['school_id'])} · {home} | {checked} · {_safe(check['section'])} "
                     f"| {STATUS[item['status']]} | {_safe(check['note'])} |")
    lines.extend([
        "", "Only the USC program page contributes new evidence to the directory totals. "
        "The linked course URLs are examples from that page. Their availability was not tested separately.",
        "",
        "The evidence describes a sample sequence. No school-wide requests, seats, staff availability, room "
        "assignments, student outcomes or feasibility rates can be recovered from it.",
        "",
        "[Method](README.md) · [Term examples](anchors.csv) · [Open items](remaining.csv) · "
        "[All 41 institutions](coverage.json) · [Earlier review](../reach14/evidence.md)"])
    return "\n".join(lines) + "\n"
