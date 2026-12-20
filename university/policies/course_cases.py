"""Fall 2026 teaching evidence in seven partial cases. Named dates and weekly slots stay distinct."""
from collections import Counter
from datetime import date, datetime
import json
from pathlib import Path

from . import _clock, _days


DATA = Path(__file__).with_name("course-cases.json")
BC, CMU, UT = "bc.edu", "cmu.edu", "utexas.edu"
VU, UVA, HU, UW = "vanderbilt.edu", "virginia.edu", "harvard.edu", "wisc.edu"
SCHOOLS = (BC, CMU, UT, VU, UVA, HU, UW)
UG = {BC: "catalog_section", CMU: "computer_science_bs", UT: "undergraduate_plan",
      VU: "undergraduate_english_page", HU: "undergraduate_cs_advising",
      UW: "registrar_course_band"}
ZONES = {sid: "America/Chicago" if sid in (UT, VU, UW) else "America/New_York" for sid in SCHOOLS}


def metadata(school):
    data = json.loads(DATA.read_text(encoding="utf8"))
    if data["term"] != "2026-fall" or set(data["schools"]) != set(SCHOOLS):
        raise ValueError("Check term or schools")
    return dict(data["schools"][school], school_id=school, term=data["term"],
                retrieved=data["retrieved"], fields=data["fields"], event_fields=data["event_fields"],
                deadline_fields=data["deadline_fields"])


def _facts(meta, course):
    sid = meta["school_id"]
    label = {("cmu.edu", "15-122"): "intro", ("cmu.edu", "15-213"): "system"}.get((sid, course), "main")
    source = meta["sources"][label]
    central = sid == UVA and course == "KICH 1010/5101"
    return dict(school_id=sid, term=meta["term"], source=source,
                edition=meta["index_edition"], retrieved=meta["retrieved"],
                timezone="America/Chicago" if central else ZONES[sid],
                ug_basis=UG.get(sid), ug_source=meta["sources"].get("ug", source) if sid in UG else None,
                section_max=None, seat_available=None, room_capacity=None,
                verified_eligibility=None, common_seat_pool=None)


def _validate(slot):
    if slot["start"] is not None and slot["end"] is not None:
        _clock(slot["start"], slot["end"])
    if slot["days"]:
        _days(slot["days"])


def events(school):
    """Includes assessments and presentation windows, even where an end time is unavailable."""
    meta = metadata(school)
    for index, values in enumerate(meta["events"], 1):
        if len(values) != len(meta["event_fields"]):
            raise ValueError("Check event row")
        row = dict(zip(meta["event_fields"], values))
        row.update(_facts(meta, row["course"]))
        on = date.fromisoformat(row["date"])
        if on.year != 2026 or on.month < 8:
            raise ValueError("Check event term")
        row.update(days="MTWRFSU"[on.weekday()], event_index=index, first=on.isoformat(),
                   last=on.isoformat(), date_basis="explicit", pattern="one_date")
        if row["basis"] == "live_page_only":
            row["source"] = meta["sources"]["live"]
        if row["basis"] == "both_sources":
            row["secondary_source"] = meta["sources"]["final"]
        _validate(row)
        yield row


def deadlines():
    """Release and due instants are not attendance windows."""
    meta = metadata(HU)
    for item in meta["deadlines"]:
        record = dict(zip(meta["deadline_fields"], item))
        due = datetime.fromisoformat(record["due"])
        if due.tzinfo is None or (record["release"] and datetime.fromisoformat(record["release"]) > due):
            raise ValueError("Check deadline")
        yield dict(record, school_id=HU, term=meta["term"], course="CS 50", retrieved=meta["retrieved"],
                   source=meta["sources"]["main"], timezone=ZONES[HU])


def _weekly(meta):
    sid = meta["school_id"]
    for index, values in enumerate(meta["rows"], 1):
        if not 7 <= len(values) <= len(meta["fields"]):
            raise ValueError("Check row fields")
        row = dict.fromkeys(meta["fields"])
        row.update(zip(meta["fields"], values))
        key = row["course"]
        row.update(_facts(meta, key))
        row.update(first=None, last=None, date_basis=None, pattern="weekly", row=index, warning=None,
                   registration_key=None, attendance_group=None, alias=None, linked_sections=None)
        rules = meta["rules"]
        if sid == UT:
            row.update(registration_key=row["section"], credits=rules["credits"],
                       attendance_group="M 408D " + row["section"], linked_sections="same_unique_number")
        elif sid == BC:
            row.update(credits=rules["credits"], status=rules["status"],
                       prerequisite_any=rules["prerequisite_any"], public_section_label="MKTG1021" + row["section"])
        elif sid == VU:
            row.update(english_credit=rules["english_credit"],
                       mhs_concentrations=rules["mhs_elective"].get(key, {}).get(row["section"]),
                       public_section_label=key + "." + row["section"])
        elif sid == CMU:
            row.update(units=12)
            if key == "15-213":
                row.update(alias="15-513", warning="other_level_shared_lecture")
            elif key == "15-210":
                row.update(secondary_source=meta["sources"]["live"])
        elif sid == UVA and key == "KICH 1010/5101":
            row.update(online=True, warning="central_zone_online_dual_code_unresolved")
        elif sid == UW:
            heading = str(row["heading"])
            row.update(requirement=rules["requirements_by_heading"].get(heading),
                       alias=rules["cross_listing"].get(heading), meets_with=rules["meets_with"].get(heading),
                       communication_b=row["section"] in rules["communication_B_discussions"].get(heading, []))
            if key == "LITTRANS 247":
                row.update(warning="same_course_section_different_heading")
            if key == "LITTRANS 233":
                row.update(warning="combined_label")
            if key == "LITTRANS 326":
                row.update(attendance_group="LITTRANS 326 001")
        if not row["days"] or not row["start"] or not row["end"]:
            row.update(warning="missing_days" if row["start"] else "no_time")
        _validate(row)
        yield row


