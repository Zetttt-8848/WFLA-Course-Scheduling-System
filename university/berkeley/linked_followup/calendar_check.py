"""Second pass over source tables. No imports of the scheduling or screening code."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, timedelta
from functools import lru_cache
from itertools import combinations, product

from ...campus.protocol import digest
from ..econ_check import compare, resources, stats
from .source import (DISC, THEORY, METRICS, VARIABLE, exams,
                     pairs, require, sources)


@lru_cache(maxsize=500)
def dates(days, first, last):
    cal = sources()[5]["calendar"]
    current, stop = (date.fromisoformat(cal[field]) for field in ("first", "last"))
    result = []
    while current <= stop:
        day = current.isoformat()
        if ("MTWRFSU"[current.weekday()] in days and (not first or first <= day <= last)
                and not any(b["first"] <= day <= b["last"] for b in cal["breaks"])):
            result.append(day)
        current += timedelta(days=1)
    require(bool(result), "No teaching days")
    return tuple(result)


def upper(t):
    return t + 1 if t % 60 in (29, 59) else t


def permitted(k):
    require(k in DISC, "Unknown discussion")
    return tuple(range(480, 1261, 60)) if k == "21874" else (1020, 1110, 1200)


@lru_cache(maxsize=6)
def lecture_data(pair):
    require(pair in pairs(), "Undeclared lecture pair")
    raw, _, _, _, posted, _ = sources()
    left, right = pair.split("__")
    plan = {METRICS: ("MW", {"MW1700": 1020, "MW1830": 1110, "MW2000": 1200}[right])}
    finals = dict(posted)
    if left == "posted":
        meeting, = raw[THEORY]["meetings"]
        plan[THEORY] = (meeting["days"], meeting["start"])
    else:
        require(left == "M1500", "Unexpected ECON 101A change")
        plan[THEORY] = ("M", 900)
        guide, = [v["fall_2026_guideline"] for v in exams.historical_slot_guidelines()
                  if v["course"] == raw[THEORY]["course"] and v["start"] == 900
                  and v["room_end"] == 1080 and v["days"] == "M"]
        require(guide["group"] == 8, "Wrong guideline group")
        finals[THEORY] = dict(rooms=posted[THEORY]["rooms"],
                              **{f: guide[f] for f in ("date", "start", "end")})
    require(finals[METRICS] == posted[METRICS] and exams.COMMON[raw[METRICS]["course"]] == 3,
            "Changed the common final")
    return plan, finals


@lru_cache(maxsize=500)
def events(k, days, start):
    item = sources()[0][k]
    m, = item["meetings"]
    stop = start + upper(m["end"]) - m["start"]
    room = m["room"]
    building = room.rpartition(" ")[0] or room
    attendance = start if room == "Internet/Online" else start + 10
    actual = dates(days, m["first"], m["last"])
    require(len(actual) == len(dates(m["days"], m["first"], m["last"]))
            and len(days) == len(m["days"]) and attendance < stop < 1440, "Contact changed")
    return tuple((d, attendance, stop, building, item["course"]) for d in actual)


@lru_cache(maxsize=1)
def original():
    rows = {}
    for key, r in sources()[0].items():
        m, = r["meetings"]
        rows[key] = events(key, m["days"], m["start"])
    return rows


@lru_cache(maxsize=2)
def checked_caps(policy):
    rows = original()
    before, caps, _, _ = resources(policy)
    require({k: tuple(v) for k, v in before.items()} == rows, "v1 date or room drift")
    return caps


def times(k, start):
    return events(k, sources()[0][k]["meetings"][0]["days"], start)


def posted():
    return {k: sources()[0][k]["meetings"][0]["start"] for k in DISC}


@lru_cache(maxsize=1)
def fixed_usage():
    """Reserve all observed minutes, including when all supplied seats are closed."""
    data, _, outside, tests, _, _ = sources()
    used = defaultdict(list)
    for row in outside:
        if row.room:
            for d in dates(row.days, row.first, row.last):
                used[d, row.room].append((row.start, upper(row.end), "hold/" + row.key))
    for x in tests:
        for room in x.places:
            used[x.day, room].append((x.start, x.end, "hold/" + x.key))
    for k, group in original().items():
        room = data[k]["meetings"][0]["room"]
        if k in VARIABLE or room == "Internet/Online":
            continue
        for d, start, stop, _, _ in group:
            require(not any(a < stop and b > start - 10 for a, b, _ in used[d, room]),
                    "Overlap in a fixed room")
            used[d, room].append((start - 10, stop, "room/" + k))
    return dict(used)


def veto(k, row):
    room = sources()[0][k]["meetings"][0]["room"]
    found = set()
    for day, begin, end, _, _ in row:
        for start, stop, issue in fixed_usage().get((day, room), ()):
            if start < end and stop > begin - 10:
                found.add(k + ":" + issue)
    return found


def collision(f, g):
    return f["date"] == g["date"] and f["start"] < g["end"] and g["start"] < f["end"]


@lru_cache(maxsize=6)
def check_exams(pair):
    _, teachers, _, other, _, _ = sources()
    finals = lecture_data(pair)[1]
    incompatible = set()
    for k, j in combinations(finals, 2):
        a, b = finals[k], finals[j]
        if a and b and collision(a, b):
            require(not set(a["rooms"]) & set(b["rooms"]), "Exam room collision")
            require(not set(teachers[k]) & set(teachers[j]), "Exam instructor collision")
            incompatible.add(frozenset((j, k)))
    for exam in other:
        for rec in finals.values():
            if rec and rec["date"] == exam.day and rec["start"] < exam.end and exam.start < rec["end"]:
                require(not set(rec["rooms"]) & set(exam.places), "Outside exam reservation")
    return incompatible


@lru_cache(maxsize=6)
def lecture_events(pair):
    timing, _ = lecture_data(pair)
    check_exams(pair)
    area = dict(original())
    for k, point in timing.items():
        area[k] = events(k, *point)
    return area


@lru_cache(maxsize=1)
def forbidden():
    out = {}
    for k in DISC:
        for t in permitted(k):
            reasons = veto(k, times(k, t))
            if k == "21874" and t in {540, 600, 660}:
                reasons.add(k + ":prime")
            if reasons:
                out[k, t] = reasons
    return out


def available():
    return {k: tuple(t for t in permitted(k) if (k, t) not in forbidden()) for k in DISC}


def physical(pair):
    active = lecture_events(pair)
    return sorted(veto(THEORY, active[THEORY]) | veto(METRICS, active[METRICS]))


def validate_screen(table):
    records, staff, _, _, _, _ = sources()
    require(set(table) == set(pairs())
            and len({records[k]["meetings"][0]["room"] for k in VARIABLE}) == len(VARIABLE)
            and not any(staff[k] for k in DISC), "Changed clock independence")
    for pair in pairs():
        vetoes = physical(pair)
        rows = []
        counts = Counter()
        for clocks in product(*(permitted(k) for k in DISC)):
            reason = list(vetoes)
            for k, t in zip(DISC, clocks, strict=True):
                reason.extend(forbidden().get((k, t), ()))
            counts.update(reason)
            rows.append((clocks, sorted(reason)))
        admitted = sum(not why for _, why in rows)
        require(table[pair] == dict(total=len(rows), retained=admitted, rejected=len(rows)-admitted,
                                    counts=dict(counts), lecture=vetoes, ordered_digest=digest(rows)),
                "Independent clock screen differs")


def rebuild(pair, selections):
    require(type(selections) is dict and set(selections) == set(DISC), "Incomplete clock decision")
    require(not physical(pair), "Clashing lecture")
    display = dict(lecture_events(pair))
    for k, start in selections.items():
        require(type(start) is int and start in permitted(k) and (k, start) not in forbidden(),
                "Invalid or unavailable discussion time")
        display[k] = times(k, start)
    taken = defaultdict(list)
    for k in VARIABLE:
        room = sources()[0][k]["meetings"][0]["room"]
        for d, start, finish, _, _ in display[k]:
            taken[d, room].append((start - 10, finish))
    for spans in taken.values():
        for (a, b), (x, y) in combinations(spans, 2):
            require(a >= y or x >= b, "Colliding empty sections")
    require(all(len(display[k]) == len(original()[k]) for k in original()), "Changed contact dates")
    return display


@lru_cache(maxsize=1)
def shared():
    commitments = defaultdict(list)
    for h in sources()[2]:
        for t in h.credits:
            for d in dates(h.days, h.first, h.last):
                room = h.room.rsplit(" ", 1)[0] if h.room else None
                commitments[t].append((d, h.start + 10, upper(h.end), room, h.course, h.key))
    return dict(commitments)


def teacher_rows(timetable):
    table = defaultdict(list)
    for k, fields in timetable.items():
        for label in sources()[1][k]:
            table[label].extend((*event, k) for event in fields)
    return {t: tuple(sorted(entries)) for t, entries in table.items()}


def extended(table, gap):
    combined = {}
    bad = Counter()
    for label, row in table.items():
        sequence = sorted(row + tuple(shared().get(label, ())))
        for a, b in zip(sequence, sequence[1:]):
            if a[0] == b[0] and b[1]-a[2] < gap:
                require(a[3] and b[3], "Missing short-distance room")
                if a[3] != b[3] or b[1] < a[2]:
                    bad[a[5] + ">" + b[5]] += 1
        combined[label] = sequence
    return combined, dict(bad)


def staff_stats(rows, gap):
    outcome = {}
    for label, row in rows.items():
        value = stats((entry[:5] for entry in row), gap)
        require(value is not None, "Staff overlap or transition")
        outcome[label] = value
    return outcome


def protected(mode):
    return ("peak", "adjacent", "continuous", "outside_9_17")[:4 if mode == "edge_guard" else 2]


def check_welfare(before, after):
    require(set(before) == set(after), "Changed staff labels")
    return compare(before, after, guarded=True)["metrics"]


@lru_cache(maxsize=18)
def faculty(pair, gap):
    before = teacher_rows(original())
    after = teacher_rows(lecture_events(pair))
    totals = lambda table: {key: sum(e[2] - e[1] for e in events) for key, events in table.items()}
    require(totals(before) == totals(after), "Instructor load changed")
    core = check_welfare(staff_stats(before, gap), staff_stats(after, gap))
    x, old_conflicts = extended(before, gap)
    y, conflicts = extended(after, gap)
    require(old_conflicts == conflicts and totals(x) == totals(y), "Changed outside teaching")
    # There is no all-resource comparison if the fixed origin already collides.
    joined = None if conflicts else check_welfare(staff_stats(x, gap), staff_stats(y, gap))
    return dict(core=core, shared=joined, blocked=conflicts, count=len(before),
                changed=sum(before[q] != after[q] for q in before), post_hash=digest(after))


def check_faculty(pair, gap, mode):
    view = faculty(pair, gap)
    for table in (view["core"], view["shared"]):
        if table:
            require(not any(table[q]["worse"] for q in protected(mode)),
                    "Personal instructor protection")
    return view
