"""Independent witness audit. Deliberately imports no generator, scheduler or policy functions."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, timedelta
from itertools import combinations, product
from math import ceil


def _dates(calendar, slots):
    """Expand effective dates without the optimizer's calendar implementation."""
    mapping = {x["date"]: x["follows"] for x in calendar.get("overrides", [])}
    windows = {x["date"]: x for x in calendar.get("windows", [])}
    when = {key: set() for key in slots}
    day = date.fromisoformat(calendar["first"])
    last = date.fromisoformat(calendar["last"])
    while day <= last:
        iso = day.isoformat()
        weekday = mapping.get(iso, "MTWRFSU"[day.weekday()])
        day += timedelta(days=1)
        if any(x["first"] <= iso <= x["last"] for x in calendar["breaks"]):
            continue
        for key, (days, start, end) in slots.items():
            if weekday not in days:
                continue
            window = windows.get(iso)
            if window:
                a = int(window["start"][:2]) * 60 + int(window["start"][3:])
                b = int(window["end"][:2]) * 60 + int(window["end"][3:])
                if start < a or (start == a and window.get("start_exclusive")) or end > b:
                    continue
            when[key].add(iso)
    return when


def limits(doc):
    """Most favorable capacity at all lab-slot pairs. Every complete person needs a lab."""
    n = len(doc["students"])
    goal = (95 * n + 99) // 100
    rooms = [x for x in doc["rooms"].values() if x["family"] == "lab"]
    slots = {x["slot"] for x in doc["pools"].values() if x["role"] == "lab"}
    cap = max(x["seats"] for x in doc["pools"].values() if x["role"] == "lab")
    total = sum(min(cap, x["capacity"]) * len(slots.intersection(x["slots"])) for x in rooms)
    gap = max(0, goal - total)
    return {"target": goal, "room_lab_seats_upper": total, "K_upper": min(n, total),
            "below_95_proved_by_rooms": gap > 0,
            "minimum_additional_lab_seats_lower_bound": gap,
            "minimum_additional_lab_sections_lower_bound": (gap + cap - 1) // cap,
            "minimum_additional_lab_rooms_lower_bound": (gap + cap * len(slots) - 1) // (cap * len(slots))}


def _tables(doc):
    dates = _dates(doc["calendar"], doc["slots"])
    incompatible = defaultdict(set)
    rooms = defaultdict(set)
    for (k, x), (j, y) in product(doc["pools"].items(), repeat=2):
        if dates[x["slot"]].isdisjoint(dates[y["slot"]]):
            continue
        a, b = doc["slots"][x["slot"]][1:]
        c, d = doc["slots"][y["slot"]][1:]
        gap = c - b if a <= c else a - d
        if gap < 0:
            rooms[k].add(j)
        if gap < (doc["travel"] if x["site"] != y["site"] else 0):
            incompatible[k].add(j)
    return dates, incompatible, rooms


def _sections(doc, plan, fail, dates, conflicts, overlaps):
    pools = doc["pools"]
    by_room, by_staff = defaultdict(list), defaultdict(list)
    schedule = {}
    for order, row in enumerate(plan["sections"], 1):
        sid = row["id"]
        if type(sid) is not int or sid != order:
            fail("section_id", order)
        x = pools[row["pool"]]
        if row["slot"] != x["slot"] or not dates[x["slot"]]:
            fail("slot", sid)
        room, teacher = doc["rooms"][row["room"]], doc["staff"][row["teacher"]]
        if (x["room_family"] != room["family"] or x["site"] != room["site"] or
                x["slot"] not in room["slots"]):
            fail("room_type_site_or_availability", sid)
        if (type(row["capacity"]) is not int or row["capacity"] != x["seats"] or
                not 0 < row["capacity"] <= room["capacity"]):
            fail("capacity", sid)
        if x["role"] != teacher["qualified"] or x["slot"] not in teacher["slots"]:
            fail("staff_qualification_or_availability", sid)
        by_room[row["room"]].append(row["pool"])
        by_staff[row["teacher"]].append(row["pool"])
        schedule[sid] = row
    for key, values in by_room.items():
        if any(y in overlaps[x] for x, y in combinations(values, 2)):
            fail("room_collision", key)
    for key, values in by_staff.items():
        if len(values) > doc["staff"][key]["max_sections"]:
            fail("teacher_load", key)
        if any(y in conflicts[x] for x, y in combinations(values, 2)):
            fail("teacher_collision_or_travel", key)
    return schedule, by_staff


def _p95(values):
    return sorted(values)[(95 * len(values) + 99) // 100 - 1] if values else None


def _peak(doc, dates, selected):
    load = Counter()
    for k in selected:
        x = doc["pools"][k]
        a, b = doc["slots"][x["slot"]][1:]
        minutes = (b - a) * doc["intensity"][x["role"]]
        for d in dates[x["slot"]]:
            load[d] += minutes
    return max(load.values(), default=0)


def _check_route(person, keys, doc, conflicts):
    rows = [doc["pools"][k] for k in keys]
    roles = {r["role"]: r for r in rows}
    if len(keys) != 4 or set(roles) != {"core", "lecture", "lab", "elective"}:
        return "component"
    if not person["ready"]:
        return "prerequisite"
    lec, lab = roles["lecture"], roles["lab"]
    if (lec["course"] != lab["course"] or lec["band"] != person["band"] or
            lab["band"] != person["band"] or lec["track"] != lab["track"]):
        return "linked_path"
    if not person["alternate"] and roles["elective"]["track"] != person["preferred"]:
        return "unapproved_alternative"
    if person["blocked"] in {x["slot"] for x in rows}:
        return "student_unavailable"
    if any(y in conflicts[x] for x, y in combinations(keys, 2)):
        return "student_collision_or_travel"
    if (len({x["course"] for x in rows}) != 3 or
            sum(doc["credits"][k] for k in ("core", "path", "elective")) != person["credits"]):
        return "credits"
    return None


def _reason(person, doc, conflicts, cache):
    if not person["ready"]:
        return "prerequisite"
    key = (person["band"], person["preferred"], person["alternate"], person["blocked"])
    if key not in cache:
        by = defaultdict(list)
        for code, item in doc["pools"].items():
            if item["band"] is None or item["band"] == person["band"]:
                by[item["role"]].append(code)
        feasible = any(_check_route(person, keys, doc, conflicts) is None
                       for keys in product(by["core"], by["lecture"], by["lab"], by["elective"]))
        cache[key] = "compatible_not_selected" if feasible else "no_time_compatible_bundle"
    return cache[key]


def _groups(person):
    yield ("campus", "simulated")
    yield ("year", str(person["year"]))
    yield ("status", person["stage"])
    yield ("duration", str(person["duration"]))
    yield ("progress", person["pace"])
    yield ("discipline", f"synthetic-{person['band']}")
    yield ("major_count", str(len(person["majors"])))
    for major in person["majors"]:
        yield ("major", major)
        yield ("major_year", major, str(person["year"]))


def _failure(n, errors, count):
    return dict(valid=False, N=n, K=None, hard_violations=count, errors=errors, pass_95=None)


def audit(doc, plan):
    """Rebuild all resource and student ledgers. Every list index is bound to a frozen ID."""
    n, errors = len(doc["students"]), []
    if not plan:
        return dict(valid=False, N=n, K=None, hard_violations=None, errors=["no_witness"], pass_95=None)
    violations = 0

    def fail(reason, key):
        nonlocal violations
        violations += 1
        if len(errors) < 20:
            errors.append([reason, key])

    try:
        if not isinstance(plan["assignments"], list) or len(plan["assignments"]) != n:
            return _failure(n, ["roster_size"], 1)
        dates, conflicts, overlaps = _tables(doc)
        sections, staff = _sections(doc, plan, fail, dates, conflicts, overlaps)
        seats = Counter()
        summary = defaultdict(Counter)
        post_labels, room_labels = defaultdict(set), defaultdict(set)
        peak_cache, reason_cache = {}, {}
        peaks, outcomes = [], []
        for uid, (p, selection) in enumerate(zip(doc["students"], plan["assignments"], strict=True), 1):
            if uid != p["id"] or not isinstance(selection, list):
                fail("student_id_or_allocation", uid)
                continue
            if not selection:
                status = _reason(p, doc, conflicts, reason_cache)
            else:
                if not all(type(k) is int and k in sections for k in selection):
                    fail("unrecognized_section", uid)
                    continue
                keys = tuple(sections[k]["pool"] for k in selection)
                invalid = _check_route(p, keys, doc, conflicts)
                if invalid:
                    fail(invalid, uid)
                    continue
                if keys not in peak_cache:
                    peak_cache[keys] = _peak(doc, dates, keys)
                peaks.append(peak_cache[keys])
                status = "primary"
                for sid in selection:
                    seats[sid] += 1
                    section = sections[sid]
                    x = doc["pools"][section["pool"]]
                    if x["role"] == "elective" and x["track"] != p["preferred"]:
                        status = "alternative"
                    if not p["majors"][0].startswith("synthetic/"):
                        post_labels[section["teacher"]].add(p["majors"][0])
                        room_labels[section["room"]].add(p["majors"][0])
            outcomes.append(status)
            for key in _groups(p):
                summary[key][status] += 1
        for sid, section in sections.items():
            if not 0 < seats[sid] <= section["capacity"]:
                fail("empty_or_overfull_section", sid)
    except (KeyError, ValueError, TypeError, IndexError, AttributeError) as exc:
        fail("malformed_witness", type(exc).__name__)
    if violations:
        return _failure(n, errors, violations)
    counts = Counter(outcomes)
    k = counts["primary"] + counts["alternative"]
    groups = []
    for labels, totals in summary.items():
        gn = sum(totals.values())
        gk = totals["primary"] + totals["alternative"]
        groups.append(dict(group=list(labels), N=gn, K=gk, threshold_met=gk * 100 >= 95 * gn,
                           reasons={s: c for s, c in totals.items() if s not in ("primary", "alternative")}))
    groups.sort(key=lambda x: (x["K"] / x["N"], -x["N"], x["group"]))
    bound = limits(doc)
    if k > bound["K_upper"] or len(outcomes) != n or sum(seats.values()) != 4 * k:
        return _failure(n, ["aggregate_mismatch"], 1)
    staff_peaks = [_peak(doc, dates, keys) for keys in staff.values()]
    return dict(
        valid=True, hard_violations=0, errors=[], N=n, K=k, pass_95=None, outcomes=outcomes,
        counts=dict(counts), groups=groups, groups_below=sum(not g["threshold_met"] for g in groups),
        worst=groups[0] if groups else None, preferred=counts["primary"], alternatives=counts["alternative"],
        sections=len(sections), teachers=len(staff),
        rooms=len({x["room"] for x in sections.values()}),
        shared_teachers=sum(len(x) >= 2 for x in post_labels.values()),
        shared_rooms=sum(len(x) >= 2 for x in room_labels.values()),
        student_load_p95=_p95(peaks), instructor_load_p95=_p95(staff_peaks),
        occupied_by_section=[seats[i] for i in range(1, len(sections) + 1)],
        bounds=bound,
    )
