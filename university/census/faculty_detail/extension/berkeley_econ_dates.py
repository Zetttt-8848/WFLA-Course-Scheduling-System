"""Read linked public discussion pages to add their own date ranges to Fall 2026 Economics."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date, timedelta
import json
import time

from ..common import check, digest, source_record
from . import berkeley_econ_current as source
from . import berkeley_sections as pages
from .audit import progress, read

FILE = "berkeley_econ_dates.json"
INTERVAL = 6.0


def _targets():
    panel = read(source.FILE)["facts"]
    checked = set(read(source.CHECKS)["facts"])
    return {c["class_number"]: c for f in panel.values() for c in f["associated"] or []
            if c["class_number"] not in checked}


def _check(n, target, fact, trail):
    pages.validate_row(fact)
    pages.crosscheck(fact, target)
    check(fact["class_number"] == n and fact["url"] == target["url"] and fact["kind"] == "DIS",
          "Individual identity " + n)
    source._source_check(trail, target["url"], fact)


def collect(only=None):
    targets = _targets()
    selected = set(targets) if only is None else set(only)
    check(selected and selected <= set(targets), "Expected new discussion CCNs")
    data = {"school_id": "berkeley.edu", "term": "Fall 2026", "facts": {}, "sources": {}}
    for n, target in targets.items():
        if n not in selected:
            continue
        if data["facts"]:
            time.sleep(INTERVAL)
        t0 = source._utc()
        fact, raw, _ = pages.main_page(target["url"])
        trail = source._source(source_record(target["url"], raw, fact), t0)
        _check(n, target, fact, trail)
        data["facts"][n] = fact
        data["sources"][n] = trail
    return data


def _rows(d):
    targets = _targets()
    check(d["term"] == "Fall 2026" and d["school_id"] == "berkeley.edu" and
          set(d["facts"]) == set(d["sources"]) == set(targets) and len(targets) == 170, "New detail pages")
    rows = source.class_rows()
    for r in rows:
        n = r["ccn"]
        if n in targets:
            f, trail = d["facts"][n], d["sources"][n]
            _check(n, targets[n], f, trail)
            r["meetings"] = f["meetings"]
            r["independent_check"] = trail
        r["calendar_source"] = (r["independent_check"] or {"url": r["source"]})["url"]
        r["calendar_retrieved_utc"] = (r["independent_check"] or r)["retrieved_utc"]
        r["range_available"] = all(m["first"] and m["last"] for m in r["meetings"])
    check(len(set(r["calendar_source"] for r in rows)) == len(rows) == 200, "Distinct detail pages")
    return rows


def range_days(meeting):
    """Nominal weekdays within the displayed range. No holiday or exception inference."""
    if not all(meeting[k] for k in ("days", "first", "last")):
        return None
    start, end = (date.fromisoformat(meeting[k]) for k in ("first", "last"))
    check(start <= end and (end-start).days < 365, "Term bounds")
    return tuple(d.isoformat() for d in (start+timedelta(days=i) for i in range((end-start).days+1))
                 if "MTWRFSU"[d.weekday()] in meeting["days"])


def _project(d, rows):
    """Compare the 170 newly checked sections with the original regular-term projection."""
    from university.policies import load_profiles
    profile = load_profiles()["berkeley.edu"]["calendar"]
    check((profile["first"], profile["last"]) == ("2026-08-26", "2026-12-04") and
          not (profile["overrides"] or profile["windows"] or profile["subterms"]), "Regular term v1")
    active = {day for day in range_days({**profile, "days": "MTWRF"})
              if not any(p["first"] <= day <= p["last"] for p in profile["breaks"])}
    original, updated, calendar_excess = set(), set(), set()
    panel = _targets()
    for r in rows:
        n = r["ccn"]
        if n not in d["facts"]:
            continue
        old, = panel[n]["meetings"]
        new, = r["meetings"]
        check(old["first"] is old["last"] is None and range_days(new), "Calendar coverage")
        for group, item, days in ((original, old, range_days({**old, "first": profile["first"], "last": profile["last"]})),
                                  (updated, new, range_days(new))):
            for day in days:
                if day not in active:
                    if group is updated and day > profile["last"]:
                        calendar_excess.add((n, day))
                    continue
                finish = item["end"]+int(item["end"] % 60 in (29, 59))
                start = item["start"]+int(item["room"] != "Internet/Online")*10
                group.add((n, day, item["start"], start, finish, item["room"]))
    return {"projection_v1": len(original), "projection_with_checked_ranges": len(updated),
            "v1_event_sha256": digest(sorted(original)), "updated_event_sha256": digest(sorted(updated)),
            "removed_events": len(original-updated), "added_events": len(updated-original),
            "changed_sections": len({e[0] for e in original ^ updated}),
            "nominal_occurrences_beyond_regular_term_not_counted": len(calendar_excess)}


def compare_v1():
    d = read(FILE)
    return _project(d, _rows(d))


def validate(d):
    rows = _rows(d)
    dates = Counter((m["first"], m["last"]) for r in rows for m in r["meetings"])
    counts = {str(pair): n for pair, n in sorted(dates.items(), key=lambda z: str(z[0]))}
    return [{"term": d["term"], "additional_discussion_pages": len(d["facts"]),
             "checked_against_association": len(d["facts"])+3,
             "complete_discussion_ranges": sum(r["range_available"] for r in rows if r["component"] == "DIS"),
             "complete_lecture_ranges": sum(r["range_available"] for r in rows if r["component"] == "LEC"),
             "displayed_ranges": counts,
             "missing_days_or_ranges": sum(range_days(m) is None for r in rows for m in r["meetings"]),
             "start_utc": min(s["requested_utc"] for s in d["sources"].values()),
             "end_utc": max(s["retrieved_utc"] for s in d["sources"].values()),
             "registrar_effective_at": None, "actual_instruction_dates": None, **_project(d, rows)}]


def class_rows():
    return _rows(read(FILE))


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "berkeley_econ_discussion_dates", FILE,
                        "calendar_ranges_only_no_special_dates_or_exceptions")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("check", "replay"))
    p.add_argument("--ccn", action="append", help="Only replay these additional discussion pages")
    args = p.parse_args()
    d = read(FILE)
    result = validate(d)[0]
    if args.mode == "replay":
        fresh = collect(only=args.ccn)
        difference = []
        for n, f in fresh["facts"].items():
            check(digest(d["facts"][n]) == digest(f), "Public child changed " + n)
            if fresh["sources"][n]["observed_sha256"] != d["sources"][n]["observed_sha256"]:
                difference.append(n)
        result["read"] = len(fresh["facts"])
        result["changed_raw_same_selected"] = difference
    elif args.ccn:
        p.error("--ccn is a replay filter")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
