"""Reconcile the four frozen campus reviews without conflating their populations."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from ..campus.protocol import digest
from . import measurements, registry, room_scope, teaching
from .registry import CENSUS, DAY, HERE, _decoded, allowed_url

AREAS = ("Access", "Timetables", "Rooms", "Instructors", "Measures")
COUNTS = dict(zip(AREAS, (48, 45, 41, 41, 28)))
LARC = "https://its.umich.edu/enterprise/administrative-systems/data-warehouse/data-areas/teaching-learning/larc"
WISC = "https://kb.wisc.edu/registrar/page.php?id=15644"
FROZEN = "04681463383e0eca4f172883b513e0de03c191227544bf2625b690bfc7991bdf"


def _records(inventory, rooms, staff, measures):
    """Retain source-specific qualifiers rather than filling them across an institution."""
    room_rows = {r["school_id"]: r for r in rooms["rows"]}
    faculty = {r["school_id"]: r for r in staff["rows"]}
    by_school = defaultdict(list)
    for item in measures["cards"]:
        by_school[item["school_id"]].append(item)
    if not set(by_school) <= set(inventory["school_ids"]):
        raise ValueError("Measurement for an unreviewed campus")
    for school in inventory["schools"]:
        key = school["school_id"]
        for item in school["reviewed"]:
            area = {"student": "Access", "schedule": "Timetables"}[item["kind"]]
            yield dict(school_id=key, area=area, url=item["url"], checked=item["checked"],
                       scope=item["scope"], locator=item["locator"], finding=item["observed"],
                       tag=item["channel"], page_title=item["title"], as_of=item["as_of"],
                       follow_up=None, method=item["method"])
        r = room_rows[key]
        yield dict(school_id=key, area="Rooms", url=r["source"], checked=r["reviewed"],
                   scope=r["unit"], locator=r["locator"], finding=r["rule"],
                   tag=None, page_title=None, as_of=None, follow_up=r["unresolved"], method=None)
        t = faculty[key]
        yield dict(school_id=key, area="Instructors", url=t["url"], checked=t["checked"],
                   scope=t["scope"], locator=t["locator"], finding=t["observation"],
                   tag=t["topic"], page_title=None, as_of=None, follow_up=t["required"], method=None)
        for m in by_school[key]:
            yield dict(school_id=key, area="Measures", url=m["url"], checked=measures["checked"],
                       scope=m["unit"], locator=m["locator"], finding=m["observation"],
                       tag=m["access"], page_title=None, as_of=None, follow_up=None, method=None)


def combine(inventory, observations):
    """Exactly one source key per unmodified URL within a campus, with all notes preserved."""
    keys = inventory["school_ids"]
    if (len(keys) != 41 or len(set(keys)) != len(keys)
            or keys != [s["school_id"] for s in inventory["schools"]]):
        raise ValueError("Campus order or identity mismatch")
    notes, pages = [], {}
    counts = {k: Counter() for k in keys}
    links = defaultdict(set)
    for item in observations:
        k, area, url = item["school_id"], item["area"], item["url"]
        if (k not in counts or item["checked"] != DAY or area not in AREAS
                or not (allowed_url(k, url) or (k == "wisc.edu" and url == WISC))):
            raise ValueError("Unexpected campus, review date or source")
        if not all(item[field] for field in ("scope", "locator", "finding")):
            raise ValueError("Missing source context")
        for value in item.values():
            if value is not None and (not isinstance(value, str) or not value.strip()
                                      or value.lstrip().startswith(("=", "+", "-", "@"))
                                      or any(ord(c) < 32 for c in value)):
                raise ValueError("Invalid review text")
        ref = "src-" + digest([k, url])[:14]
        if ref in pages:
            if (k, area, url, pages[ref]["areas"]) != ("umich.edu", "Measures", LARC, ["Access"]):
                raise ValueError("Unexpected repeated URL or key collision")
        else:
            pages[ref] = dict(source_id=ref, school_id=k, url=url, checked=DAY, areas=[],
                              label=item["page_title"] or item["locator"])
        pages[ref]["areas"].append(area)
        counts[k][area] += 1
        links[k].add(ref)
        notes.append(dict(source_id=ref, **item))
    if (len(pages) != 202 or len({x["url"] for x in pages.values()}) != len(pages)
            or Counter(n["area"] for n in notes) != COUNTS
            or len([k for k in counts if counts[k]["Measures"]]) != 13):
        raise ValueError("Source or observation totals differ")
    campuses = []
    for s in inventory["schools"]:
        key, c = s["school_id"], counts[s["school_id"]]
        if not (c["Access"] >= 1 and c["Timetables"] >= 1 and c["Rooms"] == c["Instructors"] == 1):
            raise ValueError("Missing core review")
        if any(s[f] is not None for f in ("N", "K", "hard_violations", "pass_95")):
            raise ValueError("A source audit has no acceptance measurement")
        campuses.append(dict(
            school_id=key, name=s["school"], cn=s["cn"], city=s["city"], state=s["state"],
            unitid=str(s["unitid"]), term_scope=s["calendar_scope"],
            counts={a: c[a] for a in AREAS}, sources=len(links[key]), notes=sum(c.values()),
            N=None, K=None, hard_violations=None, pass_95=None,
        ))
    return dict(schema="campus-source-atlas-1", checked=DAY, review_term=inventory["term"],
                evidence_type="real_partial", status="reference_only",
                population=inventory["population"], campuses=campuses,
                sources=list(pages.values()), observations=notes)


def build():
    inventory = registry.build()
    rooms = room_scope.reconcile(inventory, _decoded(room_scope.FILE))
    staff = teaching.check(inventory, _decoded(CENSUS / "institutions.json"), _decoded(teaching.FILE))
    measures = _decoded(measurements.DATA)
    measurements.audit(measures)
    return combine(inventory, _records(inventory, rooms, staff, measures))


def verify(report):
    if digest(report) != FROZEN:
        raise ValueError("Source atlas changed. Inspect the campus, context and URL differences.")


def markdown(report):
    by_campus = defaultdict(lambda: defaultdict(list))
    for entry in report["observations"]:
        by_campus[entry["school_id"]][entry["area"]].append(entry["url"])
    lines = [
        "# University scheduling sources", "",
        "[Download the Excel workbook](campus-atlas.xlsx) for campus totals, clickable sources and "
        "bilingual observation records. Filter all three sheets by school key to compare one institution.", "",
        f"On {DAY}, the project reviewed {len(report['sources'])} distinct university URLs "
        f"and recorded {len(report['observations'])} observations across {len(report['campuses'])} institutions. "
        "The links below open the university sources. Each label identifies a separate observation in its column.", "",
        "**Campus-wide feasibility is unmeasured.** No review includes an authorized, linked set of "
        "original student requests, eligibility decisions, shared seats, rooms and teaching assignments "
        "for the same term. A student's eventual enrollment can omit an unmet request.", "",
        "## How to read the evidence", "",
        "- The [project list](../baseline/ranking.json) uses the 2027 National Universities edition, "
        "including ties at the top-40 cutoff. The original publisher list was not independently verified.",
        "- Each row joins reviews by institution. The workbook uses the [IPEDS reporting unit](../census/README.md) "
        "for location and UNITID, and the [policy review](../policies/) for the calendar. "
        "A department, a teaching role, a historical cohort and "
        "a central classroom pool can have different boundaries. Consult the scope for each observation "
        "before using it. The Fall 2026 calendar is the planning reference. Publication dates vary.",
        "- **Access** identifies an office, policy or request process. **Timetables** covers published "
        "offerings or instructions. [The school index](SCHOOL_INDEX.md) distinguishes the two.",
        "- **Rooms** covers [control of space](ROOM_SCOPE.md). **Instructors** covers "
        "[appointment or workload rules](TEACHING.md). Neither establishes availability at a given hour.",
        "- **Measures** samples [registration definitions and historical studies](MEASUREMENTS.md) "
        "at 13 institutions. A dash means that this review has no additional measurement note there. "
        "It makes no claim about what the school collects.",
        f"- [Michigan LARC]({LARC}) supports both an access observation and a measurement observation. "
        "The URL counts once. Every other row preserves its own exact URLs, including paths and query strings.",
        "- The review provides links and project annotations. Access to an underlying system, permission to "
        "redistribute material and approval to use student-level data remain separate issues.", "",
        "## Source directory", "",
        "| Institution | URLs | Notes | Access | Timetables | Rooms | Instructors | Measures |",
        "| --- | ---: | ---: | --- | --- | --- | --- | --- |",
    ]
    for s in report["campuses"]:
        items = by_campus[s["school_id"]]
        cells = [" ".join(f"[{j}]({url})" for j, url in enumerate(items[a], 1)) or "—" for a in AREAS]
        lines.append(f"| {s['name']} | {s['sources']} | {s['notes']} | " + " | ".join(cells) + " |")
    lines.extend(["", "## Reproduction", "",
                  "Run these commands from the project root with the university dependencies installed. "
                  "The first command checks the frozen source content offline. The second exports the "
                  "institution, URL and observation tables for reuse. The third verifies every value, "
                  "formula, saved result and link in the workbook. The fourth binds the records to "
                  "the shipped layout, preserving its formatting and formulas.", "",
                  "\x60\x60\x60sh", "python -m university.provenance.atlas --check",
                  "python -m university.provenance.atlas --json output/atlas.json",
                  "python -m university.provenance.atlas_book",
                  "python -m university.provenance.atlas_book --output output/campus-atlas.xlsx",
                  "python -m unittest university.provenance.test_atlas", "\x60\x60\x60", "",
                  "An optional [layout script](atlas.mjs) uses the Artifact Tool JavaScript runtime. "
                  "It produces the original design and tests recalculation by clearing and restoring a campus key. "
                  "The offline commands above need only Python with the project dependencies. "
                  "To recreate the design in a workspace that supplies \x60@oai/artifact-tool\x60, "
                  "put the script alongside the exported JSON and run the following from the project root.", "",
                  "\x60\x60\x60sh",
                  "node output/atlas.mjs output/atlas.json output output/previews",
                  "python -m university.provenance.atlas_book --design --template output/atlas-design.xlsx "
                  "--output output/campus-atlas.xlsx", "\x60\x60\x60", "",
                  "The source key uses the same institution and exact URL as the original campus review. "
                  "The keys permit matching observations across files even if a user sorts a table. "
                  "The checksum detects edits to the saved review. It does not test whether the websites have changed.",
                  "", f"Frozen content digest (SHA-256) \x60{digest(report)}\x60", ""])
    return "\n".join(lines)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    cli.add_argument("--write-index", action="store_true")
    cli.add_argument("--json", type=Path)
    args = cli.parse_args()
    report = build()
    verify(report)
    path = HERE / "ATLAS.md"
    text = markdown(report)
    if args.write_index:
        path.write_text(text, encoding="utf8", newline="\n")
    if args.check and path.read_text("utf8") != text:
        raise ValueError("ATLAS.md is stale")
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                             encoding="utf8", newline="\n")
    print(json.dumps({k: len(report[k]) for k in ("campuses", "sources", "observations")}))


if __name__ == "__main__":
    main()
