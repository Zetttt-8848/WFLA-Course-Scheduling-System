"""Departmental co-listings, component-level qualifications and unresolved overlaps.

Never pool seats solely because of a common display key. The department's slash
labels concern exactly the printed components. A paired lecture does not pair
every lab or discussion in the two courses.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from itertools import combinations
import json
from pathlib import Path

from . import berkeley, berkeley_space

PATH = Path(__file__).with_suffix(".json")
SUBJECTS = {"CS": "COMPSCI", "EE": "ELENG", "EECS": "EECS"}


def _manifest():
    return json.loads(PATH.read_text("utf-8"))


def _page(course):
    subject, code = course.split()
    return {v: k for k, v in SUBJECTS.items()}[subject] + code


def _expand(code):
    subject, suffixes = code.split()
    for label in suffixes.split("/"):
        number, _, section = label.partition("-")
        yield SUBJECTS[subject] + " " + number, section or None


def _key(values):
    return sorted(tuple(v) for v in values)


def _resolve():
    data = _manifest()
    roster = list(berkeley.sections())
    expected = {_page(r["course"]) for r in roster}
    pages, keys, found = set(), set(), set()
    by_label = {}
    for r in roster:
        key = r["course"], r["section"].lstrip("0")
        if key in by_label:
            raise ValueError("Ambiguous departmental label")
        by_label[key] = r
    results = []
    for display, slots, citations in data["groups"]:
        members = []
        for course, section in _expand(display):
            normalized = (section or "1").lstrip("0")
            r = by_label.get((course, normalized))
            item = dict(course=course, printed_section=section,
                        ccn=None, component=None, section=None, alignment="unmatched")
            if r:
                if r["ccn"] in found or r["state"] == "review_999":
                    raise ValueError("Duplicate or registration-only label")
                found.add(r["ccn"])
                times = [[m[k] for k in ("days", "start", "end", "room")] for m in r["meetings"]]
                if _key(times) != _key(slots):
                    raise ValueError("Departmental display clock or room changed")
                basis = "explicit_section" if section else "first_section_candidate"
                item.update(ccn=r["ccn"], component=r["component"], section=r["section"],
                            alignment=(basis if slots else basis + "_no_clock"))
            members.append(item)
        sources = []
        for ref in citations:
            page, number = ref.split("#")
            if page not in {_page(x["course"]) for x in members} or not number.isdigit() or ref in keys:
                raise ValueError("Review linked page and page-local ordinal")
            keys.add(ref)
            pages.add(page)
            sources.append(dict(code=page, url=data["source"].format(code=page), row=int(number),
                                indexed_only=page in data["search_index_only"]))
        results.append(dict(display=display, members=members, meetings=slots, sources=sources,
                checked=data["checked"], term=data["term"], joint_instruction=None, pooled_capacity=None))
    if pages != expected.difference(data["unconfirmed_pages"]):
        raise ValueError("Missing EECS page coverage")
    return results


def listings():
    """One per distinct display, including no-clock labels and unmatched members."""
    yield from _resolve()


def coverage():
    """Include every departmental course with both the catalog and the term-specific basis."""
    data = _manifest()
    counts = defaultdict(list)
    for e in listings():
        for m in e["members"]:
            if m["ccn"]:
                counts[m["course"]].append(m["ccn"])
    rows = defaultdict(list)
    for item in berkeley.sections():
        rows[item["course"]].append(item["ccn"])
    for course, ids in sorted(rows.items()):
        page = _page(course)
        yield dict(course=course, code=page, url=data["source"].format(code=page),
            term_evidence=page not in data["unconfirmed_pages"],
            indexed_only=page in data["search_index_only"], timetable_ccns=sorted(ids),
            aligned_ccns=sorted(counts[course]), catalog_alias_evidence=data["catalog_aliases"].get(page, []))


def pair_audit():
    """Recheck each printed room overlap, preserving all unproven sharing flags as null."""
    exact, labels = {}, defaultdict(set)
    for row in listings():
        for a, b in combinations(row["members"], 2):
            if a["ccn"] and b["ccn"]:
                exact[frozenset((a["ccn"], b["ccn"]))] = row["display"]
                if a["course"] != b["course"]:
                    labels[frozenset((a["course"], b["course"]))].add(row["display"])
    aliases = _manifest()["catalog_aliases"]
    for pair in berkeley_space.concurrent():
        a, b = pair["left"], pair["right"]
        key = frozenset((a["ccn"], b["ccn"]))
        courses = frozenset((a["course"], b["course"]))
        references = []
        if key in exact:
            kind = "listed_together"
            references = [exact[key]]
        elif courses in labels:
            kind = "other_components_listed_together"
            references = sorted(labels[courses])
        elif (b["course"] in aliases.get(_page(a["course"]), [])
              or a["course"] in aliases.get(_page(b["course"]), [])):
            kind = "catalog_alias_only"
        elif a["course"] == b["course"]:
            kind = "same_course_only"
        else:
            kind = "room_clock_only"
        yield dict(pair, evidence=kind, related_keys=references)


def summary():
    data = _manifest()
    groups = list(listings())
    courses = list(coverage())
    pairs = list(pair_audit())
    members = [m for g in groups for m in g["members"]]
    return dict(checked=data["checked"], courses=len(courses),
        catalog_alias_labels=sum(len(r["catalog_alias_evidence"]) for r in courses),
        matched_pages=sum(r["term_evidence"] for r in courses),
        index_only=sum(r["indexed_only"] for r in courses),
        display_rows=sum(len(g["sources"]) for g in groups),
        distinct_keys=len(groups), linked_labels=sum(len(g["members"]) > 1 for g in groups),
        complete_linked_labels=sum(len(g["members"]) > 1 and all(m["ccn"] for m in g["members"])
                                   for g in groups),
        matched_ccns=sum(bool(m["ccn"]) for m in members),
        alignments=dict(Counter(m["alignment"] for m in members)),
        matches_by_type=dict(Counter(m["component"] for m in members if m["ccn"])),
        weekly_pairs=len(pairs), by_evidence=dict(Counter(p["evidence"] for p in pairs)),
        combined_seat_pools=None, actual_staff=None)


def progress_rows():
    yield dict(school_id="berkeley.edu", term="2026-fall", scenario_id="eecs_shared_course_listings",
               run_id=_manifest()["version"], evidence_type="real_partial", status="reference_only",
               blocker="co_listed_components_do_not_prove_joint_seat_pools",
               artifact_path="university/policies/BERKELEY_JOINT.md", coverage=summary())


if __name__ == "__main__":
    print(json.dumps(summary(), indent=2))
