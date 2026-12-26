"""Penn CIS 1200 recitation staffing and attendance rules. No real section or staff allocations."""
import re

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "penn_recitations.json"
URLS = {
    "syllabus": "https://fling.seas.upenn.edu/~cis120/current/syllabus/",
    "faq": "https://fling.seas.upenn.edu/~cis120/current/faq/",
    "calendar": "https://www.seas.upenn.edu/~cis120/26fa/schedule",
}


def _extract(k, raw):
    from bs4 import BeautifulSoup
    html = BeautifulSoup(raw, "html.parser")
    text = " ".join(html.get_text(" ").split()).replace("’", "'")
    check("Fall 2026" in text, "Fall 2026 page required")
    if k == "syllabus":
        check("CIS 1200" in text and "ten to twenty students led by two TAs" in text
              and "weekly review" in text and "Recitation attendance is required" in text, "Recitation rules")
        n = re.search(r'there will be (\d+)-(\d+) .check in. meetings', text)
        check(n, "Semester check-in count")
        return {"students_per_group": [10, 20], "tas_per_group": 2, "pattern": "weekly",
                "semester_checkins": list(map(int, n.groups())), "attendance_required": True}
    if k == "faq":
        check("Registration in a recitation is required" in text and "a pair of TAs" in text
              and "permitted two absences" in text and "permission of that recitation's TAs" in text
              and "both your own TAs" in text and "in a given week" in text, "Registration and exception")
        notice = re.search(r"at least (\d+) hours before the earlier recitation", text)
        check(notice, "Substitute recitation notice")
        return {"registration_required": True, "tas_per_group": 2, "absences_before_penalty": 2,
                "one_week_change": "host_permission", "notify_both_groups": True,
                "notice_hours_before_earlier": int(notice[1])}
    check(k == "calendar" and "schedule is tentative" in text, "Calendar status")
    tokens = re.findall(r"Week (\d+)|(?:NO RECITATIONS THIS WEEK)", text)
    weeks, skipped = [], []
    for token in tokens:
        if token:
            weeks.append(int(token))
        else:
            check(weeks, "Missing week before announcement")
            skipped.append(weeks[-1])
    return {"tentative": True, "week_labels": weeks, "explicit_no_recitation": skipped,
            "confirmed_recitation_dates": None}


def collect():
    import time

    facts, sources = {}, {}
    for k, url in URLS.items():
        if facts:
            time.sleep(3)
        raw = get(url)
        facts[k] = _extract(k, raw)
        sources[k] = source_record(url, raw, facts[k])
    return {"school_id": "upenn.edu", "term": "2026-fall", "course": "CIS 1200", "facts": facts,
            "sources": sources}


def validate(d):
    check(d["school_id"] == "upenn.edu" and d["term"] == "2026-fall" and d["course"] == "CIS 1200"
          and set(d["facts"]) == set(d["sources"]) == set(URLS), "Scope")
    for k, url in URLS.items():
        src = d["sources"][k]
        check(src["url"] == url and src["selected_sha256"] == digest(d["facts"][k]), "Selection")
    s, q, c = [d["facts"][k] for k in URLS]
    check(s == {"students_per_group": [10, 20], "tas_per_group": 2, "pattern": "weekly",
                "semester_checkins": [3, 4], "attendance_required": True}, "Weekly guidance")
    check(q == {"registration_required": True, "tas_per_group": 2, "absences_before_penalty": 2,
                "one_week_change": "host_permission", "notify_both_groups": True,
                "notice_hours_before_earlier": 24}, "Recitation registration or changes")
    check(c["tentative"] is True and c["week_labels"] == list(range(1, 17))
          and c["explicit_no_recitation"] == [6, 14] and c["confirmed_recitation_dates"] is None, "Week labels")
    return [{"term": d["term"], "course": d["course"], "group_range": s["students_per_group"],
             "tas_per_group": s["tas_per_group"], "explicit_skips": c["explicit_no_recitation"],
             "actual_recitation_groups": None, "actual_ta_assignments": None}]


def group_scenario(students, disjoint_periods=1):
    """Assume all groups respect 10..20 and may use any given, mutually disjoint period.

    A person can cover multiple periods, not simultaneous groups. No time, room, eligibility
    or staff calendars are observed. Return compact group sizes as [size, multiplicity].
    """
    check(type(students) is int and students >= 0 and type(disjoint_periods) is int and disjoint_periods > 0,
          "Whole student count and positive number of periods")
    d = read(FILE)
    validate(d)
    s = d["facts"]["syllabus"]
    lo, hi = s["students_per_group"]
    pair = s["tas_per_group"]
    g = (students+hi-1)//hi
    fits = g <= students//lo
    result = {"basis": "hypothetical_uniform_limits_and_free_periods", "students": students,
              "disjoint_periods": disjoint_periods, "group_sizes_fit": fits, "available_assistants": None,
              "groups": None, "balanced_sizes": None, "ta_group_assignments": None, "min_concurrent_tas": None}
    if fits:
        base, excess = divmod(students, g) if g else (0, 0)
        sizes = [[n, k] for n, k in ((base, g-excess), (base+1, excess)) if k]
        result.update(groups=g, balanced_sizes=sizes, ta_group_assignments=g*pair,
                      min_concurrent_tas=((g+disjoint_periods-1)//disjoint_periods)*pair)
    return result


def notice_review(own_start, alternative_start, notified_both_at, *, host_permission=None):
    """Timestamps must be timezone aware. Supply a same-week pair as defined by the course."""
    from datetime import datetime, timezone, timedelta

    check(host_permission is None or type(host_permission) is bool, "Use yes/no/unknown for permission")
    times = [own_start, alternative_start, notified_both_at]
    check(all(isinstance(t, datetime) and t.utcoffset() is not None for t in times), "Offset-aware datetimes only")
    own, alternative, notice = (t.astimezone(timezone.utc) for t in times)
    d = read(FILE)
    validate(d)
    cutoff = min(own, alternative) - timedelta(hours=d["facts"]["faq"]["notice_hours_before_earlier"])
    return {"deadline_utc": cutoff.isoformat(), "notice_in_time": notice <= cutoff,
            "host_permission": host_permission, "approved": None, "seat_available": None}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "penn_cis_recitation_guidance", FILE,
                        "group_size_guidance_and_week_changes_only_no_actual_staff_hours_or_placements")


if __name__ == "__main__":
    cli(FILE, validate, collect)
