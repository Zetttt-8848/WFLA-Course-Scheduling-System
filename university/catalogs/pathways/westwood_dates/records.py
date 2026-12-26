"""Course-level deadline and exam evidence linked to the same published UCLA sample without student records."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import date, timedelta
from itertools import product
from pathlib import Path
import re

from ...model import digest, packed, read_json, write_json
from ...verify import require
from ..westwood.proof import seal
from ..westwood_load import examples, records as load
from ..westwood_clock import records as clocks, trial
from . import source
from .source import SCHOOL, TERM, VERSION, REVIEW

RELEASE = Path(__file__).parent / "data"
SEAL = "d9ed7d0d716b40c3b0b91fece9cc58bc110b56d6ee9a63716ff95417b0f2ee45"


def catalog(folder=RELEASE):
    doc = read_json(folder / "events.json")
    lookup = load.courses()
    for course in doc["courses"]:
        c = lookup[course["course"]]
        yield {**course, "school_id": SCHOOL, "term": TERM, "catalog_source": c["url"],
               "catalog_weekly": examples.workload([c]), "verified_enrollment": None,
               "project_hours": None, "timezone_explicit": None}


def events(folder=RELEASE):
    """All selected calendar events. A day-only deadline does not imply 23:59."""
    for c in catalog(folder):
        for e in c["events"]:
            yield {**e, "school_id": SCHOOL, "course": c["course"], "term": TERM, "scope": c["scope"],
                   "source": source.ROOT + source.PAGES[e["at"][0]], "project_hours": None}


def columns():
    """Only fall columns containing an unambiguous comparable number. Never link a winter-only occurrence."""
    for q in load.quarters():
        if q["season"] != "fall":
            continue
        hits = sorted(set(q["eligible_codes"]).intersection(source.CODES))
        for code in hits:
            item, = [i for i in q["items"] if not i["issue"] and i["code"] == code]
            yield {k: q[k] for k in ("template_id", "program_id", "year", "season", "template_period", "locator",
                                     "season_origin", "url", "eligible_codes")} | {
                "course": code, "position": item["position"], "comparison_term": TERM, "calendar_year": None}


def daily(folder=RELEASE):
    """Dates with one or more selected events, preserving course scope and visible review notices."""
    by_course = defaultdict(list)
    for e in events(folder):
        by_course[e["course"], e["date"]].append(e)
    for (code, day), rows in sorted(by_course.items()):
        yield {"course": code, "date": day, "events": [e["key"] for e in rows],
               "known_weights_bp": sum(e["weight_bp"] or 0 for e in rows),
               "missing_weights": sum(e["weight_bp"] is None for e in rows),
               "is_weekend": date.fromisoformat(day).weekday() >= 5}


def _minute(clock):
    hh, mm = map(int, clock.split(":"))
    require(0 <= hh <= 23 and 0 <= mm < 60, "time")
    return hh*60 + mm


def midterm_cases(folder=RELEASE):
    """CS31 and MATH31A sensitivity to a *single* listed evening option. Not proof of available exam seats."""
    selected, = [s for s in clocks.scenarios() if s["codes"] == ["COM SCI 31", "MATH 31A"] and s["term"] == TERM]
    cs, = [c for c in catalog(folder) if c["course"] == source.CODES[0]]
    for e in cs["events"]:
        if not e["key"].startswith("midterm"):
            continue
        d = date.fromisoformat(e["date"])
        require(d.weekday() == 1, "not Tuesday")
        tomorrow = (d + timedelta(days=1)).isoformat()
        nearby = [v["key"] for v in cs["events"] if v["date"] == tomorrow]
        for combo in product(*selected["layers"]):
            base = trial.evaluate(combo)
            if not base:
                continue
            starts = [_minute(c["start"]) for v in combo for c in v["clocks"] if "W" in c["days"]]
            require(starts, "no following-day clock")
            for start, end in e["notice"]["intervals"]:
                segment = {"clocks": [{"days": "T", "start": start, "end": end}]}
                revised = trial.evaluate([*combo, segment])
                yield {"id": selected["id"], "exam": e["key"], "date": d.isoformat(),
                       "sections": [s["section"] for s in combo], "term": TERM,
                       "start": start, "end": end, "next_day_selected_due": nearby,
                       "minutes_to_first_observed_next_day": 1440 - _minute(end) + min(starts),
                       "weekly_if_regular_pattern": revised, "base": base,
                       "signup_confirmed": None, "actual_work_minutes": None}


def _report(course):
    ev = course["events"]
    total = {v["key"]: v["weight_bp"] for v in ev}
    require(len(total) == len(ev), "duplicate assessment")
    weights = course["weights"]
    require(sum(r["basis_points"] for r in weights.values()) == 10000, "grade totals")
    if course["course"] == source.CODES[0]:
        for e in ev:
            if e["kind"] == "project":
                require(e["availability_notice"]["notice"] <= e["date"] and
                        all(v < e["date"] for v in e["superseded"]), "stale date")
        require(sum(total[k] for k in ("midterm_1", "midterm_2", "final")) == 6400, "exam totals")
    elif course["course"] == source.CODES[1]:
        require(sum(v for k, v in total.items() if k.startswith("assignment")) ==
                weights["assignments"]["basis_points"] and total["midterm"] == weights["midterm"]["basis_points"],
                "assignment or midterm totals")
    else:
        require(sum(total[f"lab_{n}"] for n in range(1, 5)) == weights["labs_1_4"]["basis_points"],
                "lab total")
    return {"events": len(ev), "days": len({v["date"] for v in ev}),
            "kinds": dict(Counter(v["kind"] for v in ev)),
            "dates_with_explicit_deadline_time": sum(bool(v["time"]) for v in ev),
            "exam_intervals": sum(len(v.get("notice", {}).get("intervals", [])) for v in ev),
            "superseded_dates": sum(len(v.get("superseded", [])) for v in ev),
            "availability_matched": sum("availability_notice" in v for v in ev),
            "events_with_weight": sum(w is not None for w in total.values()),
            "date_linked_grade_bp": sum(w or 0 for w in total.values())}


def manifest(folder=RELEASE):
    path = folder / "events.json"
    sources = read_json(path)["sources"]
    require(set(sources) == set(source.PAGES) and
            all(r["url"] == source.ROOT + source.PAGES[k] and re.fullmatch("[0-9a-f]{64}", r["sha256"])
                for k, r in sources.items()), "source mismatch")
    data = list(catalog(folder))
    require(tuple(c["course"] for c in data) == source.CODES, "course set changed")
    refs = list(columns())
    cases = list(midterm_cases(folder))
    impacts = {}
    for name in ("midterm_1", "midterm_2"):
        subset = [c for c in cases if c["exam"] == name]
        gaps = [c["minutes_to_first_observed_next_day"] for c in subset if c["weekly_if_regular_pattern"]]
        impacts[name] = {"single_exam_combinations": len(subset), "with_observed_overlap": len(subset) - len(gaps),
                         "minutes_to_first_observed_next_day": [min(gaps), max(gaps)],
                         "next_day_selected_due": subset[0]["next_day_selected_due"]}
    return {"school_id": SCHOOL, "term": TERM, "version": VERSION, "reviewed": REVIEW,
            "status": "syllabus_and_announcements_only", "units": {"weights": "basis_points_of_grade"},
            "event_locators": ["source", "table", "row"], "files": {"events.json": seal(path)},
            "columns": refs, "catalog_profiles": {p["course"]: p["catalog_weekly"] for p in data},
            "clock_case_sha256": digest(packed(cases).encode()),
            "inputs": {"westwood_clock": clocks.SEAL, "westwood_load": load.SEAL},
            "summary": {"sources": len(sources), "courses": len(data), "events": sum(len(c["events"]) for c in data),
                        "course_days": len(list(daily(folder))), "linked_fall_columns": len(refs),
                        "courses_by_scope": {v["course"]: _report(v) for v in data},
                        "midterm_comparisons": impacts}}


def publish(folder):
    path = folder / "coverage.json"
    require(not path.exists(), "choose a fresh output directory")
    write_json(path, manifest(folder))
    return seal(path)


def verify(folder=RELEASE):
    path = folder / "coverage.json"
    require(seal(path) == SEAL, "manifest checksum")
    original = read_json(path)
    require(original == manifest(folder), "dates changed")
    return original["summary"]


def progress_rows():
    yield {"school_id": SCHOOL, "term": TERM, "scenario_id": "westwood_illustrative_deadlines",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "due_dates_do_not_identify_work_hours_or_co_enrollment",
           "artifact_path": "university/catalogs/pathways/westwood_dates/data/coverage.json"}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--from-directory", type=Path, default=RELEASE)
    cli.add_argument("--publish", action="store_true")
    args = cli.parse_args()
    if args.publish:
        print(publish(args.from_directory))
    else:
        print(packed(verify(args.from_directory)))
