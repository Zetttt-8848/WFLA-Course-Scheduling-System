"""Berkeley shared DATA labs. Never schedule a 999 registration as an actual lab meeting."""
from __future__ import annotations

from time import sleep
from urllib.parse import urljoin

from ..common import check, digest, source_record
from . import berkeley_sections as b
from .audit import cli, progress, read

FILE = "berkeley_data.json"
GROUPS = {"spring-data-c8": "Spring 2026", "fall-data-c8": "Fall 2026", "fall-data-c88c": "Fall 2026"}
ALIAS = "fall-stat-c8"
ROOT = b.BASE + "content/2026-"
META = {
    "school_id": "berkeley.edu", "source": "UC Berkeley Class Search",
    "selection": "DATA C8 Spring and Fall 2026, DATA C88C Fall 2026, lectures 001/002 and all linked 999L entries. Follow the Fall STAT C8 alias.",
    "fields": "Public Class Notes, Enrollment, lecture modes and time ranges, Associated Sections in both directions.",
    "unit": "A lecture registration also appears in one common 999L entry per course and term. Never add these levels.",
    "missing": ["actual small-group lab signups and attendance", "cross-course intersections", "student identity or major",
                "census date", "teacher availability", "physical capacity", "current eligibility"],
}


def rules(h, group):
    note = b.clean(h.select_one("#section-class-notes"))
    for phrase in ("All students will enroll in a 999 lab on CalCentral", "All students enrolled in either Lec 001 or Lec 002",
                   "Students enrolled in Lec 001 should plan to attend in-person at the scheduled time",
                   "attend lecture online at the scheduled time, or watch the recorded lecture",
                   "These students cannot attend lecture in-person", "during the first week of classes",
                   "course conflict with the regular final exam time", "due to a DSP accommodation"):
        check(phrase in note, group + " " + phrase)
    result = {"first_week_002_cannot_attend_regular_001": True, "recording_option_002": True,
              "post_registration_in_person_lab_required": True, "alternate_final_restricted_to": ["course_conflict", "DSP_accommodation"]}
    if group == "fall-data-c88c":
        for phrase in ("closed for Fall 2026 unless you took CS 61A midterm 1", "CS/EECS/ECE majors",
                       "should enroll in CS 61A instead", "does allow for time conflicts with enrollment",
                       "various times Tuesday through Friday", "Wednesday of finals week from 11:30am-2:30pm",
                       "alternate final exam immediately after from 3-6pm"):
            check(phrase in note, group + " " + phrase)
        return {**result, "initial_reservation_001": None, "closed_except": "took_CS_61A_midterm_1",
                "advisory_prefer_CS61A": ["CS", "EECS", "ECE", "planning_upper_division_CS"],
                "registration_allows_time_conflicts": True, "possible_lab_days": "TWRF", "lab_hours": None,
                "final_exam": [["finals_week_W", 690, 870], ["finals_week_W", 900, 1080]]}
    check("does not allow enrollment with time conflicts" in note and
          "12pm or later on Wednesdays, throughout the day on Thursdays, or Friday mornings" in note, "Data 8")
    result.update({"registration_allows_time_conflicts": False, "closed_except": "none",
                   "possible_lab_days": "WRF", "wednesday_from": 720, "friday_morning_only": True})
    if group == "spring-data-c8":
        for phrase in ("is now closed", "initially be reserved for new first-year students (1-2 Terms in Attendance",
                       "2-hour in-person lab section", "Tuesday, 5/12 from 7:00-10:00pm", "Wednesday 5/13 from 8:00am-11:00am"):
            check(phrase in note, group + " " + phrase)
        return {**result, "initial_reservation_001": "new_first_year_terms_1_2", "lab_hours": 2,
                "final_exam": [["2026-05-12", 1140, 1320], ["2026-05-13", 480, 660]]}
    for phrase in ("closed for Fall 2026", "initially be reserved for new Fa26 incoming students",
                   "Tuesday of finals week from 11:30am-2:30pm", "alternate final exam immediately after from 3-6pm"):
        check(phrase in note, group + " " + phrase)
    return {**result, "initial_reservation_001": "new_fall_2026_incoming", "lab_hours": None,
            "final_exam": [["finals_week_T", 690, 870], ["finals_week_T", 900, 1080]]}


