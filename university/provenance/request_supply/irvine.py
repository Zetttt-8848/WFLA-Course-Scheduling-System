"""Reconcile every cross-list linked to either Spring 2014 UCI CSE directory."""
from __future__ import annotations

from collections import Counter
from datetime import date
from pathlib import Path
from typing import NamedTuple

from ...campus.protocol import digest
from ..relocations.review import NONE, read, require

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE / "irvine.json"
DAY = "2026-12-29"
ID = "uci-websoc-cse-v1"
CHECKSUM = "8a708bfd11e77165d1995ba2229d59cc6b40a5b54fa77ace57296768d5757318"
BASE = "https://www.reg.uci.edu/soc/"
MASTER = BASE + "archives_quarterly.html"
GLOSSARY = "https://www.reg.uci.edu/help/WebSoc-Columns.shtml"
CALENDAR = "https://reg.uci.edu/calendars/quarterly/2013-2014/quarterly13-14.html"
NUMBERING = "https://catalogue.uci.edu/about/"
DATES = ("2014-02-14", "2014-02-21", "2014-02-28", "2014-05-02")
# Order follows the quarterly directory. Values refer to entries, never to school ranks.
OFFSETS = {"CSE_77": 14, "CSE_95": 56, "EECS_77": 15, "CompSci_95": 55, "I_C_Sci_95": 57, "In4matx_95": 58}
CSE = ("CSE_77", "CSE_95")
COURSES = ("31", "41", "42", "43", "46", "50", "70A", "132L", "141", "142", "145A", "145B", "181CW")
PHASES = ("before_windows", "before_windows", "window_enrollment", "week_five")


class Listing(NamedTuple):
    code: int
    course: str | None
    kind: str
    maximum: int
    own: int
    combined: int
    queue: int | None
    requests: int
    peers: list[int]
    status: str


def uri(day):
    return BASE + "archive_" + day.replace("-", "") + "_s14/"


def _integer(value):
    return type(value) is int and value >= 0


def _groups(pages):
    by_id, source = {}, {}
    for page, payload in pages.items():
        for raw in payload["rows"]:
            row = Listing(*raw)
            require(_integer(row.code) and 10000 <= row.code <= 99999 and row.code not in by_id,
                    "Bad or duplicate course code")
            require(all(_integer(v) for v in (row.maximum, row.own, row.combined, row.requests))
                    and (row.queue is None or _integer(row.queue)), "Missing numeric value or invalid waitlist")
            require(row.status in {"FULL", "OPEN", "Waitl"} and row.kind in {"Lec", "Dis", "Lab"},
                    "Unknown class status or component")
            require((page in CSE and row.course in COURSES) or (page not in CSE and row.course is None),
                    "Unexpected CSE scope")
            require(row.peers and all(_integer(v) and v != row.code for v in row.peers)
                    and row.peers == sorted(set(row.peers)), "Malformed same-as set")
            by_id[row.code] = row
            source[row.code] = page
    groups = {}
    seen = set()
    for code, seed in sorted(by_id.items()):
        if source[code] != CSE[0]:
            continue
        ids = frozenset([code, *seed.peers])
        require(ids <= by_id.keys() and seen.isdisjoint(ids), "Unresolved or intersecting aliases")
        group = [by_id[k] for k in sorted(ids)]
        require(all(ids == frozenset([r.code, *r.peers]) for r in group), "Nonreciprocal same-as set")
        require(all(r.kind == seed.kind for r in group), "Component discrepancy")
        affiliated = [r for r in group if source[r.code] in CSE]
        require(len(affiliated) == 2 and {source[r.code] for r in affiliated} == set(CSE)
                and all(r.course == seed.course for r in affiliated), "Missing paired CSE code")
        groups[code] = group
        seen.update(ids)
    require(seen == by_id.keys(), "Orphan entry")
    return groups


