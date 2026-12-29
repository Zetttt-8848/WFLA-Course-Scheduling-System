"""An offline, human-readable summary generated from the four aggregate snapshots."""
from __future__ import annotations

import argparse

from ..relocations.review import require
from .archive import load
from .source import HERE, PAGES

DOC = HERE / "README.md"


def fmt(x):
    return "—" if x is None else f"{x:,}" if type(x) is int else str(x)


def table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|---|" + "---:|"*(len(headers)-1)]
    for row in rows:
        require(len(row) == len(headers), "Inconsistent column count")
        out.append("| " + " | ".join(map(fmt, row)) + " |")
    return "\n".join(out)


def report():
    body = load()
    dates = body["archive"]
    feb14, feb21, feb28, may = dates
    final = may["total"]
    link = may["links"]["undergraduate"]
    hits = link["declared_flags"]
    comp = body["changes"][-1]
    example = body["reservations"]
    model = example["model"]
    keep = lambda v: sum(row["ug"] > 0 for row in v)
    tag = lambda f: "[" + f["date"] + "](" + f["directory"] + ")"
    overall = table(["Archive", "All codes", "Lower", "Upper", "Recreation", "Other numbers",
                     "UG codes", "UG Enr", "UG Req", "Req below Enr"],
                    [[tag(obs), *(obs["total"][k] for k in
                      ("codes", "lower", "upper", "recreation", "other", "ug", "own", "requests", "below"))]
                     for obs in dates])
    stages = table(["Archive", "OPEN", "FULL", "Waitl", "NewOnly", "WL numeric", "WL off", "WL n/a",
                    "Sum of numeric WL", "Sum of Nor"],
                   [[tag(obs), *(obs["total"][k] for k in
                     ("open", "full", "waiting", "new_only", "queue_visible", "queue_off",
                      "queue_na", "wl_sum", "nor_sum"))] for obs in dates])
    units = table(["Directory unit", "Pages", "All codes", "Lower", "Upper", "Zero units", "Enr", "Req",
                   "Req below Enr", "TBA"],
                  [[name, sum(p.unit == name for p in PAGES),
                    *(r[k] for k in ("codes", "lower", "upper", "zero_units", "own", "requests", "below", "tba_any"))]
                   for name, r in may["by_unit"].items()])
    pairs = table(["Interval", "Matching", "Earlier only", "Later only", "Changed identity",
                   "Time or place", "Max", "Rstr", "Req down", "Enr down"],
                  [[a["date"][5:]+" to "+b["date"][5:], *(change[k] for k in
                    ("stable", "earlier_only", "later_only", "reassigned", "clock_or_room", "cap",
                     "restrictions", "requests_down", "own_down"))]
                   for a, b, change in zip(dates[:-1], dates[1:], body["changes"], strict=True)])
    alias = []
    for obs in dates:
        c = obs["links"]["undergraduate"]
        f = c["declared_flags"]
        alias.append([tag(obs), obs["total"]["shared"], c["ug_incoming_only"], c["closed"],
                      c["across_units"], f.get("absent", 0), f.get("peer_mismatch", 0),
                      f.get("different_cap", 0), f.get("enrollment_residual", 0)])
    peers = table(["Archive", "With note", "Named only", "Closed groups", "Cross-unit",
                   "Missing peer", "One-way", "Different Max", "Enr mismatch"], alias)
    src = body["sources"]
    return f"""# UC Irvine · How much does the schedule reveal?

**{sum(d['total']['codes'] for d in dates):,} printed class records across four dates in one quarter.** On May 2, {final['below']:,} of {final['ug']:,} undergraduate-numbered academic codes showed fewer registration requests than section enrollments. Repeated capacity values can count the same places more than once.

The data cannot identify everyone who tried to enroll. No complete student schedules, teaching authorizations, violations or campus-wide 95% results can be inferred. The public release contains aggregate tables and source references only.

[All four indexes]({src['master']}) · [Field guide]({src['glossary']}) · [Calendar]({src['calendar']}) · [2013–14 catalogue, PDF p. 14]({src['numbering']}) · [Aggregate data](snapshots.json) · [Dictionary and replay](METHOD.md)

[Download the filterable workbook](irvine.xlsx) · [How to use its ten sheets](METHOD.md#filtering-the-workbook)

## One quarter, four observations

{overall}

The denominator is the count of printed codes in each dated directory. The {len(PAGES)} page entries include a zero-count page in May. There are {len({p.abbreviation for p in PAGES})} distinct subject abbreviations. CSE and Psych each occur under two units. Each observation covers the same {len(may['by_unit'])} directory headings. In May, {keep(may['by_page'])} pages in {keep(may['by_unit'].values())} headings have undergraduate-numbered academic codes. These counts cannot identify individuals or unique majors.

The catalogue distinguishes 1–99 and 100–199 from numbers at or above 200. [Campus Recreation]({may['directory']}CampRec_85.html) describes its activities as noncredit. These are separated even though their numbers are small. We kept {final['zero_units']:,} zero-unit academic components in the undergraduate scope, including {final['zero_lab_or_disc']:,} labs or discussions. Component links and student standing cannot be inferred from course numbers.

{stages}

The calendar's enrollment windows start February 24. On February 21 the [Biological Sciences page]({feb21['directory']}Bio_Sci_55.html) already shows 214 undergraduate-coded registrations across lecture and other components. [African American Studies]({feb21['directory']}AfAm_60.html) and [Mathematics]({feb21['directory']}Math_62.html) show three additional requests between them. These columns do not tell us why. The first snapshot's zeros do not establish an absence of interested students.

By February 28, 331 codes have a positive numeric waiting list. The [archived column note]({feb28['directory']}CBEMS_77.html) explains the off marker. Four such cells stay outside the numeric sum. Instruction began on March 31 and waitlists deactivated on April 11. All May waitlist entries are unavailable and the Nor column is absent. A dash represents missing evidence. No waitlist total counts distinct people.

## When the same class appears more than once

{peers}

A closed group has a complete reciprocal set of printed same-class notices. On February 14 two [Women's Studies]({feb14['directory']}Womn_St_60.html) discussion entries identify [History]({feb14['directory']}History_60.html) codes without a notice pointing back. In May six [Chicano and Latino Studies]({may['directory']}Chc_Lat_65.html) discussions name [Anthropology]({may['directory']}Anthro_65.html) peers absent from the printed directory. All printed codes remain in the totals. No missing code is supplied.

In May {link['aligned_max']} of {link['closed']} closed undergraduate groups have agreeing maxima. Summing those values at each code gives **{link['aligned_repeated_sum']:,}**. Counting each common maximum once gives **{link['aligned_once_sum']:,}**. Neither quantity establishes usable seats. {hits['different_cap']} groups disagree on Max, {hits['different_status']} on status, {hits['different_place']} on place and {hits['different_clock']} on time. {hits['enrollment_residual']} groups have combined enrollment fields inconsistent with the sum of the individual codes. Flags can overlap. The [earlier CSE analysis](../request_supply/IRVINE.md) is contained here and its complete selected digest matches on every date.

## The same code, different conditions

{pairs}

Matching requires the page, course number, five-digit code, component type, section and units to agree. A matched key can still conceal a change in topic, instructor or rules. Among the {comp['stable']:,} matching late-February and May entries, {comp['clock']} changed their time text and {comp['room']} changed their place text. {comp['clock_or_room']} changed one or both. Changes can include publication of a previously unknown field. These are paired class records. There is no student-level link.

The [February 28 University Studies page]({feb28['directory']}Uni_Stu_08.html) has all 12 positive new-student holds in the undergraduate subset. Each seminar lists 20 places with ten reserved, for 240 printed places and 84 enrollments. Three sections admit new students only. The total difference of 156 cannot be offered to continuing students.

Under a simplified rule where new students already registered can fill that minimum, the number of additional continuing students supported by the printed quantities ranges from **{model['continuing_min']} to {model['continuing_max']}**. This assumes no other constraint and honors NewOnly. It is a sensitivity result. No operational seats are issued. The [May 2 page]({may['directory']}Uni_Stu_08.html) shows the same keys, times and places with 196 enrollments, 120 printed places and 11 sections above the printed maximum. The cause of the change is unknown. We preserve both records.

## May 2 · by directory unit

{units}

The first two numeric columns cover all listings. Lower and upper count academic codes. Remaining measures refer to those two divisions. TBA means a time or place field contains that marker. The {final['tba_any']:,} such entries remain unresolved. OPEN is a display status. At least one restriction code appears on {final['marked']:,} entries, with {final['grades']:,} carrying a class-standing code and {final['major']:,} a major or school-major code. Restrictions can overlap. They describe conditions, without showing which students satisfy them.

[Replay and limitations](METHOD.md) · [Campus request records](../request_supply/) · [Admissions overview](../../../showcase/)
"""


def check(write=False):
    text = report()
    if write:
        DOC.write_text(text, encoding="utf8", newline="\n")
    require(DOC.read_text("utf8") == text, "Archive report differs from the checked data")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true")
    check(parser.parse_args().build)
