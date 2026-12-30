"""Join public section IDs within Fall Semester 2026 and discard section-level values."""

from __future__ import annotations

from collections import Counter, defaultdict
import re

from ...campus.protocol import digest
from ...policies import rice_cases, rice_data
from ..relocations.review import require
from .source import LEVELS


def section_totals(items, *, clock_split=False):
    rows = list(items)
    numeric = [r for r in rows if r.levels is not None]
    levels = {key: sum(r.levels[j] for r in numeric) for j, key in enumerate(LEVELS)}
    if clock_split:
        # Avoid very small non-undergraduate cells in the clock breakdown.
        levels = {key: levels[key] for key in ("UG", "UP", "VU")}
    return dict(rows=len(rows), numeric=len(numeric), blank=len(rows)-len(numeric),
                reported=sum(r.reported for r in numeric), levels=levels,
                ug_positive=sum(r.levels[0] > 0 for r in numeric),
                bachelor_positive=sum(sum(r.levels[:2]) > 0 for r in numeric),
                ug_up=levels["UG"]+levels["UP"])


def reconcile(rows):
    """Check both cross-list references and labels before using an observed group."""
    by_group = defaultdict(dict)
    for ref, r in rows.items():
        if r.group:
            by_group[r.group][ref] = r
        else:
            require((r.reported is None and r.total == 0) or r.total == r.reported,
                    "Review ungrouped enrollment total")
    closed, incomplete = [], []
    for members in by_group.values():
        first = next(iter(members.values()))
        actual = sum(r.reported for r in members.values() if r.reported is not None)
        require(actual == first.total and (first.shared_enrolled == actual or
                (first.shared_enrolled is None and actual == 0)), "Group enrollment discrepancy")
        expected, labels = None, None
        for ref, r in members.items():
            require((first.shared_max, first.shared_enrolled, first.total, first.available)
                    == (r.shared_max, r.shared_enrolled, r.total, r.available),
                    "Inconsistent group fields")
            declared, codes = r.peers | {ref}, r.peer_codes | {r.code}
            require(set(members) <= declared and all(v.code in codes for v in members.values())
                    and not ((declared - members.keys()) & rows.keys()), "Wrong cross-list membership")
            require(expected is None or (expected, labels) == (declared, codes),
                    "Peer sets are not reciprocal")
            expected, labels = declared, codes
        if expected == set(members):
            closed.append(tuple(members.values()))
        else:
            incomplete.append(dict(visible=sorted(members), missing=sorted(expected-members.keys()),
                                   absent_codes=sorted(labels-{v.code for v in members.values()})))
    return closed, incomplete


def capacity(rows):
    """Section and joint limits are compared only for completely numeric, closed groups."""
    closed, incomplete = reconcile(rows)
    linked = [r for r in rows.values() if r.group]
    singles = [r for r in rows.values() if not r.group]
    reps = {r.group: r for r in linked}
    pools = singles + list(reps.values())
    numeric = [g for g in closed if g[0].shared_max is not None and
               all(r.local_max is not None for r in g)]
    pairs = [(sum(r.local_max for r in g), g[0].shared_max) for g in numeric]
    limits = dict(groups=len(pairs), sections=sum(map(len, numeric)),
                  local_sum=sum(a for a, b in pairs), shared_sum=sum(b for a, b in pairs),
                  combined_sum=sum(min(a, b) for a, b in pairs),
                  local_larger=sum(a > b for a, b in pairs),
                  shared_larger=sum(b > a for a, b in pairs),
                  local_equal=sum(a == b for a, b in pairs),
                  excess_if_local_only=sum(max(0, a-b) for a, b in pairs),
                  excess_if_shared_only=sum(max(0, b-a) for a, b in pairs),
                  individual_above_shared=sum(r.local_max > r.shared_max for g in numeric for r in g))
    return dict(
        ungrouped=len(singles), grouped=len(linked), group_codes=len(reps),
        closed=len(closed), incomplete=incomplete, local_perm=sum(r.local_max is None for r in rows.values()),
        shared_perm=sum(r.shared_max is None for r in reps.values()),
        unavailable_marker=sum(r.available is None for r in rows.values()),
        closed_non_numeric=len(closed)-len(numeric), numeric=limits,
        repeated_total_sum=sum(r.total for r in rows.values()), once_per_code=sum(r.total for r in pools),
        blank_with_positive_group_total=sum(r.reported is None and r.total > 0 for r in linked),
        local_over=sum(r.reported is not None and r.local_max is not None
                       and r.reported > r.local_max for r in rows.values()),
        negative_available_rows=sum(r.available is not None and r.available < 0 for r in rows.values()),
        negative_available_singles=sum(r.available is not None and r.available < 0 for r in singles),
        negative_available_groups=sum(r.available is not None and r.available < 0 for r in reps.values()),
        negative_available_magnitude=sum(-r.available for r in pools
                                         if r.available is not None and r.available < 0))


