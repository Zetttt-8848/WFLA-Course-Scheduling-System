"""Wall-clock rules for Ithaca with explicit uncertainty and term-specific permissions."""

from __future__ import annotations

import re

from ..relocations.review import require

DAY = "MTWRF"
WEEK = DAY + "SU"
FIFTY = ("08:00", "09:05", "10:10", "11:15", "12:20", "13:25", "14:30", "15:35")
SEVENTY_FIVE = ("08:40", "10:10", "11:40", "13:25", "14:55")
LAB_115 = ("08:00", "10:10", "12:20", "14:30")
LAB_145 = ("07:30", "10:10", "14:00")
LAB_150 = ("08:30", "11:15", "14:00")
LAB_180 = ("08:00", "11:15", "13:25")


def minutes(token):
    require(isinstance(token, str) and re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", token),
            "Use a local 24-hour clock")
    return int(token[:2]) * 60 + int(token[3:])


def after(start, duration):
    end = minutes(start) + duration
    require(end < 1440, "Day boundary")
    return f"{end // 60:02d}:{end % 60:02d}"


def _week(days):
    require(isinstance(days, str) and days and days == "".join(d for d in WEEK if d in days),
            "Use canonical weekday abbreviations")
    return days


def archived_windows():
    """Appendix 1, April 2018. Return compatible weekdays, never inferred repeat groups."""
    windows = {}
    for length, starts in ((50, FIFTY), (75, SEVENTY_FIVE), (115, LAB_115), (145, LAB_145),
                           (180, LAB_180)):
        for start in starts:
            days = DAY
            if length == 75:
                days = "MTWR" if start in ("08:40", "14:55") else "TR"
            windows[start, after(start, length)] = days
        for start in (("19:30", "20:35") if length == 50 else ("19:30",)):
            windows[start, after(start, length)] = "MW"
    return windows


def catalog_grid(*, include_ambiguous=False):
    """Modern catalog. A conditional noon interpretation is available only for diagnostics."""
    grid = set()
    for duration, times in ((50, FIFTY), (75, SEVENTY_FIVE), (115, LAB_115),
                            (150, LAB_150), (180, LAB_180)):
        for start in times:
            if duration == 75 and start == "11:40" and not include_ambiguous:
                continue
            for label in [*DAY, *(("MW", "TR") if duration <= 115 else ()),
                          *(("MWF",) if duration == 50 else ())]:
                grid.add((label, start, after(start, duration)))
        for start in (("19:30", "20:35") if duration == 50 else ("19:30",)):
            for label in (("M", "W", "MW") if duration <= 115 else ("M", "W")):
                grid.add((label, start, after(start, duration)))
    return grid


ARCHIVED = archived_windows()
CATALOG = catalog_grid()
NOON_ALTERNATIVE = catalog_grid(include_ambiguous=True) - CATALOG


def protected(days, start, end):
    """Half-open intersections with the academic free-time rule, irrespective of exceptions."""
    _week(days)
    require(minutes(start) < minutes(end), "Outside a single day")
    return (("U" in days) or ("S" in days and end > "12:05") or ("F" in days and end > "16:25")
            or (any(d in days for d in "MTWR") and start < "19:30" and end > "16:25"))


def classify(days, start, end):
    """Compare a known weekly time to each source. Never infer actual approval."""
    forbidden = protected(days, start, end)
    old_days = ARCHIVED.get((start, end))
    old = ("clock_not_listed" if old_days is None else "compatible_days"
           if set(days) <= set(old_days) else "weekday_not_listed")
    key = days, start, end
    current = ("listed" if key in CATALOG else "ambiguous_noon" if key in NOON_ALTERNATIVE
               else "outside_catalog_grid")
    return {"archive": old, "catalog": current, "protected_overlap": forbidden,
            "evening": end > "19:30", "exam_evening": end > "19:30" and bool(set("TR") & set(days))}


def distribution(start, edition):
    """Enrollment-distribution window for an otherwise in-scope daytime class."""
    minutes(start)
    require(edition in ("2018", "2023"), "Unknown policy edition")
    if edition == "2018":
        for number, times in enumerate((("07:30", "08:00", "08:40", "09:05"),
                                        ("10:10", "11:15", "11:40"), ("12:20", "13:25"),
                                        ("14:00", "14:30", "14:55", "15:35")), 1):
            if start in times:
                return number
        return None
    if "07:30" <= start < "16:25":
        return 1 + int(start >= "10:00") + int(start >= "12:00") + int(start >= "14:00")
    return None


def screen(term, days, start, end, *, term_approval=None):
    """Triage a proposed undergraduate time. A separate authority must verify any approval."""
    require(term in ("2019-fall", "2026-fall"), "Select a reviewed term")
    require(term_approval in (None, "2019-fall", "2026-fall"), "Specify a reviewed approval term")
    flags = classify(days, start, end)
    issues = []
    if flags["protected_overlap"]:
        issues.append("free_time")
    if flags["exam_evening"]:
        issues.append("reserved_exam_evening")
    if flags["evening"]:
        issues.append("evening_conditions")
    if term == "2019-fall":
        if flags["archive"] != "compatible_days":
            issues.append("outside_archival_clock_or_days")
        issues.append("verify_annual_edition_and_recurrence")
    elif flags["catalog"] != "listed":
        issues.append(flags["catalog"])
    return {"review": issues, "same_term_document": term_approval == term,
            "authorized": None, "pattern_evidence": flags}
