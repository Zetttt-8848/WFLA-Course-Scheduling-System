"""Build the 41-campus source notes and public dictionary audit."""

from __future__ import annotations

import argparse

from . import channels as model

DOC = model.HERE / "README.md"
SECTIONS = {
    "request": "Which wishes were actually submitted?",
    "queue": "Who can enter or disappear from a queue?",
    "decision": "What does a successful action mean?",
    "eligibility": "Who can use a seat?",
    "capacity": "What quantity is counted?",
    "section": "Which components must fit together?",
}


def report(data):
    model.validate(data)
    schools = model.population()
    sources = data["campuses"]
    mit = data["mit"]
    tables = mit["dictionary"]
    pages = len(tables)
    count = sum(len(s["fields"]) for s in tables.values())
    queries = len(schools) * sum(map(len, data["batches"]))
    groups = len(schools) * len(data["batches"])
    headings = sum(sum(s["headings"]) for s in sources.values())
    distinct = sum(s["distinct"] for s in sources.values())
    direct = sum(s["origin"] == "batch" for s in sources.values())
    lines = [
        "# Who requested a seat?", "",
        f"**{len(schools)} campuses reviewed · No full request population verified** · {model.DAY}", "",
        "A university-wide scheduling audit must retain students who submitted a request and received "
        "nothing. It must also distinguish their alternatives from additional required courses. "
        "The campus material below explains where these distinctions arise. None of the selected sources "
        "establishes a complete undergraduate request file linked to same-term teaching resources. "
        "The denominator, number served, hard violations and 95% decision remain unknown at every campus.", "",
        "[Observed UC Irvine counts](IRVINE.md) · [Separate mathematical counterexample](COUNTEREXAMPLE.md) "
        "· [Campus source ledger](channels.json) · [Earlier enrollment archive review](../archive_screen/)", "",
        "## How a request can change shape at MIT", "",
        "The [CI-H/HW selector](" + mit["selector"] + ") allows two primary choices with two alternatives "
        "each. Six listed options can represent two requests. Students may opt into a waitlist, and others "
        "can join after the selector closes. Under the [offer procedure](" + mit["offers"] + "), a student "
        "has 24 hours to submit an Add Form or risk losing the offer. Adviser approval and submission of "
        "the change are separate steps. Counting either all alternatives or all offers as enrollments "
        "would change the measured outcome.", "",
        f"We compared {count} selected field definitions across {pages} public warehouse pages with a "
        "second extraction from the HTML. Names, declared types and stated widths matched. "
        "The [access guide](" + mit["access"] + ") describes account requirements and separate authorization "
        "for non-public information. We examined the public documentation only.", "",
        "| Public dictionary | Selected fields | What still needs verification |",
        "| --- | ---: | --- |",
    ]
    caveats = {
        "em_student_subject_choices":
            "The student request ID accompanies primary and alternate statuses. The preregistration flag "
            "does not establish eligibility for each option.",
        "em_student_waitlist_hist":
            "Waitlist requests and history entries have distinct IDs and a change date. The definitions "
            "give no verified one-to-one map to the original subject requests.",
        "em_enrollment_caps_snapshot":
            "A named snapshot has caps, sections and instructor fields. It does not certify teaching "
            "permissions or prove that the snapshot coincides with the request cutoff.",
        "wtw_subject_section":
            "Meeting time, place and component format describe teaching assignments. Room eligibility "
            "and availability across the term still need independent confirmation.",
    }
    for name, limitation in caveats.items():
        src = tables[name]
        lines.append(f"| [{name.upper()}]({src['url']}) | {len(src['fields'])} | {limitation} |")
    lines.extend([
        "", "For example, the choices table allows 25 characters for PRIMARY_SECTION, the cap snapshot "
        "allows 3 for SECTION, and the teaching table allows 12 for SECTION_ID. Widths alone cannot "
        "tell us whether two section identifiers have the same meaning. "
        "Anyone working with authorized data would need a documented crosswalk, a check for unmatched "
        "records and a count of matches per request at each step.", "",
        "## Campus evidence", "",
        "Each row links to one institutional source. The middle column summarizes that source within "
        "the stated scope. The last column names one additional requirement for this audit. Every campus "
        "also needs the complete underlying demand, eligibility, faculty, seat and room records. "
        "Entries are grouped by the main question they illuminate. These are editorial categories. "
        "A departmental example does not define a rule for an entire university.", "",
    ])
    for stage, title in SECTIONS.items():
        selected = [s for s in schools if sources[s["domain"]]["stage"] == stage]
        lines.extend([f"### {title} ({len(selected)})", "",
                      "| University and source | Published information | Additional evidence needed |",
                      "| --- | --- | --- |"])
        for school in selected:
            item = sources[school["domain"]]
            lines.append(f"| **{school['en']}** · [{item['locator']}]({item['url']}) · {item['period']} "
                         f"| {item['signal']} | {item['required']} |")
        lines.append("")
    lines.extend([
        "## Three checks on interpretation", "",
        "- **Carnegie Mellon.** The teaching example has five groups of 61. Four groups in person "
        "give 244 at a meeting. Treating the illustrative 305 as observed enrollment would invent demand. "
        "Allowing 305 people into the room at once would also change the example.",
        "- **Notre Dame.** At exactly 3 of 5 seats filled, the strict rule on the first page and "
        "the inclusive definition on the second page classify the boundary differently. Neither "
        "description authorizes cancelling a class or adding a seat.",
        "- **North Carolina.** For an illustrative student with nine enrolled hours and three queued "
        "hours, 12 count toward the ceiling while only nine count toward the stated enrollment minimum. "
        "Counting queued hours toward both can hide an incomplete schedule.", "",
        "These calculations illustrate the documents. They add no observations, authorizations or "
        "solver inputs to the study.", "",
        "## Discovery and replay", "",
        f"On {model.DAY} we used the existing ranking threshold and its ties. For each campus domain "
        f"we submitted three web-search batches with three, three and two query strings each "
        f"({groups} batches, {queries} strings). The second batch was rerun after correcting a duplicated "
        "domain placeholder. Only the corrected run contributes to these counts. Results were limited to "
        "13 entries per batch and a 5,000-token response. The middle batch for Chapel Hill had no results. "
        "The first and last batches returned material, including the orientation PDF.", "",
        f"We found {headings:,} HTTPS result links after deduplicating exact heading URLs within each batch, "
        f"and {distinct:,} after combining the three sets separately for each campus. These counts include "
        "irrelevant results and different PDF fragments. They measure retrieval only. For matching a source "
        f"to a result we ignored the fragment. {direct} primary pages occurred in the batches. The other "
        f"{len(schools)-direct} came from follow-up searches or linked documentation. We read relevant "
        "passages on the official pages for all selected sources, including the Chapel Hill orientation "
        "text at PDF page 27. We did not open every search result or access accounts. Prior work may "
        "cite the same documents. A missing record here says nothing about a university's internal data "
        "or the existence of another public release.", "",
        "The first command checks all campuses and the frozen report without network access. The second "
        "prints the exact search strings grouped by campus and batch. The third requests the four public "
        "MIT dictionary pages again. The last command runs the local tests.", "",
        "~~~sh",
        "python -m university.provenance.request_supply.channel_report",
        "python -m university.provenance.request_supply.channels --queries all",
        "python -m university.provenance.request_supply.channels --dictionary",
        "python -m pytest -q university/provenance/request_supply/test_channels.py",
        "~~~", "",
        "To repeat the discovery count, keep the heading URLs in a local JSON object. Each domain maps "
        "to three arrays of HTTPS strings in batch order, with an empty array for an empty response. "
        "Exclude body links. Run the channels command with --headings and the JSON path. Results can "
        "change with the index. The comparison flags changes in the counts or selected page membership. "
        "Search text, downloaded HTML and individual registrations are outside the release.", "",
    ])
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true")
    args = parser.parse_args()
    body = report(model.load())
    if args.build:
        DOC.write_text(body, encoding="utf8", newline="\n")
    model.require(body == DOC.read_text("utf8"), "Report differs")
    print(model.ID, len(list(model.progress_rows())), model.CHECKSUM)
