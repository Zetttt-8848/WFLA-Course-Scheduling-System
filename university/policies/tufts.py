"""Tufts CS Fall 2026. Anonymous rule checks, no transcript or SIS claims."""
from collections import defaultdict
import json
from pathlib import Path
import re

from . import _days, _clock, load_profiles, teaching_dates
from .tufts_source import ID, PART, SCHEDULE, UG


def metadata():
    data = json.loads(Path(__file__).with_name("tufts-fall.json").read_text("utf8"))
    policies = json.loads(Path(__file__).with_name("tufts-rules.json").read_text("utf8"))
    if (data["term"] != "2026-fall" or data["school_id"] != "tufts.edu"
            or data["source"] != SCHEDULE or policies["source"] != SCHEDULE
            or data["undergraduate_source"] != UG):
        raise ValueError("Review edition")
    return data, policies


def _clock_value(token):
    h, m = token.rstrip("p").split(":")
    x = int(h)
    if not 1 <= x <= 12:
        raise ValueError("Ambiguous 12-hour clock")
    return f"{x + 12 if x != 12 and (token.endswith('p') or x <= 6) else x:02}:{m}"


def _times(raw):
    if raw == "F":
        return [dict(days="F", start=None, end=None, room=None, modality=None, clock_basis=None)]
    hits = PART.findall(raw)
    if raw != " ".join(f"{d} {a}-{b} {room}" for d, a, b, room in hits) or not hits:
        raise ValueError("Check time/location")
    result = []
    for d, x, y, place in hits:
        a, b = _clock_value(x), _clock_value(y)
        _clock(a, b)
        result.append(dict(days=_days(d), start=a, end=b,
                           room=place if place not in ("Online", "TBA") else None,
                           modality="online" if place == "Online" else None,
                           clock_basis="published_pm" if x.endswith("p") and y.endswith("p")
                           else "daytime_interpretation"))
    return result


def sections():
    data, policies = metadata()
    rules = {s: row for row in policies["requirements"] for s in row["sections"]}
    if (sum(len(r["sections"]) for r in policies["requirements"]) != len(rules)
            or set(rules) != {k for k, r in data["sections"].items() if r["requirements_sha256"]}):
        raise ValueError("Check requirement coverage")
    special = policies["special"]
    for key, row in data["sections"].items():
        if ID.fullmatch(key).groups() != (row["course"], row["section"]):
            raise ValueError("Check course or section")
        req = rules.get(key)
        if req and row["requirements_sha256"] != req["requirements_sha256"]:
            raise ValueError("Updated requirement needs review")
        periods = _times(row["raw_time"])
        channel = special["cs118"] if key == special["cs118"]["section"] else None
        if channel:
            if len(periods) != 1 or any(periods[0][k] != channel[k] for k in ("days", "start", "end")):
                raise ValueError("UC and CS time disagreement")
        lab = (special["en1"] if key == "EN 1-18" else special["cs11"]
               if key in ("CS 11-01", "CS 11-02") else special["cs15"]
               if key == "CS 15-01" else None)
        yield dict(row, key=key, school_id=data["school_id"], term=data["term"],
                   retrieved=data["retrieved"], source=SCHEDULE, requirements=req, intervals=periods,
                   lab_evidence=lab, channel_evidence=channel,
                   deadlines=special["cs250"]["deadlines"].get(key),
                   first=channel["first"] if channel else None, last=channel["last"] if channel else None,
                   section_max=None, room_capacity=None, eligibility_verified=None, seat_available=None)


def meetings():
    for row in sections():
        periods = row.pop("intervals")
        for n, period in enumerate(periods, start=1):
            yield dict(row, index=n, total=len(periods), **period)


