"""Render a claim-limited table from the public archive summary."""
from __future__ import annotations

import argparse

from . import irvine as m

DOC = m.HERE / "IRVINE.md"


def fmt(v):
    return "n/a" if v is None else f"{v:,}"


def report(data):
    m.validate(data)
    snapshots = data["observations"]
    last = snapshots[-1]
    final = last["overall"]
    n = sum(s["overall"]["codes"] for s in snapshots)
    scanned = sum(p["scanned"] for s in snapshots for p in s["pages"].values())
    lines = [
        "# UC Irvine · When requests fall below enrollment", "",
        f"On May 2, 2014, **{final['below']} of {final['codes']} listed class codes** connected to CSE "
        "showed fewer requests than enrollments for the code itself. Subtracting registrations from requests "
        "would give a negative count for each of those codes. It cannot recover the number of rejected students.", "",
        "These are section counts for one subject across two schools and their cross-listed partners. "
        "There are no individual applications, linked degree requirements or verified teaching permissions. "
        "The Spring 2014 records do not identify a university-wide completion rate.", "",
        f"[Official quarterly index]({m.MASTER}) · [Column guide]({m.GLOSSARY}) · "
        f"[2013–14 calendar]({m.CALENDAR}) · [Aggregate records](irvine.json)", "",
        "## Same quarter, different stages", "",
        "The first two archive dates preceded the February 24 opening of the listed enrollment windows. "
        "Their zero request counts cannot establish zero demand. On February 28, enrollment by window was in "
        "progress. Instruction began March 31. The calendar lists April 11 for waitlist deactivation and "
        "ordinary drops without dean approval, April 18 for additions and May 9 for later approved drops "
        "without a W. The final snapshot was in week five. Every selected WL cell then reads n/a. "
        "There is no observation of a zero-length queue in that snapshot.", "",
        "| Archive | Codes | Same-class groups | Section Enr | Req | Req below section Enr | WL numeric | WL n/a |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for s in snapshots:
        v = s["overall"]
        lines.append(f"| [{s['date']}]({s['directory']}) | " + " | ".join(fmt(v[k]) for k in
                     ("codes", "classes", "section_enrollments", "request_entries", "below",
                      "queue_numeric", "queue_unavailable")) + " |")
    lines += [
        "", "The registrar defines Max as the department's capacity and Enr as a registration count. "
        "For a cross-listed row, the first Enr value belongs to that code and the second to the combined class. "
        "WL is the current waiting list. Req counts registration requests. The guide does not identify the "
        "counting window, repeated attempts or the treatment of administrative changes. It is the current guide, "
        "and the archived pages also mark the two enrollment totals separately. Registration changes, request "
        "definitions or snapshots taken at different times could affect comparisons. These files cannot "
        "distinguish the causes.", "",
        "For example, the [May 2 Engineering page](" + last["pages"]["CSE_77"]["url"] + ") "
        "lists discussion code 16001 with 8 local and 45 combined registrations but only 6 requests. "
        "Comparing 6 to the smaller 8 still gives a negative difference.", "",
        "## One shared component, several labels", "",
        "Each group requires exact reciprocal same-as listings. Component types and the two CSE course numbers "
        "must match. A lecture, lab and discussion remain separate even if part of one request. Identical "
        "caps can be counted once for a comparison. If the printed maxima disagree, the group stays in "
        "the conflict column and contributes no inferred capacity.", "",
        "| Archive | Sum of printed Max | One Max per agreeing group | Groups agreeing | Cap conflicts | Combined totals disagree | Local sum differs from at least one combined total |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for s in snapshots:
        v = s["overall"]
        lines.append("| "+s["date"]+" | "+" | ".join(fmt(v[k]) for k in
                     ("printed_max_sum", "agreed_max_sum", "agreed_max_groups", "max_conflicts",
                      "combined_conflicts", "enrollment_sum_conflicts"))+" |")
    lines += [
        "", "Three examples show why preserving disagreements matters.", "",
        "- On February 21 and 28, one lab displayed 33 places under CSE codes 16652 and 36372, "
        "and 37 under CompSci 34462. No estimate resolves this difference.",
        "- On February 28, 112 codes printed numeric WL values. Their sum was 92. Repeated labels for the same "
        "class are ambiguous. All 36 groups with a numeric WL agreed internally and counting each value once "
        "gives 30. Neither sum identifies distinct people or even proves which codes share one waiting list.",
        "- On May 2, codes 16300, 36050 and 36540 showed 14, 3 and 190 local registrations. Their sum is 207, "
        "while each combined figure was 208. In four other groups the common combined figure exceeded the "
        "common printed cap. No conclusion follows about permission to over-enroll, an allocation violation "
        "or additional supply.", "",
        "## May 2 by CSE course", "",
        "The table includes non-CSE labels for the same components. All component maxima agreed at this date. "
        "Maxima are counts of component places and confer no authority to use them. "
        "Repeated registration in multiple required components is possible.", "",
        "| CSE | Components | Codes | Max once | Section Enr | Req | Req below Enr | Inconsistent group totals | Combined above Max |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for course in m.COURSES:
        v = last["by_course"][course]
        lines.append("| "+course+" | "+" | ".join(fmt(v[k]) for k in
                     ("classes", "codes", "agreed_max_sum", "section_enrollments", "request_entries",
                      "below", "enrollment_sum_conflicts", "common_combined_over_common_max"))+" |")
    lines += [
        "", "## Source reconciliation", "",
        f"Checked on {m.DAY}. We chose the latest quarter listed in the public archive and followed CSE "
        "because its two departmental listings allow a direct test of repeated counts. We used all four "
        "available dates. All 13 CSE course numbers fall in the 1–199 band in the "
        f"[current course-numbering guide]({m.NUMBERING}). The 2013–14 catalogue definition was not "
        "independently recovered. Course numbering cannot establish anyone's level, major or year. "
        "The class search excludes cancellations.", "",
        f"Each quarterly directory has 124 displayed entries. We checked {scanned:,} class rows across "
        f"the linked pages below against those entries and retained {n} code observations across dates. "
        "Cells below show selected rows over all rows scanned. These are repeated observations and must "
        "never be added as unique classes or people. Both CSE directories were retained in full. The "
        "additional pages contribute only explicitly linked labels. The EECS and Engineering CSE labels "
        "appear under the Henry Samueli School of Engineering. The other CSE list, CompSci, I&C Sci and "
        "In4matx appear under the Donald Bren School of Information and Computer Sciences.", "",
        "| Directory date | CSE Engineering | CSE ICS | EECS | CompSci | I&C Sci | In4matx |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for snap in snapshots:
        out = []
        for name in m.OFFSETS:
            p = snap["pages"][name]
            out.append(f"[{p['selected']}/{p['scanned']}]({p['url']})")
        lines.append("| "+snap["date"]+" | "+" | ".join(out)+" |")
    lines += [
        "", "## Reproduction", "",
        "Two passes through the official page text agreed on all four fingerprints. The first parsed "
        "the directory and code rows, including split lines. The second located the numeric columns, followed "
        "the observed CSE code set across departments and recomputed every selected group. Both passes "
        "used the same published pages. No individual student records were available. The archive contains "
        "only derived totals, source links and fingerprints.", "",
        "~~~sh", "python -m university.provenance.request_supply.irvine_report",
        "python -m pytest -q university/provenance/request_supply/test_irvine.py", "~~~", "",
        "An optional source check reads just the four indexes and 24 dated pages. The search reader could "
        "open their full text. Direct HTTPS from the development machine failed during the TLS handshake, "
        "so live HTML collection was not verified end to end. The text comparison passed. Source replay "
        "fails on a changed count or fingerprint.", "",
        "~~~sh", "python -m university.provenance.request_supply.irvine_websoc --fetch",
        "python -m university.provenance.request_supply.irvine_websoc --directory local-pages", "~~~", "",
        "For the local command, use one subfolder for each ISO date. Use index.html and the six original "
        "filenames in the links above. Alternatively, supply UTF-8 text with .txt extensions, one directory "
        "entry per line and tab or vertical-bar separators on the class pages. Preserve empty cells, course "
        "headings and same-as lines. Source pages and extracts stay outside the repository.", "",
        "See the [separate fictional example](COUNTEREXAMPLE.md) for a proof that even perfectly matching "
        "class totals can leave the 95% decision unresolved.", "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--build", action="store_true")
    args = cli.parse_args()
    body = report(m.load())
    if args.build:
        DOC.write_text(body, encoding="utf8", newline="\n")
    m.require(body == DOC.read_text("utf8"), "Report differs")
    print(m.ID, m.CHECKSUM, len(list(m.progress_rows())))
