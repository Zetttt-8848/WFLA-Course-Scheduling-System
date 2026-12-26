"""Offline reader for the UT Austin Fall 2026 *print* projection (P82).

This file does not fetch data. Run austin_print on the official public PDF first.
"""
from __future__ import annotations

from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re

from . import DAYS, load_profiles, teaching_dates


SOURCE = "https://registrar.utexas.edu/schedules/269/print"
PDF = "https://utexas.box.com/v/UT20269CSpdf"
GUIDE = "https://registrar.utexas.edu/schedules/269/using"
TERMS = "https://registrar.utexas.edu/schedules/269/terms"
RANK = "https://catalog.utexas.edu/general-information/academic-policies-and-procedures/credit-value-and-course-numbers/"
CALENDAR = "https://registrar.utexas.edu/calendars/26-27"
DIGEST = "73805a0e6ba60da50f5b2a2c74f6b4f1ef264dd87e9fffe19a148da430193369"
MANIFEST = Path(__file__).with_name("austin_print_manifest.json")
CODE = re.compile(r"([A-Z](?: ?[A-Z]){0,2}) ([0-9])([0-9]{2})([A-Z]{0,2})")
DIVISIONS = (
    "architecture", "business", "communication", "education", "engineering", "fine_arts",
    "geosciences", "information", "law", "liberal_arts", "dell_medical", "natural_sciences",
    "nursing", "pharmacy", "public_affairs", "social_work", "undergraduate_college",
    "graduate_intercollegial", "esl",
)

def standing(completed):
    """Registrar classification by approved earned/transfer hours, not current load."""
    if type(completed) is not int or completed < 0:
        raise ValueError("Expected nonnegative completed hours")
    return ("freshman", "sophomore", "junior", "senior")[min(3, completed // 30)]


def rank_units(course, division, *, noncredit=False):
    """Number-based rank and credit value only. Never a registration entitlement."""
    match = CODE.fullmatch(course)
    if not match or division not in DIVISIONS:
        raise ValueError("Invalid course or division")
    if division == "dell_medical":
        return None, None
    _, amount, pair, suffix = match.groups()
    n = int(pair)
    rank = None if not n else "lower" if n <= 19 else "upper" if n <= 79 else "graduate"
    if noncredit:
        return rank, 0
    units = int(amount)
    divisor = 2 if suffix.endswith(("A", "B")) else 3 if suffix.endswith(("X", "Y", "Z")) else 1
    # Non-integral values and compound X/Y/Z segments need manual review.
    if units % divisor or suffix in {"XY", "YZ", "XZ"}:
        return rank, None
    return rank, units // divisor


@lru_cache(maxsize=1)
def _profile():
    return load_profiles()["utexas.edu"]


@lru_cache(maxsize=64)
def _regular_days(days):
    return tuple(teaching_dates(_profile(), days))


def regular_dates(days):
    """Potential dates inside general teaching weeks. Never a confirmed booking."""
    if days is None:
        return None
    if not days or "".join(ch for ch in DAYS if ch in days) != days:
        raise ValueError("Expected canonical MTWRFSU")
    return list(_regular_days(days))


def projection(path):
    """Validate local bytes before exposing rows, even for partial iteration."""
    data = Path(path).read_bytes()
    if sha256(data).hexdigest() != manifest()["projection_sha256"]:
        raise ValueError("Not the checked Fall 2026 print projection")
    return [json.loads(line) for line in data.splitlines()]


def sections(path):
    """Return all printed unique numbers, including blanks, non-UG, and nonstandard rows.

    `dates` is a regular-calendar projection only. Use `date_basis` alongside it.
    Empty/None values mean unknown. A linked row can be untimed even if others are timed.
    """
    rows = projection(path)
    for r in rows:
        for m in r["meetings"]:
            m["dates"] = regular_dates(m["days"])
            m["date_basis"] = ("missing_weekday" if not m["days"] else
                               "special_review" if r["special_pattern"] else "regular_projection")
    return rows


def meetings(path):
    """Flat view, preserving printed index, no inherited instructor from another row."""
    for s in sections(path):
        data = {k: s[k] for k in ("unique", "course", "division", "rank", "units", "group")}
        for m in s["meetings"]:
            yield {**data, **m}


def statistics(rows):
    def counts(batch):
        meetings = [m for r in batch for m in r["meetings"]]
        timed = [m for m in meetings if m["days"] and m["start"] and m["end"]]
        return dict(
            unique_numbers=len(batch),
            courses=len({r["course"] for r in batch}),
            subject_codes=len({r["course"].rsplit(" ", 1)[0] for r in batch}),
            topic_headers=len({r["group"] for r in batch}),
            linked_numbers=sum(len(r["meetings"]) > 1 for r in batch),
            linked_but_untimed_head=sum(len(r["meetings"]) > 1 and not r["meetings"][0]["days"] for r in batch),
            complete_weekly_time=sum(all(m["days"] and m["start"] for m in r["meetings"]) for r in batch),
            all_timed_and_located=sum(all(m["days"] and m["start"] and m["room"] for m in r["meetings"]) for r in batch),
            timed_rows=len(timed),
            timed_rows_with_room=sum(bool(m["room"]) for m in timed),
            distinct_timed_rooms=len({(m["building"], m["room"]) for m in timed if m["room"]}),
            timed_without_staff=sum(not m["teachers"] for m in timed),
            ambiguous_staff_text=sum(r["staff_basis"] == "incomplete_label" for r in batch),
            printed_staff_groups=len({k for r in batch for k in r["teachers"]}),
            possible_special_calendar=sum(r["special_pattern"] for r in batch),
            co_meeting_notice=sum(r["meets_with"] for r in batch),
            equivalence_notice=sum(r["same_as"] for r in batch),
            possible_prerequisite=sum(r["prerequisite_notice"] for r in batch),
            restriction_notice=sum(r["restriction_notice"] for r in batch),
            undated_floating_locations=sum(bool(r["unattached_rooms"]) for r in batch),
        )
    return {"all": counts(rows), "undergraduate_number_rank": counts(
                [r for r in rows if r["rank"] in ("lower", "upper")]),
            "ranks": dict(Counter(r["rank"] or "unresolved" for r in rows)),
            "divisions": dict(Counter(r["division"] for r in rows))}


def manifest():
    obj = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if obj["pdf_sha256"] != DIGEST:
        raise ValueError("Invalid print edition")
    return obj


def summary():
    return manifest()["statistics"]


def progress_rows():
    yield dict(school_id="utexas.edu", term="2026-fall", scenario_id="ut_austin_print_registration",
               run_id="austin-print-p82-20261226", evidence_type="real_partial",
               artifact_path="university/policies/AUSTIN_PRINT.md", status="reference_only",
               blocker="preliminary_print_has_no_live_caps_qualifications_or_student_requests", coverage=summary())


if __name__ == "__main__":
    print(json.dumps(summary(), indent=2))
