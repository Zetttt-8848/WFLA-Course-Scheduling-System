"""Cross-check Fall 2026 UCSD Math course announcements against P50 component IDs.

Clock provenance distinguishes a displayed event, a lecture window, a default
template and unresolved meridiem. The examples do not create booking packages.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path

from . import load_profiles, teaching_dates, torrey_math as m

CHECKED = "2026-12-26"
_SITES = {
    "100A": "https://mathweb.ucsd.edu/~cpopescu/Fall2026/100A/100A.html",
    "104A": "https://mathweb.ucsd.edu/~cpopescu/Fall2026/104A/104A.html",
    "140A": "https://mathweb.ucsd.edu/~bseward/140a_fall26/",
    "142A": "https://mathweb.ucsd.edu/~jeggers/math142a/",
    "184": "https://cseweb.ucsd.edu/~dakane/Math184/",
    "188": "https://mathweb.ucsd.edu/~ssam/188/",
}
SENATE = ("https://senate.ucsd.edu/operating-procedures/educational-policies/courses/"
          "epc-policies-on-courses/policy-exams-including-midterms-final-exams-and-religious-accommodations-for-exams/")
# P50 Sect. ID, course, group, page, days, clocks, building and room, independently
# described DI subset. 142A instructors.html gives LE starts only and repeats 002.
_LINKS = (
    (1759,"100A",2,8,"TR","11:00","12:20","APM","B402A",
     ((1762,"M",14,"APM","2301"),(1763,"M",15,"APM","2301"))),
    (1778,"104A",1,9,"TR","09:30","10:50","APM","2402",((1779,"W",17,"WLH","2114"),)),
    (1800,"140A",1,10,"TR","14:00","15:20","PETER","103",
     ((1802,"W",17,"HSS","2154"),(1803,"W",18,"HSS","2154"))),
    (1806,"142A",1,10,"MWF","11:00","11:50","PETER","102",()),
    (1807,"142A",2,10,"MWF","12:00","12:50","PETER","103",()),
    (1808,"142A",3,10,"MWF","12:00","12:50","PETER","102",()),
    (1866,"184",1,12,"MWF","11:00","11:50","CENTR","113",
     ((1867,"F",15,"APM","6414"),(1868,"F",16,"APM","6414"))),
    (1884,"188",1,12,"MWF","09:00","09:50","COA","121",((1885,"T",8,"WLH","2208"),)),
)


def components():
    """One row per matched component. Only clock and room, not CCN, are cross-source."""
    calendar = load_profiles()["ucsd.edu"]
    for sid, code, group, page, days, start, end, bldg, room, discussions in _LINKS:
        group_code = f"{group:03}"
        source = _SITES[code]
        detail = source + {"142A":"instructors.html", "184":"Syllabus.pdf#page=1"}.get(code, "")
        base = dict(school_id="ucsd.edu", term="2026-fall", course="MATH "+code, group=group_code,
                    source=detail, site=source, schedule=m.URL+"#page="+str(page), checked=CHECKED,
                    calendar=m.CALENDAR, source_revision=m.VERSION, registration_package=None,
                    room_available=None, section_limit=None, seat_available=None)
        yield dict(base, id=f"{sid:08}", section=f"{group_code}-000-LE", component="LE",
                   days=days, start=start, end=end, building=bldg, room=room,
                   projected_dates=teaching_dates(calendar, days), parent_id=None,
                   clock_check={"142A":"start_only", "184":"meridiem_and_end_differ",
                                "188":"explicit"}.get(code,"timetable_meridiem"),
                   site_group_if_printed=("002" if sid == 1808 else group_code) if code == "142A" else None,
                   group_conflict=sid == 1808, attendance_required=True if code in ("100A","104A","140A") else None,
                   course_site_choice=None)
        for number,(dsid, ddays, hour, dbuilding, droom) in enumerate(discussions,1):
            yield dict(base,id=f"{dsid:08}", section=f"{group_code}-{number:03}-DI", component="DI",
                       days=ddays, start=f"{hour:02}:00", end=f"{hour:02}:50", building=dbuilding,
                       room=droom, projected_dates=teaching_dates(calendar, ddays), parent_id=f"{sid:08}",
                       clock_check="timetable_meridiem" if code == "100A" else "explicit",
                       site_group_if_printed=None, group_conflict=False, attendance_required=None,
                       course_site_choice="attend_either_discussion" if code == "184" else None)


def assessments():
    """One row per announcement, regardless of number of affected lecture groups."""
    sections = [r for r in components() if r["component"] == "LE"]
    for code in _SITES:
        lectures = [r for r in sections if r["course"] == "MATH "+code]
        parents = tuple(r["id"] for r in lectures)
        source = _SITES[code] + {"142A":"calendar.html","184":"Syllabus.pdf#page=1"}.get(code,"")
        shared = dict(school_id="ucsd.edu", term="2026-fall", course="MATH "+code,
                      candidate_parents=parents, group_review=any(r["group_conflict"] for r in lectures),
                      source=source, checked=CHECKED, confirmed_occurrence=None)
        for d in {"100A":("10-20","11-24"), "104A":("10-22","11-19"),
                  "140A":("10-22","11-19"), "142A":("10-22","11-19"),
                  "184":("10-14","10-28","11-18"), "188":("10-26","11-18")}[code]:
            lecture = lectures[0]
            at_lecture = code in {"100A", "104A", "184"}
            stated_room = code in {"100A", "104A"}
            start, end = ((lecture["start"],lecture["end"]) if at_lecture else
                          ("20:00","21:00") if code == "142A" else (None,None))
            basis = ("paired_lecture_clock" if stated_room else "in_class_window" if code == "184"
                     else "published" if code == "142A" else "date_only")
            yield dict(shared, date="2026-"+d, role="midterm", start=start, end=end, clock_basis=basis,
                       raw_clock=None, building=lecture["building"] if stated_room else None,
                       room=lecture["room"] if stated_room else None,
                       use_existing_lecture_window=at_lecture,
                       p50_mi_end="21:20" if code == "142A" else None)
        # Keep unsuffixed start/end strings on the source side. General scheduling
        # rules in a different release are not used to invent a published AM/PM.
        day, start, end, raw = {
            "100A": ("09",None,None,"11:30-2:30"),
            "104A": ("10",None,None,"8:00-11:00"),
            "140A": ("10","15:00","18:00","3:00-6:00 pm"),
            "142A": ("05","15:00","18:00","3:00pm-6:00pm"),
            "184": ("08","11:30","14:30","11:30-2:30pm"),
            "188": ("09","08:00","11:00","8-11AM"),
        }[code]
        in_listed_room = code in {"100A","104A"}
        yield dict(shared, date="2026-12-"+day, role="final", start=start, end=end,
                   clock_basis="meridiem_missing" if not start else "three_hour_span" if code == "184" else "published",
                   raw_clock=raw, building=lectures[0]["building"] if in_listed_room else None,
                   room=lectures[0]["room"] if in_listed_room else None, use_existing_lecture_window=False,
                   p50_mi_end=None)


def mode_changes():
    yield dict(id="00001866", course="MATH 184", term="2026-fall", date="2026-11-25",
               delivery="online", site=_SITES["184"], confirmed_time=None,
               replaces_ordinary_in_person_plan=True, physical_room_release=None)


def shared_teaching():
    """A matching faculty credit is evidence of reuse, not of availability anywhere else."""
    rows = {r["course"]:r for r in components() if r["component"] == "LE" and r["course"] in
            {"MATH 100A","MATH 104A"}}
    a,b = rows["MATH 104A"],rows["MATH 100A"]
    dates = sorted(set(a["projected_dates"]) & set(b["projected_dates"]))
    return dict(term="2026-fall", from_id=a["id"], to_id=b["id"], dates=dates,
                from_room=(a["building"],a["room"]), to_room=(b["building"],b["room"]),
                nominal_gap_minutes=10, transfer_minutes=None, availability=None, actual_attendance=None,
                basis="same_faculty_credit_on_two_course_sites", sources=[a["source"], b["source"]])


def check(path):
    actual = {r["id"]:r for r in m.sections(path,screened=True)}
    selected = list(components())
    for item in selected:
        observed = actual[item["id"]]
        if any(observed[k] != item[k] for k in ("course","component","section","group","days","start",
                                                "end","building","room","projected_dates")):
            raise ValueError("Verify department match")
    changes = list(mode_changes())
    for item in changes:
        if item["date"] not in actual[item["id"]]["projected_dates"]:
            raise ValueError("Mode change without a corresponding date")
    mi = {(r["parent_id"],r["date"]):(r["start"],r["end"]) for r in m.dated_meetings(path)
          if r["course"] == "MATH 142A" and r["parent_status"] != "canceled"}
    site = {(parent,r["date"]):(r["start"],r["p50_mi_end"])
            for r in assessments() if r["p50_mi_end"] for parent in r["candidate_parents"]}
    if site != mi:
        raise ValueError("142A department MI dates changed")
    return dict(checked_component_ids=len(selected), checked_parent_mi_end_discrepancies=len(mi),
                verified_booking_links=None, checked_mode_replacements=len(changes))


def summary():
    rows = list(components())
    events = list(assessments())
    return dict(checked=CHECKED, lectures=sum(r["component"] == "LE" for r in rows),
                discussions=sum(r["component"] == "DI" for r in rows),
                courses=len({r["course"] for r in rows}), events=dict(Counter(r["role"] for r in events)),
                clock_provenance=dict(Counter(r["clock_basis"] for r in events)),
                group_review_ids=[r["id"] for r in rows if r["group_conflict"]],
                shared_credit_projected_transfers=len(shared_teaching()["dates"]),
                posted_mode_changes=list(mode_changes()), senate=SENATE, senate_revision="2026-02-23",
                confirmed_booking_links=None)


def progress_rows():
    yield dict(school_id="ucsd.edu", term="2026-fall", scenario_id="math_course_site_exceptions",
               run_id="torrey-classes-v1-20261226", evidence_type="real_partial", status="reference_only",
               artifact_path="university/policies/TORREY_CLASSES.md",
               blocker="group_meridiem_and_exam_duration_discrepancies", coverage=summary())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    result = summary()
    if args.csv:
        result["check"] = check(args.csv)
    print(json.dumps(result, indent=2))
