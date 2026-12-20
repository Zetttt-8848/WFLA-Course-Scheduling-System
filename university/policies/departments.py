"""Five Fall 2026 department and visitor sources with explicitly different scopes."""
from collections import Counter
import json
from pathlib import Path
import re

from . import _days, _clock
from .department_source import URL, UF, UCI, GU, WU, VU, SIZES
from .offerings import rooms

_IDS = tuple(URL)
_CLOCK = re.compile(r"(\d{1,2})(?::(\d\d))?([ap])?m?")
_WEEK = dict(zip("Monday Tuesday Wednesday Thursday Friday".split(), "MTWRF"))


def metadata(school):
    if school not in _IDS:
        raise KeyError(school)
    facts = json.loads(Path(__file__).with_name("departments-fall.json").read_text("utf8"))
    cond = json.loads(Path(__file__).with_name("department-rules.json").read_text("utf8"))
    if facts["term"] != "2026-fall" or facts["sources"] != URL or facts["retrieved"] != cond["retrieved"]:
        raise ValueError("Check edition")
    rows = facts["schools"][school]
    rules = cond["schools"][school]
    if len(rows) != SIZES[school] or not set(rules["rules"]).issubset({r["course"] for r in rows}):
        raise ValueError("Check schedule changes")
    return dict(school_id=school, term=facts["term"], retrieved=facts["retrieved"],
                source=URL[school], rows=rows, conditions=rules)


def _time(raw):
    m = _CLOCK.fullmatch(raw.lower().replace(" ", ""))
    if not m or not 1 <= int(m[1]) <= 12:
        raise ValueError("Unexpected clock")
    h = int(m[1])
    pm = m[3] == "p" if m[3] else h <= 6 or h == 12
    return f"{h % 12 + (12 if pm else 0):02}:{m[2] or '00'}", bool(m[3])


def periods(school, row):
    raw = row["raw_time"]
    if raw in (None, "tba", "4 options") or _anomaly(school, row):
        return []
    times = []
    for part in (raw.split(", ") if school == UF else [raw]):
        day, a, b = re.fullmatch(r"([MTWRFHth, ]+) ([\d:apmAPM ]+)[-–]([\d:apmAPM ]+)", part).groups()
        d = day.replace(", ", "").upper().replace("TH", "R")
        assumed_tt = school == UCI and d == "TT"
        d = _days("TR" if assumed_tt else d)
        start, a_explicit = _time(a)
        end, b_explicit = _time(b)
        _clock(start, end)
        times.append(dict(days=d, start=start, end=end,
                          clock_basis="published" if a_explicit and b_explicit else "daytime_interpretation",
                          day_basis="tt_interpretation" if assumed_tt else "published"))
    if school == UF:
        listed = "".join(_WEEK[x] for x in row["weekday"].split(", "))
        if listed != "".join(t["days"] for t in times):
            raise ValueError("UF day mismatch")
    return times


def _anomaly(school, row):
    if (school == UF and row["number"] == "23999" and row["weekday"] == "Monday, Wednesday, Friday"
            and row["raw_time"] == "T 1:55 PM – 2:45 PM, R 1:55 PM – 3:50 PM"):
        return "weekday_conflict"
    if school == VU and row["course"] == "ENED 2430" and row["raw_time"] == "MW 2:30 PM-3:50 AM":
        return "end_before_start"
    return None


def _level(school, r):
    if school in (WU, VU):
        return "undergraduate_page_context"
    if school == UCI:
        if "/" in r["course"]:
            return "dual_level"
        return ("undergraduate_band" if int(re.search(r"\d+", r["course"])[0]) < 200
                else "graduate_or_professional_band")
    if school == UF and r["ug_catalog"]:
        return "undergraduate_catalog_code"
    return ("undergraduate_band" if 1000 <= int(r["course"].split()[-1]) < 5000
            else "graduate_band")


def records(school):
    """One department or visitation line. No synthetic class number."""
    data = metadata(school)
    if school == VU:
        alumni = next(r for r in rooms(VU) if r["room"] == "ALUM 201")
    for r in data["rows"]:
        section = r.get("section")
        room = r.get("room")
        ref = alumni if school == VU and room == "Alumni 201" else None
        role = ("visitor_option" if school == VU else "class_number" if school == UF
                else "section_labeled" if section else "course_plan")
        term_basis = ("page_context" if school == VU and r["unit"] != "engineering"
                      else "explicit")
        mismatch = school == UF and (not r["detail"] or r["number"] not in r["detail"])
        entry = dict({"number": None, "room": None, "section": None}, **r)
        yield dict(entry, school_id=school, term=data["term"], retrieved=data["retrieved"],
                   source=data["source"], term_basis=term_basis, role=role, level=_level(school, r),
                   conditions=data["conditions"]["rules"].get(r["course"]),
                   detail_verification=data["conditions"].get("detail_verification", {}).get(r.get("number")),
                   check_detail_url=mismatch, clock_anomaly=_anomaly(school, r), intervals=periods(school, r),
                   room_capacity=ref["capacity"] if ref else None,
                   room_evidence=ref, section_max=None, seat_available=None, first=None, last=None,
                   eligibility_verified=None)


