"""Berkeley Economics Fall 2026. Public registration margins, independent from schedule and early limits."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
import re
import time

from ..common import check, digest, source_record
from . import berkeley_sections as b
from .audit import progress, read

FILE = "berkeley_econ_current.json"


def _timetable():
    from university.policies import berkeley_econ
    rows = [r for r in berkeley_econ.sections() if r["level"] == "Undergraduate"]
    check(len(rows) == len({r["ccn"] for r in rows}) == 206 and
          Counter(r["component"] for r in rows) == {"LEC": 27, "DIS": 173, "IND": 1, "GRP": 5} and
          {r["term"] for r in rows} == {"2026-fall"}, "P61 undergraduates")
    return {r["ccn"]: r for r in rows}


def _targets(tt):
    return {n: b.BASE+"content/"+r["detail"].rsplit("/", 1)[-1]
            for n, r in tt.items() if r["component"] == "LEC"}


def _utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _source(s, t0):
    return {**s, "requested_utc": t0, "retrieved_utc": _utc(), "registrar_snapshot_at": None}


def _one(url):
    t0 = _utc()
    parent, raw, h = b.main_page(url)
    text = b.clean(h.select_one(".current-enrollment"))
    # Fail closed if the panel begins supplying an effective date not included in this version.
    check(not re.search(r"(?:as of|updated|effective|modified)\s*:?\s*(?:\w+\.? \d|\d)", text, re.I),
          "Timestamp in panel")
    src = _source(source_record(url, raw, parent), t0)
    child, aux = None, None
    if parent["associated_url"]:
        time.sleep(1.05)
        t1 = _utc()
        child, s = b.associated(parent)
        aux = _source(s, t1)
    return {"parent": parent, "associated": child}, {"parent": src, "associated": aux}


def collect(only=None):
    targets = _targets(_timetable())
    take = set(targets) if only is None else set(only)
    check(take and take <= set(targets), "Expected Economics lecture CCNs")
    d = {"school_id": "berkeley.edu", "term": "Fall 2026", "facts": {}, "sources": {}}
    for n, url in targets.items():
        if n not in take:
            continue
        if d["facts"]:
            time.sleep(1.05)
        d["facts"][n], d["sources"][n] = _one(url)
    return d

def _clock(minutes):
    return None if minutes is None else "%02d:%02d" % divmod(minutes, 60)


def _source_check(s, url, fact):
    a, z = (datetime.fromisoformat(s[k]) for k in ("requested_utc", "retrieved_utc"))
    check(a.tzinfo == z.tzinfo == timezone.utc and a <= z and s["registrar_snapshot_at"] is None,
          "Retrieval window")
    check(s["selected_sha256"] == digest(fact) and s["url"] == url and
          re.fullmatch(r"[a-f0-9]{64}", s["observed_sha256"]), "Public registration source")


def _align(v, prior):
    key = v["class_number"]
    b.validate_row(v)
    check(v["term"] == "Fall 2026", "Period")
    check(key == prior["ccn"] and v["course"] == prior["course"] and v["section"] == prior["section"]
          and v["kind"] == prior["component"], "P61 identity "+key)
    if v["kind"] == "LEC":
        check(v["units"] == prior["units"], "Credit "+key)
    clocks = [(a["days"], _clock(a["start"]), _clock(a["end"]), a["room"]) for a in v["meetings"]]
    old = [(prior["days"], prior["start"], prior["end"], prior["room"])]
    return clocks == old


def _inspect(d):
    tt = _timetable()
    targets = _targets(tt)
    claimed, report, summary = {}, [], []
    for key, f in d["facts"].items():
        parent, kids = f["parent"], f["associated"]
        source = d["sources"][key]
        check(parent["class_number"] == key and parent["url"] == targets[key], "Parent identity")
        _source_check(source["parent"], parent["url"], parent)
        if kids is not None:
            check(kids and parent["associated_url"], "Associated Sections")
            _source_check(source["associated"], parent["associated_url"], kids)
        else:
            check(source["associated"] is None and parent["associated_url"] is None, "No panel")
        prior_children = {k for k, p in tt.items() if p["course"] == parent["course"] and p["component"] == "DIS"}
        observed_children = {v["class_number"] for v in kids or []}
        for v in [parent, *(kids or [])]:
            code = v["class_number"]
            check(code not in claimed and code in tt and v["course"] == parent["course"], "Unique class "+code)
            claimed[code] = key
            p = tt[code]
            match = _align(v, p)
            src = source["parent" if v is parent else "associated"]
            prior = p["indexed"]
            capacity = p["nominal_ceiling"]
            report.append({"ccn": code, "course": v["course"], "component": v["kind"], "section": v["section"],
                           "parent": key, "same_time_and_room_as_department": match, "meetings": v["meetings"],
                           "displayed": {k: v[k] for k in b.NUMERIC}, "source": src["url"],
                           "retrieved_utc": src["retrieved_utc"], "requested_utc": src["requested_utc"],
                           "official_effective_at": None, "earlier_limit": p["historical_limit"],
                           "earlier_waitlist_limit": prior and prior["indexed_waitlist_max"],
                           "earlier_source": prior and prior["source"],
                           "earlier_index_age_months": prior and prior["age_months_approx"],
                           "room_ceiling_p61": capacity, "department_time_source": p["source"],
                           "nominal_room_above_limit": None if capacity is None else capacity-v["limit"],
                           "open_minus_limit_less_enrolled": v["open"]-v["limit"]+v["enrolled"],
                           "eligibility": None, "availability": None})
        summary.append({"course": parent["course"], "lecture_ccn": key, "units": parent["units"],
                        "limit": parent["limit"], "enrolled": parent["enrolled"],
                        "waitlisted": parent["waitlisted"], "waitlist_limit": parent["waitlist_limit"],
                        "open": parent["open"], "consent_required": parent["consent_required"],
                        "discussion_ccns": sorted(observed_children),
                        "discussion_counts": b.margins(parent, kids) if kids else None,
                        "missing_discussions": sorted(prior_children-observed_children),
                        "extra_discussions": sorted(observed_children-prior_children)})
    return report, summary

CHECKS = "berkeley_econ_checks.json"


def _reconcile(report, supplemental):
    children = {r["class_number"]: r for f in report["facts"].values() for r in f["associated"] or []}
    required = {ccn for ccn, row in children.items() if row["open"] < 0}
    check(supplemental["school_id"] == report["school_id"] and supplemental["term"] == report["term"] and
          required == set(supplemental["facts"]) == set(supplemental["sources"]) == {"21916", "24302", "21860"},
          "Independent anomalous child pages")
    for n, v in supplemental["facts"].items():
        _source_check(supplemental["sources"][n], children[n]["url"], v)
        check(v["url"] == children[n]["url"], "Child link")
        b.crosscheck(v, children[n])
        check(all(m["first"] == "2026-08-26" and m["last"] == "2026-12-11" for m in v["meetings"]), "Child dates")


def _totals(rows):
    return {k: sum(r["displayed"][k] for r in rows) for k in b.NUMERIC}


def _validated(d, supplement=None):
    tt = _timetable()
    check(d["school_id"] == "berkeley.edu" and d["term"] == "Fall 2026" and
          set(d["facts"]) == set(d["sources"]) == set(_targets(tt)), "Course coverage")
    report, summary = _inspect(d)
    extra = read(CHECKS) if supplement is None else supplement
    _reconcile(d, extra)
    check(len(report) == 200 and all(r["same_time_and_room_as_department"] for r in report),
          "Department and Class Search meetings")
    check(all(r["open_minus_limit_less_enrolled"] == 0 for r in report), "Signed seats")
    check(all(not r["missing_discussions"] and not r["extra_discussions"] for r in summary), "Discussion coverage")
    linked = [r for r in summary if r["discussion_counts"]]
    check(len(linked) == 21 and all(r["discussion_counts"]["child_sum_minus_parent"]["enrolled"] == 0
                                   for r in linked), "Parent and child enrollment")
    limits = {r["course"]: r["discussion_counts"]["child_sum_minus_parent"]["limit"] for r in linked}
    check({k: v for k, v in limits.items() if v} ==
          {"ECON C3": 19, "ECON 141": -1, "ECON 155A": -1, "ECON 174": 3, "ECON C181": 3},
          "Published capacity discrepancies")
    prior = [r for r in report if r["earlier_limit"] is not None]
    check(len(prior) == 38 and sum(x["earlier_limit"] != x["displayed"]["limit"] for x in prior) == 10 and
          all(x["earlier_waitlist_limit"] == x["displayed"]["waitlist_limit"] for x in prior),
          "Historical limit comparison")
    check({x["ccn"] for x in report if x["displayed"]["open"] < 0} == {"21902", "21916", "24302", "21860"},
          "Negative seats")
    ceilings = [x for x in report if x["room_ceiling_p61"] is not None]
    check(len(ceilings) == 191 and {r["ccn"] for r in ceilings if r["nominal_room_above_limit"] < 0}
          == {"21900", "26442"} and {r["ccn"] for r in ceilings if r["room_ceiling_p61"] < r["displayed"]["enrolled"]}
          == {"21860"}, "Room screening")
    lecture = _totals([r for r in report if r["component"] == "LEC"])
    discussion = _totals([r for r in report if r["component"] == "DIS"])
    check(list(lecture.values()) == [334, 5431, 5765, 0, 1851] and
          list(discussion.values()) == [288, 4507, 4795, 0, 1740], "Displayed totals")
    indicated = sum(r["enrolled"]*r["units"] for r in summary)
    check(indicated == 21589, "Lecture quantity times displayed course units")
    overview = {"term": d["term"], "undergraduate_level_lectures": 27,
                "lectures_with_linked_discussions": len(linked), "discussions": 173,
                "primary_enrollment_instances": lecture["enrolled"], "enrollment_times_course_units": int(indicated),
                "lectures": lecture, "discussion_detail_not_additive": discussion,
                "earlier_capacity_pairs": 38, "earlier_capacity_differences": 10,
                "observed_negative_open": 4, "independently_rechecked_negative_discussions": 3,
                "lecture_or_discussion_nominal_room_margins": 191, "not_included_grp_ind": 6,
                "retrieval_start_utc": min(x["requested_utc"] for x in report),
                "retrieval_end_utc": max(x["retrieved_utc"] for x in report),
                "registrar_effective_utc": None, "unique_students": None}
    return report, summary, overview


def validate(d, supplement=None):
    return [_validated(d, supplement)[-1]]


def class_rows():
    """One row per public CCN. Meeting dates on 3 exceptional children from their own pages."""
    extra = read(CHECKS)
    rows = _validated(read(FILE), extra)[0]
    for row in rows:
        ccn = row["ccn"]
        own = extra["facts"].get(ccn)
        row["independent_check"] = extra["sources"].get(ccn)
        if own:
            row["meetings"] = own["meetings"]
    return rows


def course_rows():
    """Count students once per parent, with separate component reconciliation."""
    return _validated(read(FILE))[1]


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "berkeley_econ_registration_reconciliation", FILE,
                        "different_snapshots_no_person_level_demand_real_time_access_or_unconditional_capacity")


def _replay(old, keys):
    fresh = collect(only=keys)
    changed = []
    for key in keys:
        check(old["facts"][key] == fresh["facts"][key], "Public registration changed "+key)
        for k, v in fresh["sources"][key].items():
            if v and v["observed_sha256"] != old["sources"][key][k]["observed_sha256"]:
                changed.append(key+" "+k)
    extra = read(CHECKS)
    checked = []
    for n, v in extra["facts"].items():
        if any(n in {x["class_number"] for x in old["facts"][k]["associated"] or []} for k in keys):
            time.sleep(1.05)
            row, raw, _ = b.main_page(v["url"])
            check(row == v, "Public child changed "+n)
            checked.append(n)
            if source_record(v["url"], raw, row)["observed_sha256"] != extra["sources"][n]["observed_sha256"]:
                changed.append(n)
    return {"lectures_read": len(keys), "individual_children_read": checked, "same_facts_different_bytes": changed}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("check", "replay"))
    p.add_argument("--lecture", action="append", help="Only re-read these lecture CCNs and attached tables")
    args = p.parse_args()
    d = read(FILE)
    result = validate(d)[0]
    if args.mode == "replay":
        result["replay"] = _replay(d, set(args.lecture or d["facts"]))
    elif args.lecture:
        p.error("--lecture is a replay filter")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
