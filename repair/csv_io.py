"""Offline four-table interface. Human-facing days and periods start at 1."""
import csv
from pathlib import Path
import re

from . import validate


def _rows(folder, name, fields):
    """Reject ambiguous headers, truncated rows and spreadsheet-added columns."""
    path = folder / name
    expected = fields.split()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        try:
            if next(reader, None) != expected:
                raise ValueError(f"{name} 表头须为 {','.join(expected)}")
            for values in reader:
                label = f"{name} 第 {reader.line_num} 行"
                if len(values) != len(expected):
                    raise ValueError(f"{label} 必须有 {len(expected)} 列")
                if any(x.strip() != x or not x.isprintable() for x in values):
                    raise ValueError(f"{label} 含首尾空白或不可打印字符")
                yield label, dict(zip(expected, values))
        except csv.Error as exc:
            raise ValueError(f"{name} 第 {reader.line_num} 行 CSV 格式错误") from exc


def _number(raw, label, maximum, minimum=1):
    if not re.fullmatch(r"0|[1-9][0-9]{0,6}", raw) or not minimum <= int(raw) <= maximum:
        raise ValueError(f"{label} 须为 {minimum} 至 {maximum} 的整数")
    return int(raw)


def _parts(raw, label):
    parts = raw.split(";") if raw else []
    if any(not part or part.strip() != part for part in parts) or len(parts) != len(set(parts)):
        raise ValueError(f"{label} 分号列表含空项、首尾空白或重复项")
    return parts


def load_csv(folder):
    """Read an explicit resource calendar, published events and new outages."""
    folder = Path(folder)
    calendar = list(_rows(folder, "calendar.csv", "days periods breaks"))
    if len(calendar) != 1:
        raise ValueError("calendar.csv 只能有一行日历数据")
    label, config = calendar[0]
    days = _number(config["days"], f"{label} days", 31)
    periods = _number(config["periods"], f"{label} periods", 96)
    breaks = [_number(n, f"{label} breaks", periods) for n in _parts(config["breaks"], label)]

    def slot(day, period, context):
        d = _number(day, f"{context} day", days)
        p = _number(period, f"{context} period", periods)
        return (d - 1) * periods + p - 1

    rooms = {}
    for label, row in _rows(folder, "rooms.csv", "room capacity"):
        room = row["room"]
        if not room or room in rooms or ";" in room:
            raise ValueError(f"{label} 教室编码为空、重复或含分号")
        rooms[room] = _number(row["capacity"], f"{label} capacity", 1000000)

    events = []
    seen = set()
    columns = "id day period duration room size resources starts rooms locked"
    for label, row in _rows(folder, "events.csv", columns):
        if not row["id"] or row["id"] in seen:
            raise ValueError(f"{label} 课次编码为空或重复")
        seen.add(row["id"])
        start = slot(row["day"], row["period"], label)
        starts = []
        for item in _parts(row["starts"], f"{label} starts"):
            match = re.fullmatch(r"D([0-9]+)P([0-9]+)", item)
            if not match:
                raise ValueError(f"{label} starts 须使用 D1P2 等日节编码")
            starts.append(slot(*match.groups(), f"{label} starts"))
        room = row["room"]
        allowed = _parts(row["rooms"], f"{label} rooms")
        if any(code not in rooms for code in allowed) or (room and room not in rooms):
            raise ValueError(f"{label} 使用了未登记的教室")
        events.append(dict(
            id=row["id"], start=start, room=room,
            duration=_number(row["duration"], f"{label} duration", periods),
            size=_number(row["size"], f"{label} size", 1000000, 0),
            resources=_parts(row["resources"], f"{label} resources"),
            starts=starts or [start], rooms=allowed or ([room] if room else []),
            locked=bool(_number(row["locked"], f"{label} locked", 1, 0)),
        ))

    problem = dict(days=days, periods=periods, breaks=breaks, rooms=rooms,
                   events=events, blocked=[], outages=[])
    seen_bans = set()
    for label, row in _rows(folder, "availability.csv", "type resource day period"):
        kind = {"blocked": "blocked", "outage": "outages"}.get(row["type"])
        if not kind:
            raise ValueError(f"{label} type 只接受 blocked 或 outage")
        ban = dict(resource=row["resource"], slot=slot(row["day"], row["period"], label))
        pair = ban["resource"], ban["slot"]
        if pair in seen_bans:
            raise ValueError(f"{label} 同一资源与节次重复禁排")
        seen_bans.add(pair)
        problem[kind].append(ban)
    validate(problem)
    return problem


def _safe_cell(code):
    return "'" + code if re.match(r"^\s*['=+\-@＝＋－＠]", code) else code


def write_changes(path, problem, report):
    """Only call after replaying the solution with repair.verify."""
    events = {e["id"]: e for e in problem["events"]}
    with Path(path).open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["id", "impact", "old_day", "old_period", "old_room",
                         "new_day", "new_period", "new_room", "duration", "size"])
        for c in report["changes"]:
            event = events[c["id"]]
            d0, p0 = divmod(c["old_start"], problem["periods"])
            d1, p1 = divmod(c["start"], problem["periods"])
            writer.writerow([_safe_cell(c["id"]), "直接影响" if c["direct"] else "配合调整",
                             d0 + 1, p0 + 1, _safe_cell(c["old_room"]),
                             d1 + 1, p1 + 1, _safe_cell(c["room"]), event["duration"], event["size"]])
