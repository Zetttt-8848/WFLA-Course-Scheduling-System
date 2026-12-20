"""Fall 2026 indexed course tables with explicit row-group and withdrawal handling."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

from . import _clock, _days

DATA = Path(__file__).with_name("term-tables.json")
IDS = ("ucdavis.edu", "jhu.edu", "unc.edu")


def metadata():
    data = json.loads(DATA.read_text("utf8"))
    if data["term"] != "2026-fall" or tuple(data["tables"]) != IDS:
        raise ValueError("Check indexed tables")
    return data


def _hours(token, suffix):
    m = re.fullmatch(r"(\d{1,2}):?([0-5]\d)", token)
    if not m or not 1 <= int(m[1]) <= 12 or suffix not in ("AM", "PM"):
        raise ValueError("Invalid local hour")
    return f"{int(m[1]) % 12 + 12 * (suffix == 'PM'):02d}:{m[2]}"


def _slot(days, start, end, place):
    _days(days)
    _clock(start, end)
    return dict(days=days, start=start, end=end, place=place or None)


def davis_rooms():
    raw = metadata()
    tab = raw["tables"]["ucdavis.edu"]
    for name, cap, layout, av in tab["rooms"]:
        if type(cap) is not int or cap < 1:
            raise ValueError("Check nominal capacity")
        yield dict(room=name, capacity=cap, layout=layout, full_av_explicit=av, service=None,
                   school_id="ucdavis.edu", source=tab["room_source"], retrieved=raw["retrieved"], edition=None)


def _davis(tab):
    current = None
    for pos, (key, label, sec, final, cap, room, time) in enumerate(tab["rows"], 1):
        if key:
            if current:
                yield current
            course, section = re.fullmatch(r"(MAT-\d{3}[A-Z]?) - ([\dA-Z]{3})", label).groups()
            if sec or key != "CANCELED" and not re.fullmatch(r"\d{5}", key):
                raise ValueError("Review heading")
            current = dict(course=course, section=section, class_id=key if key.isdigit() else None,
                           canceled=key=="CANCELED", section_max=int(cap) if cap else None, final_code=final or None,
                           groups=[], source_rows=[], level_basis="undergraduate_page")
        elif current is None or any((label, sec, final, cap)):
            raise ValueError("Review continuation")
        days, a, b, suffix = re.fullmatch(r"([MTWRFSU]+) ([\d:]+)-([\d:]+)\s*([AP]M)", time).groups()
        start, end = _hours(a, suffix), _hours(b, suffix)
        if start > end and suffix == "PM":
            start = _hours(a, "AM")
        current["groups"].append(_slot(days, start, end, room))
        current["source_rows"].append(pos)
    if current:
        yield current


def _jhu(tab):
    for pos, label, time, places, credits, status, cap, positive in tab["rows"]:
        course, sec = re.fullmatch(r"(AS\.\d{3}\.\d{3}) \((\d{2})\)", label).groups()
        if status not in ("Closed", "Canceled") or not isinstance(cap, int) or cap < 0:
            raise ValueError("Check JHU enrollment fields")
        if cap < 10 and positive is not None:
            raise ValueError("Suppress small indicators")
        groups = []
        parts = time.split(", ") if time else []
        locs = places.split("; ") if places else []
        unique = list(dict.fromkeys(parts))
        if unique and len(locs) != len(unique):
            raise ValueError("Review JHU location correspondence")
        for slot, place in zip(unique, locs):
            days, a, ap, b, bp = re.fullmatch(
                r"([TMWFh]+) (\d{1,2}:\d\d)([AP]M) - (\d{1,2}:\d\d)([AP]M)", slot).groups()
            groups.append(_slot(days.replace("Th", "R"), _hours(a, ap), _hours(b, bp), place))
        yield dict(course=course, section=sec, class_id=None, canceled=status=="Canceled", credits=credits,
                   section_max=cap, status=status, displayed_positive=positive, source_rows=[pos],
                   groups=groups, identical_clock_repetitions=len(parts) - len(unique),
                   level_basis="undergraduate_page", delivery="online" if places=="Online" else None)


def _unc(tab):
    for pos, (labels, ids, days, a, b, rooms, seats) in enumerate(tab["rows"], 1):
        codes = re.findall(r"([A-Z/]+ \d+[A-Z]?)/(\d{3}) LEC", labels)
        start = re.findall(r"(\d\d:\d\d) ([AP]M)", a)
        end = re.findall(r"(\d\d:\d\d) ([AP]M)", b)
        if (len(codes) != len(ids) or not 1 <= len(ids) <= 2 or
                len({len(x) for x in (start, end, days.split(), rooms.split())}) != 1):
            raise ValueError("Review UNC paired line")
        slots = [_slot(d, _hours(*x), _hours(*y), room) for d, x, y, room in
                 zip(days.split(), start, end, rooms.split())]
        limits = list(map(int, re.findall(r"\d+", seats)))
        for i, (key, (course, section)) in enumerate(zip(ids, codes)):
            assigned = slots if len(ids)==1 else [slots[i]]
            cap = None if "/" in seats else limits[i]
            if len(ids)==1 and cap is not None and len(set(limits)) != 1:
                raise ValueError("Conflicting repeated capacity")
            yield dict(course=course, section=section, class_id=key, component="LEC", canceled=False,
                       section_max=cap, split_seats=limits if "/" in seats else None, groups=assigned,
                       source_rows=[pos], level_basis=None, paired_line=len(ids)>1)


def sections(school_id, *, include_canceled=False):
    data = metadata()
    table = data["tables"][school_id]
    rows = dict(zip(IDS, (_davis, _jhu, _unc)))[school_id](table)
    seen = set()
    for item in rows:
        code = item["class_id"] or (item["course"], item["section"])
        if code in seen:
            raise ValueError("Duplicate registration key")
        seen.add(code)
        if item["canceled"] and not include_canceled:
            continue
        yield dict(item, school_id=school_id, term=data["term"], source=table["source"],
                   retrieved=data["retrieved"], edition=table["edition"], first=None, last=None,
                   weekly_time_known=bool(item["groups"]), verified_eligibility=None, seat_available=None,
                   common_seat_pool=None, cancellation_verified=False if school_id=="unc.edu" else None)


def meetings(school_id):
    """Only published intervals. Multi-line registrations keep all listed times."""
    directory = list(davis_rooms()) if school_id == "ucdavis.edu" else []
    rooms = {r["room"].replace(" Hall ", " ").upper(): r for r in directory}
    if len(directory) != len(rooms):
        raise ValueError("Nonunique normalized room key")
    for row in sections(school_id):
        groups = row.pop("groups")
        for i, slot in enumerate(groups, 1):
            room = rooms.get((slot["place"] or "").upper())
            role = ("lecture", "discussion")[i-1] if row["class_id"] == "48290" and directory else None
            yield dict(row, **slot, interval_index=i, interval_count=len(groups),
                       observed_role=role, room_reference=room, verified_occupancy=None)


def nominal_checks():
    """UCD: colocated CRNs and the nominal room value. A difference merits review, not a violation."""
    groups = defaultdict(list)
    for r in meetings("ucdavis.edu"):
        if r["room_reference"]:
            groups[(r["days"], r["start"], r["end"], r["room_reference"]["room"])].append(r)
    for (days, start, end, name), items in sorted(groups.items()):
        crns = {r["class_id"]: r["section_max"] for r in items}
        nominal = items[0]["room_reference"]["capacity"]
        limit = None if None in crns.values() else sum(crns.values())
        yield dict(room=name, days=days, start=start, end=end, crns=sorted(crns), room_capacity=nominal,
                   published_sum=limit, review=limit>nominal if limit is not None else None,
                   source=items[0]["source"], room_source=items[0]["room_reference"]["source"],
                   combined_seats_verified=None, actual_occupancy=None)


def same_time_groups(school_id):
    """Identify repeated location labels; no cross-campus room aliases, no inferred seating pools."""
    group = defaultdict(list)
    for r in meetings(school_id):
        if r["place"]:
            group[(r["days"], r["start"], r["end"], r["place"])].append(r)
    for (days, start, end, place), items in sorted(group.items()):
        if len(items) > 1:
            yield dict(days=days, start=start, end=end, place=place,
                       course_sections=sorted({x["course"]+"-"+x["section"] for x in items}),
                       same_room_verified=None, common_seat_pool=None)


def readiness(course, *, total=None, trig=None, mat12_at_least_c_minus=None):
    """Review only the published general MRA threshold, not individual enrollment authority."""
    tab = metadata()["tables"]["ucdavis.edu"]
    minimum, trig_min = tab["readiness_minimum"][course]
    if (any(v is not None and (type(v) is not int or v<0) for v in (total, trig)) or
            mat12_at_least_c_minus is not None and type(mat12_at_least_c_minus) is not bool):
        raise ValueError("Check anonymous readiness inputs")
    result = None
    if course != "MAT-012" and mat12_at_least_c_minus:
        result = "mat12_exception"
    elif total is not None and total >= minimum and (trig_min is None or trig is not None and trig >= trig_min):
        result = "meets_published_scores"
    elif ((course == "MAT-012" or mat12_at_least_c_minus is False) and
          (total is not None and total < minimum or trig_min is not None and trig is not None and trig < trig_min)):
        result = "below_threshold"
    return dict(course=course, finding=result, source=tab["readiness"], verified_eligibility=None)


def summarize(school_id):
    all_rows = list(sections(school_id, include_canceled=True))
    kept = list(sections(school_id))
    timed = list(meetings(school_id))
    return dict(published_sections=len(all_rows), canceled=len(all_rows) - len(kept),
                kept_sections=len(kept), distinct_codes=len({s["course"] for s in kept}),
                timed_sections=sum(s["weekly_time_known"] for s in kept),
                timed_intervals=len(timed), multi_interval_sections=sum(len(s["groups"]) > 1 for s in kept),
                listed_limits=sum(s["section_max"] is not None for s in kept),
                room_references=sum(bool(r["room_reference"]) for r in timed),
                repeated_place_patterns=len(list(same_time_groups(school_id))),
                status_labels=dict(Counter(s.get("status") for s in kept if s.get("status"))),
                verified_registration=None)


def progress_rows():
    for key in IDS:
        yield dict(school_id=key, term="2026-fall", scenario_id="indexed_fall_tables",
                   run_id="indexed-tables-v1-20261220", evidence_type="real_partial", status="reference_only",
                   blocker="department_tables_only_no_verified_enrollment_or_shared_capacity",
                   artifact_path="university/policies/TERM_TABLES.md", coverage=summarize(key))


if __name__ == "__main__":
    print(json.dumps(list(progress_rows()), indent=2))
