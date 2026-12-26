"""Berkeley ECON 101A and 140: regular-term lecture 001 histories and associated discussion margins."""
from __future__ import annotations

import argparse
from collections import Counter
from itertools import product
import json
from time import sleep

from ..common import check, digest, source_record
from . import berkeley_econ_current as current
from . import berkeley_sections as b
from .audit import progress, read

FILE = "berkeley_econ_history.json"
PERIODS = tuple(f"{yr}-{term}" for yr in range(2023, 2027) for term in ("spring", "fall")) + ("2027-spring",)
TARGET = "2026-fall"
CODES = ("101a", "140")
LABELS = ("ECON 101A", "ECON 140")
REPEATS = {"20822", "20823"}


def _slug(period, code):
    return period+"-econ-"+code+"-001-lec-001"


def _phase(period):
    return "future_listing" if period == "2027-spring" else "current" if period == TARGET else "historical"


def _term(period):
    yr, semester = period.split("-")
    return semester.title()+" "+yr


def _bundle(d):
    expected = {_slug(t, k) for t, k in product(PERIODS, CODES) if t != TARGET}
    check(d["school_id"] == "berkeley.edu" and set(d["observations"]) == expected and
          set(d["extra"]) == REPEATS, "History coverage")
    archive = read(current.FILE)
    current.validate(archive)
    result = {}
    for period in PERIODS:
        seen = set()
        for code in CODES:
            slug = _slug(period, code)
            label = "ECON "+code.upper()
            if period == TARGET:
                ccn, = [key for key, f in archive["facts"].items() if f["parent"]["course"] == label]
                data, trail = archive["facts"][ccn], archive["sources"][ccn]
            else:
                h = d["observations"][slug]
                data, trail = h["observation"], h["trail"]
            p, kids = data["parent"], data["associated"]
            url = b.BASE+"content/"+slug
            current._source_check(trail["parent"], url, p)
            current._source_check(trail["associated"], p["associated_url"], kids)
            check(p["kind"] == "LEC" and p["url"] == url and p["section"] == "001" and
                  p["units"] == 4 and len(p["meetings"]) == 1 and
                  p["meetings"][0]["first"] and p["meetings"][0]["last"], "Lecture identity")
            check(kids and all(v["kind"] == "DIS" for v in kids), "Linked discussion sections")
            margins = b.margins(p, kids)
            check(not margins["open_minus_limit_less_enrolled"] and
                  margins["child_sum_minus_parent"]["enrolled"] == 0, "Parent and discussion reconciliation")
            for r in [p, *kids]:
                number = r["class_number"]
                check(number not in seen and r["term"] == _term(period) and r["course"] == label and
                      r["mode"] == "In-Person Instruction", "Term identity")
                seen.add(number)
                meetings = r["meetings"]
                check(len({(a["days"], a["start"], a["end"]) for a in meetings}) == 1 and
                      all(a["days"] and a["room"] and a["start"] % 30 == 0 and a["end"] % 30 == 29
                          for a in meetings), "Nominal weekly pattern")
                if len(meetings) > 1:
                    check(period == "2024-spring" and number in REPEATS, "Unreviewed multiple meetings")
                    own = d["extra"][number]
                    v = own["observation"]
                    current._source_check(own["trail"], r["url"], v)
                    b.crosscheck(v, r)
                    check(len(v["meetings"]) == 2 and v["meetings"][1]["first"] == "2024-04-18" ==
                          v["meetings"][1]["last"], "Secondary room/date")
            result[period, label] = (p, kids, trail)
    return result


def _minutes(section, late):
    m = section["meetings"][0]
    return len(m["days"])*(m["end"]+1-m["start"]-late)


def _events(section):
    m = section["meetings"][0]
    return {(day, minute) for day in m["days"] for minute in range(m["start"]+10, m["end"]+1)}


def _peak(events):
    hits = Counter()
    for section in events:
        hits.update(_events(section))
    return max(hits.values(), default=0)


