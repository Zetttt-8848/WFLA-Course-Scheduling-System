"""Convert an audited WFLA timetable to an event repair problem and back.

The baseline is the actual solved timetable, including its student memberships
and physical room IDs. Only academic lesson starts and rooms can change.
"""
from collections import Counter, defaultdict
from copy import deepcopy

from .audit import audit
from .schema import active_slots, activity_students, day_period, room_types, slot


_SCOPES = {"room": "仅换教室", "day": "同日调课", "week": "周内调课"}
_SUCCESS = ("FEASIBLE", "OPTIMAL")


def _audit_or_raise(data, result, label):
    locks = result.get("locks", [])
    if not isinstance(locks, list) or any(
        not isinstance(lock, dict) or type(lock.get("start")) is not int
        or not all(isinstance(lock.get(k), str) and lock[k] for k in ("id", "teacher", "room"))
        for lock in locks
    ):
        raise ValueError("锁定课次需要原课次编码、起点、教师与教室")
    try:
        issues = audit(data, result, locks)
    except (AttributeError, IndexError, KeyError, TypeError) as exc:
        raise ValueError(f"{label}格式不完整，请核对输入版本与求解结果") from exc
    if issues:
        raise ValueError(f"{label}未通过独立审计（{len(issues)} 项），请检查硬约束和锁定课次")


def _outage_slots(data, outages, resources):
    if not isinstance(outages, list):
        raise ValueError("临时禁排应使用记录列表")
    slots = set()
    config = data["config"]
    for i, row in enumerate(outages, 1):
        if not isinstance(row, dict) or row.get("kind") not in ("teacher", "room"):
            raise ValueError(f"第 {i} 项临时禁排只支持教师或教室")
        day, period, name = row.get("day"), row.get("period"), row.get("resource")
        if (type(day) is not int or not 1 <= day <= config["days"]
                or type(period) is not int or not 1 <= period <= config["periods_per_day"]):
            raise ValueError(f"第 {i} 项临时禁排的星期或节次超出范围")
        resource = f"{row['kind']}:{name}"
        if not isinstance(name, str) or resource not in resources:
            raise ValueError(f"第 {i} 项未找到对应的在课教师或登记教室")
        slots.add((resource, slot(data, day, period)))
    return slots


def _fixed_events(data, result):
    """Represent existing commitments exactly, including roomless activities."""
    def fixed(identity, start, room, members, teacher=""):
        resources = ["student:" + sid for sid in members]
        if teacher:
            resources.append("teacher:" + teacher)
        return dict(id=identity, start=start, duration=1, room=room, size=len(members),
                    resources=resources, starts=[start], rooms=[room] if room else [], locked=True)

    activities = {a["id"]: a for a in data.get("activities", [])}
    for item in result.get("activities", []):
        activity = activities[item["activity"]]
        yield fixed(item["id"], item["start"], item["room"],
                    activity_students(data, activity), activity["teacher"])
    for item in result.get("studies", []):
        yield fixed(item["id"], item["start"], item["room"], item["students"])
    by_event = defaultdict(list)
    for row in data["event_students"]:
        by_event[row["event"]].append(row["student"])
    for event in data["events"]:
        # Fixed blocks may span a break that disallows an academic double.
        # Represent the occupied periods separately, never edit the WFLA event.
        start = slot(data, event["day"], event["period"])
        for j in range(event["duration"]):
            yield fixed(f"FIXED:{event['id']}:{j + 1}", start + j, event["room"],
                        by_event[event["id"]], event["teacher"])


def build_problem(data, result, outages, *, scope="day", frozen=(), earliest=0):
    """Build a repair problem from the original snapshot and new weekly bans."""
    if not isinstance(scope, str) or scope not in _SCOPES:
        raise ValueError("修复范围应为 room、day 或 week")
    if not isinstance(result, dict) or result.get("status") not in _SUCCESS:
        raise ValueError("只可修复已得到可行解的课表")
    _audit_or_raise(data, result, "原课表")
    if not isinstance(frozen, (list, tuple)) or not all(isinstance(x, str) for x in frozen):
        raise ValueError("冻结列表仅接受学科课次编码")
    academic = {item["id"] for item in result["lessons"]}
    if set(frozen) - academic:
        raise ValueError("冻结列表中有不存在的学科课次")
    locked = set(frozen) | {lock["id"] for lock in result.get("locks", [])}
    config = data["config"]
    if type(earliest) is not int or not 0 <= earliest < config["days"]*config["periods_per_day"]:
        raise ValueError("最早可调整节次超出课表范围")
    earliest = max(earliest, result.get("repair_earliest", 0))
    # A double already under way is committed for its entire duration.
    locked.update(row["id"] for row in result["lessons"] if row["start"] < earliest)
    flexible = config.get("scheduling_mode") == "flexible"
    calendars = {g: set(active_slots(data, g)) for g in {s["grade"] for s in data["students"]}}
    blocks = {(b["grade"], b["slot"]): b["block"] for b in result.get("block_slots", [])}
    courses = {c["id"]: c for c in data["courses"]}
    sections = {s["id"]: s for s in result["sections"]}
    prescribed = {s["id"] for s in data["sections"] if s["room"]}
    demand = Counter(row["course"] for row in data["choices"])
    capacities = {r["id"]: r["capacity"] for r in data["rooms"]}
    features = {r["id"]: room_types(r) for r in data["rooms"]}
    breaks = sorted(set(config.get("break_after", [])))
    events = []
    for lesson in result["lessons"]:
        key, start, duration = lesson["id"], lesson["start"], lesson["duration"]
        section = sections[lesson["section"]]
        course = courses[section["course"]]
        grade, members = course["grade"], section["students"]
        resources = ["teacher:" + section["teacher"], "section:" + section["id"]]
        resources.extend("student:" + sid for sid in members)
        starts = [start]
        if key not in locked and scope != "room":
            starts = []
            for p in sorted(calendars[grade]):
                if p < earliest:
                    continue
                day, period = day_period(data, p)
                if scope == "day" and day != day_period(data, start)[0]:
                    continue
                if duration == 2 and (period in breaks or day != day_period(data, p + 1)[0]):
                    continue
                if all(t in calendars[grade] and (flexible or blocks.get((grade, t)) == section["block"])
                       for t in range(p, p + duration)):
                    starts.append(p)
        # Fixed rooms and mini courses can move in time but keep the room
        # already used throughout the week. A full lesson lock fixes both.
        options = [lesson["room"]]
        if key not in locked and section["id"] not in prescribed and demand[course["id"]] > 6:
            required = course["lab_type"] if lesson["kind"] == "lab" else course["room_type"]
            options = [rid for rid in capacities if required in features[rid] and capacities[rid] >= len(members)]
        events.append(dict(id=key, start=start, duration=duration, room=lesson["room"],
                           size=len(members), resources=resources, starts=starts, rooms=options,
                           locked=key in locked))
    events.extend(_fixed_events(data, result))
    if len(events) != len({item["id"] for item in events}):
        raise ValueError("课次与固定活动的编码重复，请核对输入")
    known = {"room:" + rid for rid in capacities}
    for event in events:
        known.update(event["resources"])
    # Bans for an unused teacher remain in the WFLA snapshot. They cannot
    # constrain a repair that keeps all teaching assignments fixed.
    blocked = {(f"{r['kind']}:{r['resource']}", slot(data, r["day"], r["period"]))
               for r in data["unavailable"] if f"{r['kind']}:{r['resource']}" in known}
    added = _outage_slots(data, outages, known)
    return dict(days=config["days"], periods=config["periods_per_day"], breaks=breaks,
                rooms=capacities, events=events,
                blocked=[dict(resource=r, slot=t) for r, t in sorted(blocked)],
                outages=[dict(resource=r, slot=t) for r, t in sorted(added)])


