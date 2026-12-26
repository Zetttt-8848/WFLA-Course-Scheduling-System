"""Term-matched Fall Economics 001 sections, 2025 and 2026. No department-wide extrapolation."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime
import json
import re
from time import sleep

from ..common import check, digest
from . import berkeley_econ_current as base
from . import berkeley_econ_history as history
from . import berkeley_sections as b
from .audit import progress, read

FILE = "berkeley_econ_match.json"
CODES = {"ECON 101A": "101a", "ECON 140": "140"}


def _fact(target):
    return target["url"].replace("/2026-fall-econ-", "/2025-fall-econ-")


def _index(d):
    old = read(base.FILE)
    base.validate(old)
    archive = read(history.FILE)
    history.validate(archive)
    external = {n for n, item in old["facts"].items() if item["parent"]["course"] not in CODES}
    check(d["school_id"] == "berkeley.edu" and set(d["checks"]) == external and len(external) == 25,
          "Additional lecture sample")
    seen = set()
    for n, current in old["facts"].items():
        target = current["parent"]
        code = target["course"]
        check(target["section"] == "001" and target["kind"] == "LEC", "Current lecture scope")
        url = _fact(target)
        if code in CODES:
            record = archive["observations"][history._slug("2025-fall", CODES[code])]
        else:
            record = d["checks"][n]
        if "observation" not in record:
            check(record["url"] == url and record["http"] == 404 and
                  datetime.fromisoformat(record["timestamp"]).tzinfo, "Unconfirmed public page")
            yield n, url, None, None, current
            continue
        facts, trail = record["observation"], record["trail"]
        p, kids = facts["parent"], facts["associated"]
        base._source_check(trail["parent"], url, p)
        if kids:
            base._source_check(trail["associated"], p["associated_url"], kids)
        else:
            check(p["associated_url"] is trail["associated"] is None, "Absent discussion panel")
        check(p["course"] == code and p["term"] == "Fall 2025" and p["url"] == url and
              p["section"] == "001" and p["kind"] == "LEC", "Prior lecture identity")
        for v in (p, *(kids or [])):
            b.validate_row(v)
            check(v["term"] == "Fall 2025" and v["course"] == code and v["class_number"] not in seen and
                  (v is p or v["kind"] == "DIS"), "Prior discussion identity")
            seen.add(v["class_number"])
        yield n, url, facts, trail, current


def _signature(row):
    meetings = row["meetings"]
    check(meetings and all(m["days"] and m["start"] is not None and m["end"] is not None for m in meetings),
          "Untimed registration")
    return sorted({(m["days"], m["start"], m["end"]+int(m["end"] % 30 == 29)) for m in meetings})


def _minutes(row):
    return sum(len(days)*(end-start) for days, start, end in _signature(row))


def _summary(obj):
    p, kids = obj["parent"], obj["associated"]
    all_rows = [p, *(kids or [])]
    margins = b.margins(p, kids) if kids else None
    clock, = _signature(p)
    total = sum(_minutes(v) for v in all_rows)
    return {"period": p["term"], "ccn": p["class_number"], "course": p["course"], "section": p["section"],
            "units": p["units"], "mode": p["mode"], "days": clock[0], "start": clock[1], "room_end": clock[2],
            "rooms": sorted({a["room"] for a in p["meetings"] if a["room"]}),
            "lecture_enrolled": p["enrolled"], "lecture_limit": p["limit"], "waitlisted": p["waitlisted"],
            "discussion_count": len(kids or []),
            "discussion_enrolled": margins["child_totals"]["enrolled"] if margins else None,
            "discussion_limit": margins["child_totals"]["limit"] if margins else None,
            "discussion_minus_lecture": margins["child_sum_minus_parent"]["enrolled"] if margins else None,
            "weekly_lecture_minutes": _minutes(p), "weekly_component_minutes": total,
            "enrolled_weekly_component_minutes": sum(_minutes(v) for v in all_rows if v["enrolled"] > 0),
            "lecture_url": p["url"], "panel_url": p["associated_url"], "official_snapshot_at": None,
            "general_assignment_minutes": None, "instructor_workload": None, "distinct_students": None}


def _rows(d):
    rows = []
    for n, url, earlier, sources, current in _index(d):
        now = _summary(current)
        past = _summary(earlier) if earlier else None
        same = bool(past and past["units"] == now["units"] and past["mode"] == now["mode"])
        delta = None
        if same:
            delta = {k: now[k]-past[k] for k in ["lecture_enrolled", "lecture_limit", "discussion_count",
                                                 "weekly_lecture_minutes", "weekly_component_minutes",
                                                 "enrolled_weekly_component_minutes"]}
            delta["same_clock"] = all(now[k] == past[k] for k in ("days", "start", "room_end"))
            delta["same_rooms"] = now["rooms"] == past["rooms"]
            # A panel's child CCNs do not carry from one term to the next.
            prev = Counter(s for r in earlier["associated"] or [] for s in _signature(r))
            new = Counter(s for r in current["associated"] or [] for s in _signature(r))
            delta["matching_discussion_patterns_with_multiplicity"] = sum((prev & new).values())
        rows.append({"course": now["course"], "current_ccn": n, "earlier_lecture_url": url,
                     "earlier_status": "observed" if earlier else "unverified_http_404",
                     "earlier_retrieved_utc": sources["parent"]["retrieved_utc"] if sources else None,
                     "same_units_and_mode": same if past else None, "comparable": same,
                     "fall_2025": past, "fall_2026": now, "delta_2026_minus_2025": delta})
    return rows


def validate(d):
    rows = _rows(d)
    subset = [r for r in rows if r["comparable"]]
    totals = {"term": "Fall 2025 vs Fall 2026", "target_lectures": len(rows),
              "prior_pages": sum(bool(r["fall_2025"]) for r in rows),
              "same_units_and_mode": len(subset),
              "same_lecture_clock": sum(r["delta_2026_minus_2025"]["same_clock"] for r in subset),
              "same_lecture_rooms": sum(r["delta_2026_minus_2025"]["same_rooms"] for r in subset),
              "matched_discussion_time_patterns": sum(
                  r["delta_2026_minus_2025"]["matching_discussion_patterns_with_multiplicity"] for r in subset),
              "fall_2026_instances_outside_match": sum(r["fall_2026"]["lecture_enrolled"]
                                                         for r in rows if not r["comparable"]),
              "department_wide_enrollment": None, "general_assignment_limit": None}
    for term in ["fall_2025", "fall_2026"]:
        selected = [r[term] for r in subset]
        for k in ("lecture_enrolled", "lecture_limit", "discussion_count", "weekly_component_minutes",
                  "enrolled_weekly_component_minutes"):
            totals[term+"_"+k] = sum(r[k] for r in selected)
        totals[term+"_discussion_count_disagreements"] = sum(r["discussion_minus_lecture"] not in (None, 0)
                                                          for r in selected)
        totals[term+"_lecture_units_times_enrollment"] = sum(r["units"]*r["lecture_enrolled"] for r in selected)
    check(totals["fall_2026_lecture_enrolled"]+totals["fall_2026_instances_outside_match"] == 5431,
          "2026 total control")
    check({r["course"] for r in rows if not r["fall_2025"]} ==
          {"ECON 109", "ECON 119", "ECON 131", "ECON 135", "ECON 139", "ECON 155", "ECON 174"} and
          totals["same_units_and_mode"] == 20 and
          (totals["fall_2025_lecture_enrolled"], totals["fall_2026_lecture_enrolled"]) == (4576, 4538) and
          (totals["fall_2025_discussion_count"], totals["fall_2026_discussion_count"]) == (138, 149) and
          (totals["fall_2025_weekly_component_minutes"], totals["fall_2026_weekly_component_minutes"]) ==
          (15990, 16410), "Matched clock and population controls")
    return [totals]


def course_rows():
    d = read(FILE)
    validate(d)
    return _rows(d)


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "berkeley_fall_econ_001_matched_counts", FILE,
                        "matched_codes_and_units_only_no_department_quota_or_individual_enrollment_changes")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("check", "replay"))
    p.add_argument("--ccn", action="append", help="2026 CCN identifying prior page for a matched course")
    args = p.parse_args()
    d = read(FILE)
    stats = validate(d)[0]
    if args.mode == "replay":
        old = {r[0]: r for r in _index(d) if r[2]}
        keys = set(args.ccn or old)
        check(keys and keys <= set(old), "Use a 2026 CCN for an observed prior page")
        changed = []
        for i, n in enumerate(sorted(keys)):
            if i:
                sleep(7.0)
            _, url, original, sources, _ = old[n]
            value, trail = base._one(url)
            check(digest(value) == digest(original), "Changed prior entry "+n)
            for k, source in sources.items():
                if source and source["observed_sha256"] != trail[k]["observed_sha256"]:
                    changed.append(n+" "+k)
        stats["changed_raw_same_facts"] = changed
        stats["replayed"] = len(keys)
    elif args.ccn:
        p.error("--ccn requires replay")
    print(json.dumps(stats))


if __name__ == "__main__":
    main()
