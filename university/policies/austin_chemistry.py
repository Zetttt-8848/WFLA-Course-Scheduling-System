"""P90a. UT Austin Fall 2026 CH 104M activity constraints, no inferred A/B assignment."""
from __future__ import annotations

from collections import Counter
from datetime import date, timedelta
from hashlib import sha256
import json
from pathlib import Path

from . import DAYS, austin_revisions, austin_rotation

ROOT = austin_revisions.ROOT
COURSE = "CH 104M"
DIGEST_A = "98570163d9afc4e2daa401b16e209c44af5dd3c339056a4fb2ea0a708a28ce80"
# Directly inspected section links include BOTH sides of one P85 pair.
SAMPLE = {"52515": "17385597", "53185": "17795452", "53305": "17795487"}
DRY = "WEL 2.110"
WET = frozenset("WEL " + pair[1] for pair in austin_rotation.ROOMS.values() if pair[0] == "2.110")
STAFF = {"wet": ("graduate_ta",), "dry": ("graduate_ta", "undergraduate_assistant")}
# p.5. Tuesday–Friday windows, each start transcribed rather than skipping
# holidays by taking alternate entries in a list.
A = (
    ("08-25", "intro", None),
    ("09-01", "dry", 1), ("09-08", "wet", 1),
    ("09-15", "dry", 2), ("09-22", "wet", 2),
    ("09-29", "dry", 3), ("10-06", "wet", 3),
    ("10-13", "writing", None),
    ("10-20", "dry", 4), ("10-27", "wet", 4),
    ("11-03", "dry", 5), ("11-10", "wet", 5),
    ("11-17", "no_lab", None),
    ("11-24", "no_class", None),
    ("12-01", "assessment", None),
)


def profiles(rows, docs):
    """All 150 printed numbers. Pass complete P82 and P87 projections, before filtering."""
    links = {}
    for r in docs:
        if r["course"] != COURSE:
            continue
        u = r["unique"]
        if (u in links or r["term"] != "2026-fall" or r["kind"] != "ut_document"
                or not r["url"].startswith(ROOT)):
            raise ValueError("HB section link changed")
        links[u] = r["url"]
    if len(links) != 140 or any(links.get(u) != ROOT+d+"/" for u, d in SAMPLE.items()):
        raise ValueError("Use the Fall 2026 P87 edition")
    result = {}
    for pair in austin_rotation.pairs(rows):
        if pair["course"] != COURSE:
            continue
        nums = pair["first"], pair["second"]
        sites = ["WEL "+room for room in pair["rooms"]]
        if ((nums[0] in links) != (nums[1] in links)
                or sites[0] != DRY or sites[1] not in WET):
            raise ValueError("Recheck P85 pair against P87")
        for i, u in enumerate(nums):
            result[u] = dict(course=COURSE, unique=u, complementary_number=nums[1-i],
                             first_site=sites[i], dry_site=sites[0], wet_site=sites[1],
                             days=pair["days"], start=pair["start"], end=pair["end"],
                             print_page=pair[("first_page", "second_page")[i]],
                             indexed=u in links, document=links.get(u),
                             sample_calendar="A" if u in SAMPLE else None,
                             assigned_group=None, designed_group_size=20,
                             enrollment_limit=None, room_capacity=None, available=None)
    if len(result) != 150 or not links.keys() <= result.keys():
        raise ValueError("Registration crosswalk changed")
    yield from sorted(result.values(), key=lambda r: r["unique"])


def windows(group):
    """Dates are official windows for the specified syllabus group only."""
    if group != "A":
        raise ValueError("This edition verifies only the Group A calendar")
    for i, (md, activity, experiment) in enumerate(A, 1):
        first = date.fromisoformat("2026-"+md)
        practical = activity in STAFF
        yield dict(week=i, group=group, first=str(first), last=str(first+timedelta(days=3)),
                   activity=activity, experiment=experiment, lab_required=practical,
                   duration_minutes=120 if practical else 45 if activity == "assessment" else None,
                   staff_roles=list(STAFF[activity]) if practical else None,
                   syllabus=ROOT+SAMPLE["52515"]+"/", page=5)