def weekly_minutes(slots):
    """Union weekly clock intervals within a section and weekday. No calendar projection."""
    if not slots or any(not all(slot) for slot in slots):
        return None
    def minute(label):
        require(re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", label), "Invalid time")
        return 60*int(label[:2]) + int(label[-2:])
    intervals = defaultdict(list)
    raw = 0
    for days, start, end in slots:
        a, b = minute(start), minute(end)
        require(0 <= a < b and len(days) == len(set(days)) and set(days) <= set("MTWRFSU"),
                "Malformed weekly interval")
        for day in days:
            intervals[day].append((a, b))
            raw += b-a
    total = 0
    for spans in intervals.values():
        last = 0
        for a, b in sorted(spans):
            total += max(0, b-max(a, last))
            last = max(last, b)
    return raw, total


def schedule():
    """Recompute the historical CRN scope and clock minutes from the checked-in source."""
    meta = rice_data.metadata()
    schedule_rows = list(rice_data.sections())
    clocks = {r["ref"]: weekly_minutes(r["slots"]) for r in schedule_rows}
    require(len(clocks) == len(schedule_rows), "Duplicate local course reference")
    labels = {r["ref"]: r["course"]+" "+r["section"] for r in schedule_rows}
    times = [s["retrieved"] for s in meta["sources"].values()]
    known = [v for v in clocks.values() if v is not None]
    scope = dict(section_digest=digest(schedule_rows), first_read=min(times), last_read=max(times),
                 rows=len(clocks), timed=len(known), untimed=len(clocks)-len(known),
                 raw_minutes=sum(v[0] for v in known), union_minutes=sum(v[1] for v in known),
                 overlaps=sum(a != b for a, b in known))
    return scope, labels, clocks


def minutes_by_level(rows, times):
    measured = [(rows[ref], span[1]) for ref, span in times.items()
                if span is not None and rows[ref].levels is not None]
    return {key: sum(r.levels[j]*minutes for r, minutes in measured)
            for j, key in enumerate(LEVELS) if key in ("UG", "UP", "VU")}


def old_cases():
    """Use every primary CRN in the three historical case files."""
    for subject in ("CMOR", "COMP", "ECON"):
        p = rice_cases.load(subject)
        old = {k: p["details"][k] for k in p["primary"]}
        reads = [d.get("cap_source", d["source"])["retrieved"] for d in old.values()]
        # Parse the displayed 12-hour clock independently of the operating system locale.
        dates = []
        for d in old.values():
            m = re.fullmatch(r"20-DEC-2026 (\d{1,2}):(\d{2})(AM|PM)", d["as_of"])
            require(m is not None, "Unexpected displayed snapshot time")
            hour = int(m[1]) % 12 + 12*(m[3] == "PM")
            dates.append(f"2026-12-20 {hour:02d}:{m[2]}")
        yield subject, old, dict(source_digest=digest(p), count=len(old),
                                 first_read=min(reads), last_read=max(reads),
                                 first_display=min(dates), last_display=max(dates),
                                 reported=p["aggregate"]["numerator"],
                                 caps=p["aggregate"]["denominator"])


def compare_cases(rows):
    compared = {}
    for subject, old, scope in old_cases():
        require(old.keys() <= rows.keys() and all(rows[k].code == d["code"] for k, d in old.items()),
                "Case reference or course code changed")
        reported = sum(rows[k].reported for k in old if rows[k].reported is not None)
        compared[subject] = dict(
            historical=scope, reported=reported, difference=reported-scope["reported"],
            numeric_caps=sum(rows[k].local_max for k in old if rows[k].local_max is not None),
            same_numeric=sum(rows[k].local_max == d["section_max"] for k, d in old.items()),
            permission_match=sum(rows[k].local_max is None and d["section_max"] == 0 and
                                 "permission_required" in d["flags"] for k, d in old.items()),
            blank=sum(rows[k].reported is None for k in old))
    return compared


def summarize(rows):
    scope, labels, clocks = schedule()
    require(labels.keys() <= rows.keys(), "Historical CRNs missing in the new report")
    require(all(rows[k].code == label for k, label in labels.items()),
            "Historical CRN points to a different course or section")
    timed = {k for k, value in clocks.items() if value is not None}
    remainder = rows.keys()-timed
    counts = Counter(rows[k].code.split()[0] for k in rows.keys()-labels.keys())
    return dict(historical_schedule=scope, additional_by_subject=dict(sorted(counts.items())),
                subjects=len({r.code.split()[0] for r in rows.values()}),
                totals=section_totals(rows.values()), capacity=capacity(rows),
                timed=section_totals((rows[k] for k in timed), clock_split=True),
                unmeasured=section_totals((rows[k] for k in remainder), clock_split=True),
                nominal_minutes=minutes_by_level(rows, clocks), cases=compare_cases(rows))