def _reconstruct(data, result, problem, report, *, direct=False):
    from repair import verify

    if not isinstance(report, dict) or report.get("status") not in _SUCCESS:
        raise ValueError("未取得可行修复方案，不能另存课表")
    if verify(problem, report, direct=direct):
        raise ValueError("修复报告与原课表、禁排或影响统计不符")
    new_data = deepcopy(data)
    blocked = {(r["resource"], r["slot"]) for r in problem["blocked"]}
    normalized = []
    for item in problem["outages"]:
        kind, name = item["resource"].split(":", 1)
        day, period = day_period(data, item["slot"])
        row = dict(kind=kind, resource=name, day=day, period=period)
        normalized.append(row)
        if (item["resource"], item["slot"]) not in blocked:
            new_data["unavailable"].append(dict(row, reason="临时修复禁排", _row=len(new_data["unavailable"]) + 2))

    # Copy just the schedule, never the generation objective or a prior proof.
    fields = ("lessons", "sections", "activities", "studies", "block_slots", "locks", "scheduling_mode")
    candidate = {k: deepcopy(result[k]) for k in fields if k in result}
    lessons = {row["id"]: row for row in candidate["lessons"]}
    changed = set()
    for change in report["changes"]:
        key = change["id"]
        row = lessons.get(key)
        if (not row or key in changed or row["start"] != change["old_start"]
                or row["room"] != change["old_room"]):
            raise ValueError("修复课次并非原版本中的唯一学科课次")
        changed.add(key)
        row.update(start=change["start"], room=change["room"])
    for old, new in zip(result["lessons"], candidate["lessons"]):
        if new != dict(old, start=new["start"], room=new["room"]):
            raise ValueError("修复改变了课次身份、时长或课型")
    _audit_or_raise(new_data, candidate, "修复课表")
    return new_data, candidate, normalized


def audit_replay(data, result, problem, report, *, direct=False):
    """Benchmark-only cross-check. Reuse the exact baseline with only outages replaced.

    Never returns a candidate for storage. For a user operation, apply_repair
    rebuilds the event contract from the matching WFLA version on every call.
    """
    try:
        _reconstruct(data, result, problem, report, direct=direct)
    except ValueError as exc:
        return [str(exc)]
    return []


def apply_repair(data, result, outages, report, *, scope="day", frozen=(), earliest=0):
    """Verify an event-level report, fork the input and independently audit it."""
    problem = build_problem(data, result, outages, scope=scope, frozen=frozen, earliest=earliest)
    new_data, candidate, normalized = _reconstruct(data, result, problem, report)
    earliest = max(earliest, result.get("repair_earliest", 0))
    # These commitments also apply to future repairs of this same week.
    protected = {e["id"] for e in problem["events"] if e["locked"]}
    staff = {s["id"]: s["teacher"] for s in result["sections"]}
    candidate["repair_earliest"] = earliest
    candidate["locks"] = [dict(id=e["id"], room=e["room"], start=e["start"],
                               teacher=staff[e["section"]])
                          for e in result["lessons"] if e["id"] in protected]
    _audit_or_raise(new_data, candidate, "锁定复核")
    details = {k: deepcopy(report[k]) for k in ("status", "metrics", "changes")}
    details.update(scope=scope, frozen=sorted(set(frozen)), outages=normalized, earliest=earliest)
    candidate.update(status="FEASIBLE", method="repair", audit=[], repair=details,
                     scope=f"{_SCOPES[scope]}，班级、教师、课型与时长保持不变",
                     message=f"临时修复通过独立审计，调整 {len(report['changes'])} 个课次。原课表保留。")
    return new_data, candidate