def meetings(school):
    """Regular teaching rows. Keep incomplete clocks visible and exclude nonteaching events."""
    for row in _weekly(metadata(school)):
        yield dict(row, timed=bool(row["days"] and row["start"] and row["end"]))
    for ev in events(school):
        if ev["activity"] == "lecture":
            yield dict(ev, component="lecture", section=None, timed=True,
                       registration_key=None, attendance_group=None, warning=None, row=ev["event_index"])


def evaluate_conditions(school, course, *, passed=(), heading=None, standing=None,
                        active=(), communication_a=None, scandinavian_years=None):
    """Review positive evidence of selected conditions. Unknown qualifications are not assumed false.

    For M 408D, supply only completed courses meeting the documented C- or above requirement.
    """
    meta = metadata(school)
    rules = meta["rules"]
    rows = [r for r in meetings(school) if r["course"] == course and
            (heading is None or r.get("heading") == heading)]
    if not rows:
        raise ValueError("Out-of-scope course or heading")
    source = rows[0]["source"]
    check = "not_evaluated"
    if school in (BC, UT) or school == CMU and course == "15-122":
        required = (rules if school in (BC, UT) else rules[course])["prerequisite_any"]
        check = "supported" if set(passed).intersection(required) else "prerequisite_evidence_needed"
    elif school == UW:
        if heading is None:
            raise ValueError("Specify Wisconsin heading to distinguish sections")
        required = rows[0]["requirement"]
        if required == "communication_A":
            check = "supported" if communication_a is True else "communication_a_evidence_needed"
        elif required == "sophomore":
            check = "supported" if standing == "sophomore" else "standing_review"
        elif required == "junior_or_higher_plus_two_years_scandinavian":
            check = ("supported" if standing in ("junior", "senior") and scandinavian_years is not None
                     and scandinavian_years >= 2 else "standing_and_language_review")
        elif required == "no_GERMAN_302_or_above_prior_or_current":
            check = "german_course_history_review"
            for code in set(passed).union(active):
                dept, _, number = code.partition(" ")
                if dept == "GERMAN" and number.isdigit() and int(number) >= 302:
                    check = "listed_exclusion"
        elif required == "none":
            check = "none_listed"
    return dict(course=course, heading=heading, source=source, condition=check, verified_eligibility=None)


def cs50_paths():
    """Two planned quiz paths. Section placement and waiver steps still require confirmation."""
    meta = metadata(HU)
    scheduled = list(events(HU))
    for mode in ("ordinary", "concurrent"):
        concurrent = mode == "concurrent"
        yield dict(mode=mode, source=meta["sources"]["main"], policy_source=meta["sources"]["faq"],
                   lecture_attendance="recording" if concurrent else "in_person",
                   regular_section=True, assigned_section=None,
                   conditions=meta["rules"]["simultaneous"] if concurrent else None,
                   quizzes=[e for e in scheduled if e["activity"] == "quiz" and e["basis"] == mode],
                   verified_eligibility=None)


def summarize(school):
    rows = list(meetings(school))
    timed = [r for r in rows if r["timed"]]
    return dict(rows=len(rows), timed=len(timed), courses=len({r["course"] for r in rows}),
                dated=sum(r["pattern"] == "one_date" for r in timed),
                timed_ug=sum(bool(r["ug_basis"]) for r in timed),
                timed_with_place=sum(bool(r["room"]) for r in timed),
                events=dict(Counter(e["activity"] for e in events(school))),
                warnings=dict(Counter(r["warning"] for r in rows if r["warning"])),
                verified_registration=None)


def progress_rows():
    for school in SCHOOLS:
        yield dict(school_id=school, term="2026-fall", scenario_id="course_cases",
                   run_id="course-cases-v1-20261220", evidence_type="real_partial",
                   status="reference_only", blocker="no_complete_enrollment_or_teaching_resources",
                   artifact_path="university/policies/COURSE_CASES.md", coverage=summarize(school))


if __name__ == "__main__":
    print(json.dumps(list(progress_rows()), indent=2))