def _rows(groups):
    rows = []
    for (period, label), (p, kids, trail) in groups.items():
        m = p["meetings"][0]
        stats = b.margins(p, kids)
        partner = next(v for v in LABELS if v != label)
        other = groups[period, partner][0]
        rows.append({"period": period, "phase": _phase(period), "course": label, "ccn": p["class_number"],
                     "section": p["section"], "term": p["term"], "units": p["units"],
                     "days": m["days"], "start": m["start"], "end_sis": m["end"], "room_end": m["end"]+1,
                     "room": m["room"], "first": m["first"], "last": m["last"],
                     "lecture": {k: p[k] for k in b.NUMERIC}, "discussion_count": len(kids),
                     "discussion": stats["child_totals"], "parent_child_enrollment_delta":
                     stats["child_sum_minus_parent"]["enrolled"], "lecture_weekly_reserved": _minutes(p, 0),
                     "lecture_weekly_typical": _minutes(p, 10),
                     "discussions_weekly_reserved": sum(_minutes(c, 0) for c in kids),
                     "discussions_weekly_typical": sum(_minutes(c, 10) for c in kids),
                     "concurrent_discussion_peak": _peak(kids),
                     "same_week_lecture_overlap_minutes": len(_events(p) & _events(other)),
                     "lecture_url": p["url"], "panel_url": p["associated_url"],
                     "lecture_retrieved_utc": trail["parent"]["retrieved_utc"],
                     "panel_retrieved_utc": trail["associated"]["retrieved_utc"],
                     "effective_utc": None, "staff_available": None, "actual_teaching_hours": None,
                     "joint_registrations": None})
    return rows


def _patterns(lectures):
    result = {}
    for r in lectures:
        if r["phase"] != "historical":
            continue
        key = (r["course"], r["days"], r["start"], r["end_sis"])
        pattern = result.setdefault(key, {"course": r["course"], "days": r["days"], "start": r["start"],
                                           "end_sis": r["end_sis"], "room_end": r["room_end"],
                                           "nominal_weekly_minutes": r["lecture_weekly_reserved"],
                                           "typical_weekly_minutes": r["lecture_weekly_typical"],
                                           "examples": []})
        pattern["examples"].append({k: r[k] for k in ("period", "ccn", "room", "lecture_url")})
    return list(result.values())


def _summary(d):
    groups = _bundle(d)
    rows = _rows(groups)
    histories = _patterns(rows)
    check(all(r["lecture_weekly_reserved"] == 180 for r in rows), "Lecture contact span")
    check([len(r["examples"]) for r in histories if len(r["examples"]) > 1] == [3, 2], "Repeated patterns")
    out = []
    for period in PERIODS:
        left, right = [r for r in rows if r["period"] == period]
        n = left["same_week_lecture_overlap_minutes"]
        check(n == right["same_week_lecture_overlap_minutes"] and
              n == {"2025-spring": 160, "2025-fall": 160, TARGET: 80}.get(period, 0), "Common lecture minutes")
        out.append({"term": _term(period), "phase": _phase(period), "lecture_001_count": 2,
                    "lecture_enrollment_instances": left["lecture"]["enrolled"]+right["lecture"]["enrolled"],
                    "discussion_count": left["discussion_count"]+right["discussion_count"],
                    "lecture_overlap_typical_minutes": n, "actual_coenrollment": None})
    return rows, histories, out


def validate(d):
    return _summary(d)[2]


def lecture_rows():
    return _summary(read(FILE))[0]


def historical_patterns():
    return _summary(read(FILE))[1]


def progress_rows():
    d = read(FILE)
    stats = [x for x in validate(d) if x["phase"] != "current"]
    yield from progress(d, stats, "berkeley_econ_101a_140_regular_lectures", FILE,
                        "not_current_input_001_only_no_credits_for_instructors_no_joint_registrations")


def replay(d, only=None):
    keys = set(d["observations"]) if only is None else set(only)
    check(keys and keys <= set(d["observations"]), "Use historical or future lecture slugs")
    changed = []
    first = True
    for slug in sorted(keys):
        if not first:
            sleep(5.5)
        first = False
        original = d["observations"][slug]
        fresh, sources = current._one(b.BASE+"content/"+slug)
        check(digest(fresh) == digest(original["observation"]), "Changed lecture or panel "+slug)
        for k in sources:
            if sources[k]["observed_sha256"] != original["trail"][k]["observed_sha256"]:
                changed.append(slug+" "+k)
        if slug == "2024-spring-econ-140-001-lec-001":
            for n, old in d["extra"].items():
                sleep(5.5)
                v, raw, _ = b.main_page(old["observation"]["url"])
                check(digest(v) == digest(old["observation"]), "Secondary room changed "+n)
                if old["trail"]["observed_sha256"] != source_record(v["url"], raw, v)["observed_sha256"]:
                    changed.append(n)
    return {"lecture_and_panel_count": len(keys), "changed_raw_same_selection": changed}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("check", "replay"))
    p.add_argument("--slug", action="append")
    args = p.parse_args()
    d = read(FILE)
    stats = validate(d)
    if args.mode == "replay":
        print(json.dumps(replay(d, args.slug)))
    elif args.slug:
        p.error("--slug applies to replay")
    print(json.dumps(stats))


if __name__ == "__main__":
    main()