def _summary(groups):
    rows = [r for group in groups.values() for r in group]
    # Count printed values by code. A missing waitlist is never a numeric zero.
    present = [r.queue for r in rows if r.queue is not None]
    deficit = [r.own - r.requests for r in rows if r.requests < r.own]
    repeated = [r for r in rows if r.requests > r.own]
    same_max = [g[0].maximum for g in groups.values() if len({r.maximum for r in g}) == 1]
    ambiguous_max = [g for g in groups.values() if len({r.maximum for r in g}) > 1]
    combined_mismatch = [g for g in groups.values() if len({r.combined for r in g}) > 1]
    inconsistent = [g for g in groups.values() if {r.combined for r in g} != {sum(r.own for r in g)}]
    same_queue = [g[0].queue for g in groups.values() if g[0].queue is not None and
                  all(r.queue == g[0].queue for r in g)]
    return dict(
        classes=len(groups), codes=len(rows),
        by_size=dict(Counter(str(len(g)) for g in groups.values())),
        by_kind=dict(Counter(g[0].kind for g in groups.values())),
        statuses_by_code=dict(Counter(r.status for r in rows)),
        printed_max_sum=sum(r.maximum for r in rows), agreed_max_sum=sum(same_max),
        agreed_max_groups=len(same_max), max_conflicts=len(ambiguous_max),
        zero_caps=sum(m == 0 for m in same_max),
        section_enrollments=sum(r.own for r in rows), printed_combined_sum=sum(r.combined for r in rows),
        combined_conflicts=len(combined_mismatch), enrollment_sum_conflicts=len(inconsistent),
        common_combined_over_common_max=sum(len({(r.combined, r.maximum) for r in g}) == 1
                                           and g[0].combined > g[0].maximum for g in groups.values()),
        request_entries=sum(r.requests for r in rows), below=len(deficit), above=len(repeated),
        equal=len(rows)-len(repeated)-len(deficit), negative_magnitude=sum(deficit),
        queue_numeric=len(present), queue_unavailable=len(rows)-len(present),
        queue_nonzero=sum(x > 0 for x in present),
        queue_printed_sum=sum(present) if present else None,
        queue_agreed_groups=len(same_queue),
        queue_agreed_sum=sum(same_queue) if same_queue else None,
        queue_largest=max(present, default=None),
    )


def snapshot(obs, day):
    require(day in DATES and obs["directory"] == uri(day), "Wrong date or quarter")
    index, pages = obs["index"], obs["pages"]
    require(set(pages) == set(OFFSETS) and len(index) == 124 and all(_integer(x) for x in index),
            "Missing or malformed department index")
    details = {}
    for name, pos in OFFSETS.items():
        x = pages[name]
        require(_integer(x["advertised"]) and _integer(x["scanned"])
                and x["advertised"] == x["scanned"] == index[pos]
                and (x["scanned"] == len(x["rows"]) if name in CSE else x["scanned"] >= len(x["rows"])),
                "Lost a class row or directory count")
        details[name] = dict(scanned=x["scanned"], selected=len(x["rows"]), url=uri(day)+name+".html")
    groups = _groups(pages)
    require({r.course for r in map(Listing._make, pages[CSE[0]]["rows"])} == set(COURSES), "Changed CSE courses")
    require(date.fromisoformat(day).year == 2014, "Mismatch")
    quantity = _summary(groups)
    # Store only aggregates and fingerprints. The full source remains with the registrar.
    by_course = {}
    for course in COURSES:
        chosen = {k: g for k, g in groups.items() if any(r.course == course for r in g)}
        by_course[course] = _summary(chosen)
    return dict(date=day, phase=PHASES[DATES.index(day)], directory=uri(day),
                directory_entries=len(index), printed_classes=sum(index), index_digest=digest(index),
                pages=details, selected_digest=digest([[list(r) for r in group] for group in groups.values()]),
                overall=quantity, by_course=by_course)