def candidates(profile, *, assume_group):
    """Project only the specified scenario onto a printed weekday. Includes all 15 rows.

    Non-practical rows retain the dated activity but do not assert an exact time.
    """
    if profile["course"] != COURSE or profile["days"] not in ("T", "W", "R", "F"):
        raise ValueError("Expected P90 CH 104M profile")
    for w in windows(assume_group):
        key = w["activity"]
        when = date.fromisoformat(w["first"]) + timedelta(days=DAYS.index(profile["days"])-1)
        anchored = key in STAFF or key == "intro"
        site = {"intro": profile["first_site"], "dry": profile["dry_site"],
                "wet": profile["wet_site"]}.get(key)
        yield dict(**w, unique=profile["unique"], date=str(when), indexed=profile["indexed"],
                   start=profile["start"] if anchored else None,
                   end=profile["end"] if anchored else None,
                   site=site, assignment_confirmed=None, site_confirmed_for_date=None,
                   basis="hypothetical_group_with_printed_weekday")


def check_session(profile, day, activity, *, site, start, end, role=None, assume_group=None):
    """Test a REGULAR session, not a makeup. Never authorize a seat or certify attendance.

    Site is the canonical P85 label including building, e.g. 'WEL 5.130'. A match
    is conditional on a proposed group and P82 slot. Unknowns are explicit.
    """
    if activity not in {"dry", "wet", "intro", "assessment", "writing"}:
        raise ValueError("Unknown session activity")
    if assume_group not in (None, "A", "B"):
        raise ValueError("Unknown group label")
    dt = date.fromisoformat(day)
    bad, missing = [], []
    practical = activity in STAFF
    if not profile["indexed"]:
        missing.append("print_only")
    if DAYS[dt.weekday()] != profile["days"]:
        bad.append("outside_printed_weekday")
    if not date(2026, 8, 25) <= dt <= date(2026, 12, 4) or date(2026, 11, 23) <= dt <= date(2026, 11, 27):
        bad.append("outside_instruction")
    if assume_group == "A":
        event = next((w for w in windows("A") if w["first"] <= day <= w["last"]), None)
        if event is None or event["activity"] != activity:
            bad.append("calendar_activity")
    else:
        missing.append("unverified_calendar_or_group")
    if practical or activity == "intro":
        expected = profile[activity+"_site" if practical else "first_site"]
        if not site:
            missing.append("site")
        elif site != expected:
            bad.append("assigned_site")
        if not start or not end:
            missing.append("time")
        elif (start, end) != (profile["start"], profile["end"]):
            bad.append("printed_block")
    else:
        missing.append("time_and_site_unpublished")
    if practical:
        if role is None:
            missing.append("staff_role")
        elif role not in STAFF[activity]:
            bad.append("staff_role")
    return dict(status="mismatch" if bad else "unknown" if missing else "conditional_match",
                incompatible=bad, unresolved=missing, assigned_group=None, enrollment_verified=None)


def makeup(activity, *, absence_conflict=False, previous=0, days_after=None):
    """Necessary screens only. Approval, room, date and capacity are never inferred."""
    if (activity not in STAFF or type(previous) is not int or previous < 0
            or (days_after is not None and (type(days_after) is not int or days_after < 0))):
        raise ValueError("Invalid makeup query")
    reasons = []
    if absence_conflict:
        reasons.append("other_class_or_test")
    if previous:
        reasons.append("one_per_kind")
    if days_after is not None and days_after > 3:
        reasons.append("application_window")
    return dict(rejected_by_listed_rules=reasons, eligibility=None,
                mode="alternate_mondays" if activity == "wet" else "dry_ta_office_hours",
                approval_required=True, date=None, start=None, end=None, available=None)


def verify_directory(directory):
    for doc in SAMPLE.values():
        if sha256((Path(directory)/(doc+".pdf")).read_bytes()).hexdigest() != DIGEST_A:
            raise ValueError("Check the CH 104M source edition")
    return len(SAMPLE)


def summary():
    return dict(printed=150, indexed=140, print_only=10, matched_pairs=70, printed_only_pairs=5,
                inspected_examples=len(SAMPLE), distinct_calendar_files=1,
                verified_number_group_assignments=0, designed_group_size=20,
                group_a_activities=dict(Counter(w["activity"] for w in windows("A"))),
                group_a_mandatory_practical_minutes=1200, assessment_minutes=45,
                group_b_calendar=None, enrollment_limit=None)


def progress_rows():
    yield dict(school_id="utexas.edu", term="2026-fall", scenario_id="ut_lab_activity_eligibility",
               run_id="austin-chemistry-p90a-20261226", evidence_type="real_partial",
               artifact_path="university/policies/AUSTIN_CHEMISTRY.md", status="reference_only",
               blocker="group_assignment_by_number_and_writing_assessment_rooms_unknown", coverage=summary())


if __name__ == "__main__":
    print(json.dumps(summary(), indent=2))