def address(group, section):
    return ROOT + group + "-" + section + "-lec-" + section


def course_mode(row):
    mode = row["mode"]
    for suffix in (" Time Conflict Enrollment Allowed", " This class is audio and/or visually recorded"):
        mode = mode.split(suffix)[0]
    return {**row, "mode": mode, "mode_display": row["mode"]}


def collect():
    f, sources = {}, {}

    def capture(key, url, group=None):
        row, raw, h = b.main_page(url)
        data = f[key] = {"class": course_mode(row)}
        if group:
            data["rules"] = rules(h, group)
            data["also_offered_as"] = sorted(urljoin(url, a["href"]) for a in h.select(".current-enrollment a[href]")
                                             if b.clean(a) in ("DATA C8", "DATA C88C", "STAT C8"))
        sources[key] = source_record(url, raw, data)
        sleep(.8)
        panel = key + " panel"
        f[panel], sources[panel] = b.associated(row)
        sleep(.8)

    for group in GROUPS:
        for section in ("001", "002"):
            capture(group + "-" + section, address(group, section), group)
        lab, = f[group + "-001 panel"]
        capture(group + "-999L", lab["url"])
    alias = address(ALIAS, "001")
    check(alias in f["fall-data-c8-001"]["also_offered_as"], "STAT C8 alias")
    capture(ALIAS, alias)
    return {**META, "facts": f, "sources": sources, "controls": controls(f)}

def verify_aggregate(row):
    b.validate_row(row)
    check(row["limit"] - row["enrolled"] == row["open"], "Open-seat arithmetic")


def strip_unassigned(row):
    return {**row, "meetings": [m for m in row["meetings"] if any(m[k] is not None for k in ("days", "start", "end", "room"))]}


def controls(f):
    out, seen = {}, set()
    for group, term in GROUPS.items():
        keys = [group + "-" + s for s in ("001", "002", "999L")]
        a, z, shared = (f[k]["class"] for k in keys)
        check(a["mode"] == "In-Person Instruction" and z["mode"] == "Online", "Instruction modes")
        check(f[keys[0]]["rules"] == f[keys[1]]["rules"], "Common notes")
        check([r["section"] for r in (a, z, shared)] == ["001", "002", "999L"] and
              [r["kind"] for r in (a, z, shared)] == ["LEC", "LEC", "LAB"], "Linked class types")
        check(len(a["meetings"]) == len(z["meetings"]) == 1 and all(
            a["meetings"][0][k] == z["meetings"][0][k] and a["meetings"][0][k] is not None
            for k in ("days", "start", "end", "first", "last")), "Simultaneous modes")
        check(not strip_unassigned(shared)["meetings"], "Unscheduled shared lab")
        for r in (a, z, shared):
            verify_aggregate(r)
            check(r["course"] == ("DATA C88C" if group.endswith("c88c") else "DATA C8")
                  and r["term"] == term and r["class_number"] not in seen, "Course and term")
            seen.add(r["class_number"])
        for key in keys[:2]:
            lab, = f[key + " panel"]
            check(lab["url"] == shared["url"], "Linked 999L")
            b.crosscheck(strip_unassigned(shared), lab)
        rev = f[keys[-1] + " panel"]
        check(len(rev) == 2, "Shared reverse association")
        for row in (a, z):
            linked, = [x for x in rev if x["class_number"] == row["class_number"]]
            b.crosscheck(row, course_mode(linked))
        delta = {k: a[k] + z[k] - shared[k] for k in b.NUMERIC}
        check(not delta["enrolled"], "Aggregate enrollment")
        out[group] = {"lecture_sum_minus_shared": delta, "lecture_counted_once": a["enrolled"] + z["enrolled"],
                      "sum_of_lecture_limits": a["limit"] + z["limit"], "shared_placeholder_limit": shared["limit"],
                      "lecture_above_reported_limit": [r["class_number"] for r in (a, z) if r["open"] < 0],
                      "actual_lab_times": None}
    alias, = f[ALIAS + " panel"]
    for row in [f[ALIAS]["class"], alias]:
        verify_aggregate(row)
        check(row["course"] == "STAT C8" and row["term"] == "Fall 2026" and row["class_number"] not in seen
              and row["enrolled"] == row["limit"] == 0, "Alias scope")
        seen.add(row["class_number"])
    return {"by_group": out, "unique_class_numbers": len(seen), "actual_cross_course_intersection": None}