def _expand(tags):
    """Only grade threshold implications. No extrapolation between school or program labels."""
    if isinstance(tags, str):
        raise ValueError("Use an iterable of tags")
    known = set(tags)
    for t in list(known):
        if not isinstance(t, str) or not re.fullmatch(r"[A-Za-z0-9_]+(?::(?:C-|B\+))?", t):
            raise ValueError("Invalid tag")
        if t.endswith(":B+"):
            known.add(t[:-2] + "C-")
        if t.endswith((":B+", ":C-")):
            known.add(t.split(":")[0])
    return known


def review(key, qualifications=()):
    """Return paths needing evidence. Missing facts are unknown, never a denial."""
    row = next((r for r in sections() if r["key"] == key), None)
    if row is None:
        raise KeyError(key)
    tags = _expand(qualifications)
    rule = row["requirements"]
    notes = list(rule.get("review", [])) if rule else []
    paths = rule["paths"] if rule else []
    missing = [[clause for clause in path if not tags.intersection(clause)] for path in paths]
    if not rule:
        state = "no_labeled_requirement"
    elif not paths:
        state = "manual_review"
    else:
        state = "one_path_supported" if [] in missing else "needs_evidence"
    if row["lab_evidence"]:
        notes.append("check_lab_selection")
    return {"state": state, "unresolved_by_path": missing, "review": notes,
            "source": SCHEDULE, "eligibility_verified": None, "seat_available": None}


def coincident():
    """Same clock and room, no inferred dates, cross-list or actual conflict."""
    groups = defaultdict(list)
    for m in meetings():
        if m["room"] and m["start"]:
            groups[(m["room"], m["days"], m["start"], m["end"])].append(m["key"])
    return {k: v for k, v in groups.items() if len(v) > 1}


def calendar_check():
    data, rules = metadata()
    c = rules["special"]["cs118"]
    course = data["cs118_dates"]
    profile = load_profiles()["tufts.edu"]
    dates = teaching_dates(profile, c["days"], c["first"], c["last"], start=c["start"], end=c["end"])
    program = set(course["numbered_lectures"])
    if (program != set(dates).difference(course["no_class"]).union(course["wednesday_schedule"])
            or len(program) != len(course["numbered_lectures"])):
        raise ValueError("CS 118 calendar disagreement needs review")
    return dict(key=c["section"], reported_sessions=c["meetings"], baseline_calendar=len(dates),
                lecture_count=len(program), extra_vs_baseline=sorted(program.difference(dates)),
                missing_vs_baseline=sorted(set(dates).difference(program)),
                lecture_minus_channel=len(program) - c["meetings"], source=c["source"],
                calendar_source=profile["sources"]["s1"]["url"], course_schedule=course,
                verified_attendance=None)


def summarize():
    rows = list(sections())
    periods = list(meetings())
    return dict(sections=len(rows), courses=len({r["course"] for r in rows}),
                intervals_with_clock=sum(bool(r["start"]) for r in periods),
                timed_sections=sum(all(m["start"] for m in r["intervals"]) for r in rows),
                online_sections=sum(all(m["modality"] == "online" for m in r["intervals"]) for r in rows),
                labeled_requirements=sum(bool(r["requirements"]) for r in rows),
                evaluable_paths=sum(bool((r["requirements"] or {}).get("paths")) for r in rows),
                sections_with_lab_evidence=sum(bool(r["lab_evidence"]) for r in rows),
                deadlines=sum(bool(r["deadlines"]) for r in rows),
                dated_sections=sum(bool(r["first"] and r["last"]) for r in rows),
                coincident_room_groups=len(coincident()),
                lecture_minus_channel=calendar_check()["lecture_minus_channel"],
                individual_access=None)


def progress_rows():
    yield dict(school_id="tufts.edu", term="2026-fall", scenario_id="tufts_cs_registration",
               run_id="tufts-cs-v1-20261220", evidence_type="real_partial", status="reference_only",
               blocker="partial_qualifications_no_verified_capacity_or_schedule_dates",
               artifact_path="university/policies/TUFTS.md", coverage=summarize())


if __name__ == "__main__":
    print(json.dumps(list(progress_rows()), indent=2))
