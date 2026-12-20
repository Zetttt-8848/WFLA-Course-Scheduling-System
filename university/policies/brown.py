"""Brown CS Fall 2026. Public CRNs, published limits, source reconciliation and advisory rules."""
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import re

from . import _clock, _days, load_profiles, teaching_dates
from .brown_source import BASE, ENROLL, LABS, LECTURES, PATH

WEEK = dict(zip("Monday Tuesday Wednesday Thursday Friday".split(), "MTWRF"))


def metadata():
    data = json.loads(Path(__file__).with_name("brown-fall.json").read_text("utf8"))
    rules = json.loads(Path(__file__).with_name("brown-rules.json").read_text("utf8"))
    if (data["source"] != BASE or data["term"] != "2026-fall" or data["school_id"] != "brown.edu"
            or rules["registration"]["source"] != ENROLL or data["retrieved"] != rules["retrieved"]
            or data["cs0111e"]["labs"]["source"] != LABS or data["cs0111e"]["lectures"]["source"] != LECTURES):
        raise ValueError("Check release sources")
    return data, rules


def _time(token):
    return datetime.strptime(token, "%I:%M%p" if ":" in token else "%I%p").strftime("%H:%M")


def meetings():
    data, rules = metadata()
    seen = set()
    for key, page in data["sections"].items():
        path = "/courses/info/" + key + "/"
        if (not PATH.fullmatch(path) or page["source"] != "https://cs.brown.edu" + path
                or page["retrieved"] != data["retrieved"]):
            raise ValueError("Check class source")
        raw, = page["rows"]
        crn = raw["CRN"]
        if crn in seen or not re.fullmatch(r"\d{5}", crn):
            raise ValueError("Check unique CRN")
        seen.add(crn)
        d, clock = raw["Meets"].split()
        days = _days(d.replace("Th", "R"))
        start, end = map(_time, clock.split("-"))
        _clock(start, end)
        if (days != "".join(WEEK[g[0]] for g in page["grid"]) or
                any(g[1] != clock.replace("pm", "").replace("am", "") for g in page["grid"])):
            raise ValueError("Brown week grid and course detail disagree")
        cap, status = None, None
        if "Max Seats" in raw:
            m = re.fullmatch(r"(\d+)( Full)?", raw["Max Seats"])
            if not m:
                raise ValueError("Check capacity field")
            cap, status = int(m[1]), "full" if m[2] else None
        number = int(key[4:8])
        band = "undergraduate" if number < 1000 else "both" if number < 2000 else "graduate"
        course = key.upper()
        rule = rules["courses"].get(course, {})
        yield dict(school_id="brown.edu", term="2026-fall", course=course, crn=crn,
                   section=rule.get("section"), days=days, start=start, end=end, level_band=band,
                   section_max=cap, full_label=status, exam_group=raw.get("Exam Group"),
                   source=page["source"], grid_source=BASE, retrieved=page["retrieved"], rule=rule,
                   room=rule.get("lecture_room"), room_capacity=None, seat_available=None,
                   first=None, last=None, eligibility_verified=None)


def lecture_check():
    """Date-level exception for one course. Never infer lab times from the lecture clock."""
    r = next(m for m in meetings() if m["course"] == "CSCI0111-E")
    detail = metadata()[0]["cs0111e"]
    dates = detail["lectures"]["dates"]
    lecture = [dates[str(i)][0] for i in range(1, len(dates) + 1)]
    if lecture != sorted(set(lecture)):
        raise ValueError("Check numbered dates")
    c = load_profiles()["brown.edu"]
    baseline = teaching_dates(c, r["days"], start=r["start"], end=r["end"])
    return dict(crn=r["crn"], lecture_dates=lecture, baseline_calendar=len(baseline),
                only_calendar=sorted(set(baseline).difference(lecture)),
                only_lecture=sorted(set(lecture).difference(baseline)),
                lecture_source=LECTURES, calendar_source=c["sources"][c["calendar"]["source"]]["url"],
                labs=detail["labs"], lab_clock=None, verified_individual_access=None)


def review(course, *, level=None, completed=None, placement_passed=None, invited=None):
    """Check explicit local conditions, including exceptions. No enrollment action or recommendation."""
    if (level not in (None, "undergraduate", "graduate") or isinstance(completed, str)
            or any(x is not None and type(x) is not bool for x in (placement_passed, invited))):
        raise ValueError("Check anonymous attributes")
    row = next((r for r in meetings() if r["course"] == course), None)
    if not row:
        raise KeyError(course)
    reg = metadata()[1]["registration"]
    local = row["rule"]
    flags = []
    if course in reg["before"]:
        if level is None:
            flags.append("verify_level")
        elif level == "graduate":
            flags.append(reg["graduate_path"])
        elif completed is None:
            flags.append("check_prerequisites")
        elif not set(completed).intersection(reg["before"][course]):
            flags.append("missing_prerequisite_or_reciprocal_exception")
    if "required" in local and placement_passed is not True:
        flags.append("confirm_summer_placement" if placement_passed is None else "missing_summer_placement")
    if "lab" in local:
        flags.append("verify_lab_registration")
    if "admission_process" in local and invited is not True:
        flags.append("verify_invitation" if invited is None else "missing_invitation")
    if row["full_label"]:
        flags.append("full_at_source_snapshot")
    return dict(checks=flags, conditions=local, registration_policy=reg["source"],
                source=row["source"], eligibility_verified=None, seat_available=None)


def summarize():
    rows = list(meetings())
    l = lecture_check()
    return dict(crns=len(rows), timed=len(rows), grid_occurrences=sum(len(r["days"]) for r in rows),
                bands=dict(Counter(r["level_band"] for r in rows)),
                capacity_fields=sum(r["section_max"] is not None for r in rows),
                marked_full=sum(bool(r["full_label"]) for r in rows),
                ug_or_both_with_limit=sum(r["level_band"] != "graduate" and r["section_max"] is not None
                                          for r in rows),
                case_lecture_dates=len(l["lecture_dates"]), case_lab_weeks=len(l["labs"]["dates"]),
                case_lab_options=sum(len(x) for x in l["labs"]["dates"].values()),
                available_seats=None)


def progress_rows():
    yield dict(school_id="brown.edu", term="2026-fall", scenario_id="brown_cs_grid",
               run_id="brown-cs-v1-20261220", evidence_type="real_partial", status="reference_only",
               blocker="preregistration_caps_and_unknown_live_access",
               artifact_path="university/policies/BROWN.md", coverage=summarize())


if __name__ == "__main__":
    print(json.dumps(list(progress_rows()), indent=2))