def meetings(school, *, include_visit_options=False):
    """Only clocked entries. Visit options are never included by default."""
    for r in records(school):
        if not include_visit_options and r["role"] == "visitor_option":
            continue
        times = r.pop("intervals")
        for i, t in enumerate(times, 1):
            yield dict(r, **t, index=i, total=len(times))


def review(school, course, *, prior=None, concurrent=(), year=None, major=None, petition_basis=None,
           qualifying_credits=None):
    """Anonymous self-reported conditions. Empty flags do not imply eligibility."""
    if (isinstance(prior, str) or isinstance(concurrent, str)
            or (year is not None and (type(year) is not int or not 1 <= year <= 4))
            or (qualifying_credits is not None and
                (type(qualifying_credits) is not int or qualifying_credits < 0))):
        raise ValueError("Check anonymous attributes")
    meta = metadata(school)["conditions"]
    clause = meta["rules"][course]
    flags = []
    if "year" in clause and year != clause["year"]:
        if year is None:
            flags.append("check_year")
        elif year == clause.get("petition_year") and petition_basis in clause.get("petition_basis", []):
            flags.append("verify_petition_approval")
        else:
            flags.append("outside_stated_year")
    if "years" in clause and year not in clause["years"]:
        flags.append("check_year" if year is None else "outside_stated_year")
    if "minimum_year" in clause and (year is None or year < clause["minimum_year"]):
        flags.append("check_year" if year is None else "below_minimum_year")
    if "major" in clause and major != clause["major"]:
        flags.append("confirm_major" if major is None else "outside_required_major")
    if "priority" in clause and major not in clause["priority"]:
        flags.append("check_priority" if major is None else "no_listed_priority")
    if "credits" in clause and (qualifying_credits is None or qualifying_credits < clause["credits"]):
        flags.append("verify_subject_credits" if qualifying_credits is None else "insufficient_subject_credits")
    if "check" in clause:
        flags.append(clause["check"])
    before = set(prior or ())
    together = set(concurrent)
    if "before_only" in clause:
        if together.intersection(clause["before_only"]):
            flags.append("concurrent_not_permitted")
        if not set(clause["before_only"]).issubset(before):
            flags.append("check_prior_courses" if prior is None else "missing_prior_courses")
    if any(not before.intersection(group) for group in clause.get("prior", [])):
        flags.append("check_prior_courses" if prior is None else "missing_prior_courses")
    if (before | together).intersection(clause.get("no_credit_after_or_with", [])):
        flags.append("no_credit_after_or_with")
    if "relationship" in clause:
        flags.append("check_credit_level_not_corequisite")
    return dict(conditions=clause, checks=flags,
                source=clause.get("source") or meta.get("source") or meta.get("catalog"),
                seat_available=None, eligibility_verified=None)


def summarize(school):
    rows = list(records(school))
    times = list(meetings(school))
    return dict(source_rows=len(rows), evidence_roles=dict(Counter(r["role"] for r in rows)),
                class_numbers=len({r["number"] for r in rows if r["number"]}),
                complete_course_codes=len({r["course"] for r in rows if r["course"] and "/" not in r["course"]}),
                timed_intervals=len(times), no_usable_clock=sum(not r["intervals"] for r in rows),
                quarantined_clocks=sum(bool(r["clock_anomaly"]) for r in rows),
                timed_visits=sum(len(r["intervals"]) for r in rows if r["role"] == "visitor_option"),
                clock_level=dict(Counter(t["level"] for t in times)),
                rows_with_review=sum(bool(r["conditions"]) for r in rows),
                detail_link_alerts=sum(bool(r["check_detail_url"]) for r in rows),
                individual_access=None)


def progress_rows():
    for school in _IDS:
        yield dict(school_id=school, term="2026-fall", scenario_id="department_schedules",
                   run_id="departments-v1-20261220", evidence_type="real_partial",
                   status="reference_only", blocker=("visitation_only" if school == VU
                   else "no_verified_access_or_section_dates"),
                   artifact_path="university/policies/DEPARTMENTS.md", coverage=summarize(school))


if __name__ == "__main__":
    print(json.dumps(list(progress_rows()), indent=2))