def aggregate(observations):
    rows = [snapshot(obs, d) for obs, d in zip(observations, DATES, strict=True)]
    return dict(schema=ID, checked=DAY, school_id="uci.edu", term="2014-spring",
                evidence_type="real_partial", status="reference_only", observations=rows, **NONE)


def rebuild(directory):
    return aggregate(read(directory.resolve() / f"s{i}.json") for i in range(len(DATES)))


def validate(data):
    require(data["schema"] == ID and data["checked"] == DAY and data["school_id"] == "uci.edu"
            and data["term"] == "2014-spring" and data["evidence_type"] == "real_partial"
            and data["status"] == "reference_only" and all(data[k] is None for k in NONE), "Unscored evidence only")
    for day, snap in zip(DATES, data["observations"], strict=True):
        require(snap["date"] == day and snap["phase"] == PHASES[DATES.index(day)]
                and snap["directory"] == uri(day) and set(snap["pages"]) == set(OFFSETS)
                and set(snap["by_course"]) == set(COURSES), "Missing source or scope")
        total = snap["overall"]
        require(total["codes"] == sum(p["selected"] for p in snap["pages"].values()) and
                all(snap["pages"][k]["selected"] == total["classes"] == snap["pages"][k]["scanned"] for k in CSE)
                and all(snap["pages"][k]["url"] == uri(day)+k+".html" for k in OFFSETS), "Broken directory linkage")
        for v in [total, *snap["by_course"].values()]:
            require(all(x is None or isinstance(x, dict) or _integer(x) for x in v.values()), "Bad total")
            require(v["classes"] == sum(v["by_size"].values()) == sum(v["by_kind"].values())
                    == v["agreed_max_groups"] + v["max_conflicts"]
                    and v["codes"] == sum(int(k)*n for k, n in v["by_size"].items())
                    == sum(v["statuses_by_code"].values()) == v["below"]+v["equal"]+v["above"]
                    == v["queue_numeric"]+v["queue_unavailable"]
                    and v["negative_magnitude"] >= v["below"]
                    and v["classes"] >= v["enrollment_sum_conflicts"] >= v["combined_conflicts"]
                    and v["queue_numeric"] >= v["queue_nonzero"], "Inconsistent class totals")
            require((v["queue_numeric"] == 0) == (v["queue_printed_sum"] is None)
                    == (v["queue_largest"] is None)
                    and (v["queue_agreed_groups"] == 0) == (v["queue_agreed_sum"] is None),
                    "Unavailable waitlists cannot be treated as empty")
        for key, value in total.items():
            amounts = [row[key] for row in snap["by_course"].values()]
            if isinstance(value, dict):
                actual = Counter()
                for counter in amounts:
                    actual.update(counter)
                expected = dict(actual)
            elif key == "queue_largest":
                expected = max((x for x in amounts if x is not None), default=None)
            else:
                measured = [x for x in amounts if x is not None]
                expected = sum(measured) if measured else None
            require(value == expected, "Course margins do not reproduce the total")
    return data


def load():
    data = validate(read(ARCHIVE))
    require(digest(data) == CHECKSUM, "Re-audit changed observations")
    return data


def progress_rows():
    data = load()
    for snap in data["observations"]:
        v = snap["overall"]
        yield dict(school_id=data["school_id"], term=data["term"], scenario_id="websoc_cse_"+snap["date"],
                   run_id=ID, status=data["status"], evidence_type=data["evidence_type"], **NONE,
                   coverage=dict(observed=snap["date"], phase=snap["phase"], crosslisted_groups=v["classes"],
                                 codes=v["codes"], entry_count_below_enrollment=v["below"],
                                 queue_unavailable=v["queue_unavailable"], max_conflicts=v["max_conflicts"],
                                 enrollment_sum_conflicts=v["enrollment_sum_conflicts"]),
                   blocker="no_frozen_person_requests_or_resource_authority",
                   artifact_path="university/provenance/request_supply/IRVINE.md")
