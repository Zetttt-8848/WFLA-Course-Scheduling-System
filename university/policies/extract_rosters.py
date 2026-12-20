"""Build small whitelisted scheduling shards from previously redacted caches."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import defaultdict
from datetime import date, datetime
from hashlib import sha256
import json
from pathlib import Path
import re

from . import columbia, cornell
from .offerings import TERM
from .rosters import COLUMNS

LIMIT = 765 * 1024
PREFIX = "https://bulletin.columbia.edu/general-studies/courses/key-to-course-listings/"


def _date(x):
    return datetime.strptime(x, "%m/%d/%Y").date().isoformat() if x else None


def _time(x):
    return datetime.strptime(x, "%I:%M%p").strftime("%H:%M") if x else None


def _roster(sub, records):
    for c in records:
        if c["subject"] != sub:
            raise ValueError("Unexpected subject")
        course = sub + " " + c["catalogNbr"]
        for n, g in enumerate(c["groups"], 1):
            lo, hi = g["unitsMinimum"], g["unitsMaximum"]
            group = {
                "source_key": sub, "subject": sub, "course": course,
                "course_id": c["crseId"], "offer_number": c["crseOfferNbr"],
                "career": c["acadCareer"], "academic_group": c["acadGroup"],
                "course_flags": c["flags"], "group_id": f"{course}/{n}",
                "min_units": lo, "max_units": hi, "part_of_term": g["sessionCode"],
                "section_credits": str(lo) if lo == hi and lo is not None else None,
                "session_first": _date(g["sessionBeginDt"]), "session_last": _date(g["sessionEndDt"]),
                "required": g["componentsRequired"], "optional": g["componentsOptional"],
                "combinations": [[a["subject"] + " " + a["catalogNbr"], a["type"]]
                                 for a in g["combinations"]],
            }
            for s in g["sections"]:
                sec = dict(group, ref=str(s["classNbr"]), section=s["section"],
                           type=s["ssrComponent"], mode=s["instructionMode"],
                           consent=s["addConsent"], graded=s["isComponentGraded"],
                           status_code=s["openStatus"], campus=s["campus"], location=s["location"],
                           section_first=_date(s["startDt"]), section_last=_date(s["endDt"]),
                           section_flags=["notes"] if s["notes_present"] else [])
                for i, m in enumerate(s["meetings"] or [{}], 1):
                    days = (m.get("pattern") or "").replace("Su", "U") or None
                    a, b = _time(m.get("timeStart")), _time(m.get("timeEnd"))
                    first, last = _date(m.get("startDt")), _date(m.get("endDt"))
                    fixed = days and a and b and a < b
                    yield dict(sec, days=days, start=a, end=b, index=i,
                               clock_status="fixed" if fixed else "unknown",
                               first=first, last=last, date_basis="meeting" if first and last else None,
                               meeting_number=m.get("classMtgNbr"))


def _bulletin(observations):
    """Separate different meetings of the same class, merge identical repeated listings."""
    grouped = defaultdict(dict)
    for key, rows in observations.items():
        for row in rows:
            sec, ref = row["section_call"].split("/")
            if not re.fullmatch(r"[A-Z0-9]+", sec) or not ref.isdecimal():
                raise ValueError("Unexpected section or call format")
            group = grouped[ref]
            code = row["course"]
            if "code" in group and (group["code"], group["sec"]) != (code, sec):
                raise ValueError(f"Review cross-codes on call {ref}")
            group.update(code=code, sec=sec)
            group.setdefault("points", set()).add(row["points"])
            group.setdefault("denominators", set()).add(row["enrollment_denominator"])
            pair = tuple(row["time_location"])
            group.setdefault("slots", {}).setdefault(pair, set()).add(key)
    for ref, group in sorted(grouped.items()):
        code = group["code"]
        subject, number = code.split()
        p = re.fullmatch(r"([A-Z]+)?\d+[A-Z]?", number)
        prefix = p[1] if p else None
        den, points = group["denominators"], group["points"]
        for n, (slot, keys) in enumerate(group["slots"].items(), 1):
            flags = []
            if len(den) > 1:
                flags.append("denominator_conflict")
            if len(points) > 1:
                flags.append("points_conflict")
            days = a = b = building = room = None
            if slot:
                clock = re.fullmatch(r"((?:(?:M|T|W|Th|F|Sa|Su|S) )+)"
                                     r"(\d+:\d\d[ap]m) - (\d+:\d\d[ap]m)", slot[0])
                if clock:
                    if "S" in clock[1].split():
                        flags.append("ambiguous_days:" + clock[1].strip())
                    else:
                        days = clock[1].replace("Th", "R").replace("Sa", "S").replace("Su", "U")
                        days = days.replace(" ", "")
                    a, b = _time(clock[2]), _time(clock[3])
                else:
                    raise ValueError(f"Review time for call {ref}: {slot[0]}")
                if len(slot) > 2:
                    raise ValueError(f"Unexpected additional slots on {ref}")
                if len(slot) == 2:
                    candidate, sep, place = slot[1].partition(" ")
                    if (sep and re.fullmatch(r"[\w.-]*\d[\w.-]*", candidate)
                            and not re.search(r"\b(tba|other|online|flr|floor|level)\b", place, re.I)):
                        building, room = place, candidate
                    else:
                        flags.append("unresolved_place")
            primary, *others = sorted(keys)
            yield dict(source_key=primary, subject=subject, course=code, ref=ref,
                       section=group["sec"], prefix=prefix, index=n, days=days,
                       start=a, end=b, clock_status="fixed" if days and a and b and a < b else "unknown",
                       building=building, room=room, alternate_sources=others, section_flags=flags,
                       enrollment_denominator=next(iter(den)) if len(den) == 1 else None,
                       section_credits=(next(iter(points)) or None) if len(points) == 1 else None)


def records(school, cache, version):
    is_cornell = school == cornell.SCHOOL
    root = cornell.INDEX if is_cornell else columbia.INDEX
    idx = json.loads((cache / "index.json").read_text("utf8"))
    if idx["source"]["url"] != root or len(idx["facts"]) != len(set(idx["facts"])):
        raise ValueError("Unexpected roster index")
    info = dict(school_id=school, term=TERM, version=version, index=idx["source"],
                scope="FA26 Class Roster, all listed subject codes and campuses" if is_cornell else
                "Columbia College Bulletin department pages, Fall 2026 tables only",
                guide=cornell.GUIDE if is_cornell else PREFIX,
                sources={}, columns=COLUMNS[school], parts=[])
    observations = {}
    if is_cornell:
        careers = json.loads((cache / "careers.json").read_text("utf8"))
        names = {a["value"]: a["descr"] for a in careers["facts"]["acadCareers"]}
        if careers["source"]["url"] != cornell.CAREERS or names.get("UG") != "Undergraduate":
            raise ValueError("Unrecognized academic career codes")
        info.update(career_source=careers["source"], career_names=names)
    for key in idx["facts"]:
        if not is_cornell and key == "search":
            continue  # Navigation link, not a department or program.
        if not re.fullmatch(r"[A-Za-z0-9-]+", key):
            raise ValueError("Unexpected source identifier")
        expected = cornell.SUBJECT + key if is_cornell else root + key + "/"
        item = json.loads((cache / (key + ".json")).read_text("utf8"))
        if item["source"]["url"] != expected:
            raise ValueError("Source does not match index")
        info["sources"][key] = dict(item["source"], entries=len(item["facts"]))
        observations[key] = item["facts"]
    rows = (r for sub, data in observations.items() for r in _roster(sub, data)) if is_cornell else (
        _bulletin(observations))
    return info, rows


def export(school, cache, dest, version):
    info, rows = records(school, cache, version)
    folder = dest / school
    if folder.exists():
        raise ValueError("Use a new destination to preserve prior snapshots")
    parts = []
    raw = bytearray()
    for row in rows:
        if set(row) - set(COLUMNS[school]):
            raise ValueError("Unexpected field")
        line = (json.dumps([row.get(k) for k in COLUMNS[school]], ensure_ascii=False,
                           separators=(",", ":")) + "\n").encode()
        if b"@" in line or len(line) > LIMIT:
            raise ValueError("Review possible contacts or oversized row")
        if len(raw) + len(line) > LIMIT:
            parts.append(raw)
            raw = bytearray()
        raw.extend(line)
    if raw:
        parts.append(raw)
    if not parts:
        raise ValueError("No roster records")
    folder.mkdir(parents=True)
    for n, data in enumerate(parts, 1):
        name = f"meetings-{n:03d}.jsonl"
        (folder / name).write_bytes(data)
        info["parts"].append(dict(name=name, records=data.count(b"\n"),
                                  sha256=sha256(data).hexdigest()))
    (folder / "index.json").write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n",
                                      encoding="utf8", newline="\n")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("school", choices=COLUMNS)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--dest", type=Path, required=True)
    parser.add_argument("--version", type=date.fromisoformat, required=True)
    args = parser.parse_args()
    export(args.school, args.cache, args.dest, args.version.isoformat())