def validate(d):
    check(all(d[k] == v for k, v in META.items()), "Study scope")
    f, sources = d["facts"], d["sources"]
    urls = {ALIAS: address(ALIAS, "001")}
    for group in GROUPS:
        for section in ("001", "002"):
            urls[group + "-" + section] = address(group, section)
        urls[group + "-999L"] = f[group + "-001 panel"][0]["url"]
    for key, url in list(urls.items()):
        check(f[key]["class"]["url"] == url, "Class address")
        urls[key + " panel"] = f[key]["class"]["associated_url"]
    check(urls[ALIAS] in f["fall-data-c8-001"]["also_offered_as"] and set(f) == set(sources) == set(urls), "Scope")
    for key, url in urls.items():
        check(sources[key]["url"] == url and sources[key]["selected_sha256"] == digest(f[key]), "Source " + key)
    check(controls(f) == d["controls"], "Reconciliation")
    return [{"term": term, "course": f[group + "-001"]["class"]["course"], "lectures": 2, "shared_999L": 1,
             "lecture_registrations": d["controls"]["by_group"][group]["lecture_counted_once"],
             "actual_lab_signups": None} for group, term in GROUPS.items()]

def registration_options():
    """A lecture mode plus one shared registration marker. No actual lab section has been scheduled."""
    d = read(FILE)
    validate(d)
    f = d["facts"]
    for group in GROUPS:
        marker = f[group + "-999L"]["class"]
        for sec in ("001", "002"):
            data = f[group + "-" + sec]
            yield {"school_id": META["school_id"], "group": group, "lecture": data["class"], "rules": data["rules"],
                   "shared_registration": marker, "actual_lab": None, "schedule_complete": False,
                   "effective_capacity": None, "eligible": None}


def review(lecture_number, *, initial_request=False, first_year=None, attendance_terms=None,
           new_fall_2026=None, program=None, time_conflict=None):
    """Check only the published phase-specific notes. Never issue a registration decision."""
    for flag in (first_year, new_fall_2026, time_conflict):
        check(flag is None or type(flag) is bool, "Optional flags must be bool or None")
    check(type(initial_request) is bool and (attendance_terms is None or
          (type(attendance_terms) is int and attendance_terms > 0)), "Request timing or terms")
    found = [r for r in registration_options() if r["lecture"]["class_number"] == lecture_number]
    check(len(found) == 1, "Unknown lecture")
    item, = found
    rules = item["rules"]
    hold, missing, advice = [], ["in_person_lab_signup_and_meeting"], []
    if time_conflict is None:
        missing.append("time_conflict_status")
    elif time_conflict:
        if rules["registration_allows_time_conflicts"]:
            advice.append("permitted_at_registration_only")
        else:
            hold.append("time_conflict_not_allowed")
    if initial_request and item["lecture"]["section"] == "001":
        if item["group"] == "spring-data-c8":
            if first_year is False or (attendance_terms is not None and attendance_terms > 2):
                hold.append("initial_reservation_first_year_terms_1_2")
            elif first_year is None or attendance_terms is None:
                missing.append("first_year_and_terms")
        if item["group"] == "fall-data-c8":
            if new_fall_2026 is False:
                hold.append("initial_reservation_new_fall_2026")
            elif new_fall_2026 is None:
                missing.append("fall_2026_incoming_status")
    if item["group"] == "fall-data-c88c" and program in rules["advisory_prefer_CS61A"]:
        advice.append("CS_61A_recommended_instead")
    return {"blocked_by_examined_rules": hold, "unknown": missing, "advisory": advice,
            "snapshot_closed_except": rules["closed_except"], "registration_authorized": None,
            "schedule_complete": False}


def progress_rows():
    d = read(FILE)
    for stat in validate(d):
        name = "berkeley_data_shared_lab_" + stat["course"].lower().replace(" ", "_")
        yield from progress(d, [stat], name, FILE, "historical_shared_999L_registration_no_actual_lab_signups")


if __name__ == "__main__":
    cli(FILE, validate, collect)
