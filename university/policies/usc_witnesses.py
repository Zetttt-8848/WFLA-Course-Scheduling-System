"""Conditional timetable collision witnesses on explicitly dated USC components.

This module never grants a pairing, a seat, or an attendance exemption. Only
the registered section identifiers are physical keys. Keep secondary listings
visible but never offer them again as independent choices.
"""
from collections import defaultdict
from functools import lru_cache
from itertools import combinations, product
import json

from . import usc, usc_dialogs


@lru_cache(maxsize=6)
def _panel(batch):
    groups = defaultdict(lambda: defaultdict(list))
    by_id = {}
    for row in usc_dialogs.meetings(batch):
        sid = row["section"]
        if row["intervals_in_section"] != 1 or sid in by_id or row["identity_conflict"]:
            raise ValueError("Recheck section identity or multiple intervals")
        groups[row["course"]][row["component"]].append(sid)
        by_id[sid] = row
    return dict(groups), by_id


def _join(batches):
    groups, rows, names = {}, {}, set()
    for batch in batches:
        g, r = _panel(batch)
        listed = {name for row in r.values() for name in row["same_id_courses"]}
        if names & listed or rows.keys() & r.keys():
            raise ValueError("Repeated listing or registration ID")
        groups.update(g)
        rows.update(r)
        names.update(listed)
    return groups, rows


def _overlap(a, b):
    start, end = max(a["start"], b["start"]), min(a["end"], b["end"])
    if start >= end:
        return None
    common = set(a["calendar_dates"]).intersection(b["calendar_dates"])
    if not common:
        return None
    return dict(sections=[a["section"], b["section"]], courses=[a["course"], b["course"]],
                first_day=min(common), count_days=len(common), start=start, end=end,
                includes_quiz="Quiz" in (a["component"], b["component"]))


def inspect(courses, *, batches=("pressure",)):
    """Enumerate structural selections for a single hypothetical request.

    Each observed component *label* contributes one ID, including a single
    ID for Lecture/Lab. No registrar-order or clearance restrictions are
    imposed. A single conflict is sufficient, but keeping all pair witnesses
    lets the caller remove quiz reservations for a sensitivity check.
    """
    groups, rows = _join(batches)
    codes = tuple(courses)
    if not codes or set(codes) - groups.keys() or len(codes) != len(set(codes)):
        raise ValueError("Require distinct, exact published course labels in these batches")
    options = [ids for code in codes for ids in groups[code].values()]
    checked_pairs = {}
    for chosen in product(*options):
        unknown = [sid for sid in chosen if not rows[sid]["calendar_dates"]]
        witnesses = []
        for x, y in combinations((sid for sid in chosen if sid not in unknown), 2):
            if (x, y) not in checked_pairs:
                checked_pairs[x, y] = _overlap(rows[x], rows[y])
            item = checked_pairs[x, y]
            if item:
                witnesses.append(dict(item, courses=item["courses"].copy(), sections=item["sections"].copy()))
        if any(not hit["includes_quiz"] for hit in witnesses):
            status = "regular_overlap"
        elif witnesses:
            status = "quiz_window_overlap"
        elif unknown:
            status = "unresolved"
        else:
            status = "no_listed_overlap"
        yield dict(school_id="usc.edu", term="2026-fall", courses=list(codes), sections=list(chosen),
                   status=status, overlaps=witnesses, unresolved=unknown, mode="one_of_each_label",
                   component_source=usc.GUIDE, registration_source=usc.LINKS,
                   sources=list(dict.fromkeys(rows[sid]["date_source"] for sid in chosen)),
                   confirmed_pairing=None, seats_available=None, travel_verified=None,
                   enrollment_verified=None, actual_attendance=None)


def components(batch="pressure"):
    """Display capacities by label, without duplicating aliases, inferring seats or summing unlike labels."""
    groups, rows = _join((batch,))
    for code, kinds in groups.items():
        for kind, ids in kinds.items():
            totals = [rows[sid]["section_max"] for sid in ids]
            yield dict(course=code, component=kind, ids=ids.copy(),
                       section_max_sum=sum(totals) if None not in totals else None,
                       aliases=sorted({other for sid in ids for other in rows[sid]["same_id_courses"]}-{code}),
                       checked_days=sorted({rows[sid]["dates_retrieved"][:10] for sid in ids}),
                       source=rows[ids[0]]["date_source"], available=None)


def progress_rows():
    """Use a distinct run key for the mixed observation dates of this batch."""
    row = next(usc_dialogs.progress_rows("pressure"))
    coverage = dict(row["coverage"], observed_on=sorted(
        {day for c in components() for day in c["checked_days"]}))
    yield dict(row, run_id="usc-dialogs-pressure-v1-20261226", coverage=coverage,
               artifact_path="university/policies/USC_PRESSURE.md")


if __name__ == "__main__":
    print(json.dumps(dict(progress=list(progress_rows()), components=list(components())), indent=2))
