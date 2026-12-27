"""Conservative local rule checks for Brown. Never emits an enrollment or room approval."""

from __future__ import annotations

from datetime import date, timedelta

from ..relocations.review import require


STANDARD = "ABCDEFGHIJKLTU"
SEMINARS = "MNOPQ"
GRID = {k: ("MWF", f"{h:02}:00", f"{h:02}:50") for h, k in enumerate("ABCDEFG", 8)}
GRID.update({
    "H": ("TR", "09:00", "10:20"),
    "I": ("TR", "10:30", "11:50"),
    "J": ("TR", "13:00", "14:20"),
    "K": ("TR", "14:30", "15:50"),
    "L": ("TR", "18:40", "20:00"),
    "T": ("MW", "15:00", "16:20"),
    "U": ("TR", "16:00", "17:20"),
    "AB": ("MW", "08:30", "09:50"),
    "M": ("M", "15:00", "17:30"),
    "N": ("W", "15:00", "17:30"),
    "O": ("F", "15:00", "17:30"),
    "P": ("T", "16:00", "18:30"),
    "Q": ("R", "16:00", "18:30"),
})
LOOKUP = {clock: label for label, clock in GRID.items()}


def kind(block):
    require(block in GRID or block == "off_grid", "Unknown Brown code")
    if block == "off_grid":
        return block
    return "seminar" if block in SEMINARS else "standard"


def repeat(block, previously_assigned):
    """Only for a documented ordered proposal. AB contributes a single distinct token."""
    require(kind(block) != "off_grid", "No standard reuse rule for an irregular pattern")
    require(isinstance(previously_assigned, (tuple, list)), "Expected assignment order")
    used = {b for b in previously_assigned if kind(b) == kind(block)}
    return block in used and len(used) < (3 if kind(block) == "seminar" else 12)


def room_notice(rooms, term, room):
    """A room missing from the closure notice has unknown availability."""
    named = {f"BH {k}" for k in rooms["named"]}
    lo, hi = rooms["range"]
    candidates = rooms["within_range_listed"]
    require(len(candidates) == len(set(candidates)) == rooms["count_in_range"]
            and all(lo <= k <= hi for k in candidates), "Unresolved room enumeration")
    inferred = {f"BH {k}" for k in candidates}
    require(len(named) == 2 and not named & inferred, "Duplicate room signal")
    identity = "named" if room in named else "range_match" if room in inferred else "unverified"
    evidence = ("spring_closure" if term == "2026-spring" else "planned_hold"
                if term in ("2026-fall", "2027-spring") else "no_term_evidence")
    if identity == "unverified":
        evidence = "no_match"
    return {"identity": identity, "evidence": evidence,
            "withhold": True if evidence in ("spring_closure", "planned_hold") else None}


def target_rule(block, target=None):
    kind(block)
    require(target is None or (type(target) is int and target >= 0), "Invalid target")
    if block not in ("T", "U"):
        return "no_TU_rule"
    if target is None:
        return "target_missing"
    if target < 40:
        return "outside_standard"
    if target == 40 and block == "U":
        return "clarify_boundary"
    return "within_standard"


def screen(*, block, target=None, room_capacity=None, approved_limit=None, in_room=None,
           department_controlled=None, limit_enforced=None, voting_member=None,
           protected_meeting_conflict=None, early_reuse=None, withhold_room=None):
    """Screen a Fall 2026 proposal. Flags are supplied facts, never inferred from a person's title.

    A documented protected conflict already means the obligation interferes with a voting
    member's attendance at an actual regular faculty meeting. Unknown inputs stay unknown.
    """
    flags = (department_controlled, limit_enforced, voting_member, protected_meeting_conflict,
             early_reuse, withhold_room)
    require(all(v is None or type(v) is bool for v in flags), "Expected tri-state inputs")
    require(all(n is None or (type(n) is int and n >= 0)
                for n in (room_capacity, approved_limit, in_room)), "Invalid enrollment facts")
    require(not (protected_meeting_conflict and voting_member is False),
            "Inconsistent protected meeting assignment")
    size = target_rule(block, target)
    exception = kind(block) == "off_grid" or size == "outside_standard" or early_reuse is True
    reasons, unknown, advisory = [], [], []
    if withhold_room:
        reasons.append("withheld_from_candidates")
    if protected_meeting_conflict:
        reasons.append("protected_meeting")
    if block in ("P", "U"):
        if voting_member is not False and protected_meeting_conflict is None:
            unknown.append("actual_protected_meetings")
        if voting_member is not False:
            advisory.append("confirm_nonvoting_guidance")
    if size in ("target_missing", "clarify_boundary"):
        unknown.append(size)
    if kind(block) != "off_grid" and early_reuse is None:
        unknown.append("assignment_order")
    if room_capacity is None:
        unknown.append("physical_capacity")
    elif in_room is not None and in_room > room_capacity:
        reasons.append("physical_overflow")
    if approved_limit is None:
        unknown.append("approved_limit")
    elif room_capacity is not None and approved_limit > room_capacity:
        reasons.append("limit_above_capacity")
    if exception:
        if department_controlled is False:
            reasons.append("department_space_required")
        elif department_controlled is None:
            unknown.append("room_control")
        if limit_enforced is False or (in_room is not None and approved_limit is not None
                                      and in_room > approved_limit):
            reasons.append("exception_limit_breached")
        elif limit_enforced is None:
            unknown.append("limit_enforcement")
    return {"size": size, "exception_route": exception, "screen_blocks": reasons,
            "unresolved": unknown, "advisory": advisory, "permission_verified": None,
            "room_booking_verified": None}


def overlaps(pattern, other):
    days, start, end = pattern
    other_days, begins, finishes = other
    return bool(set(days) & set(other_days)) and start < finishes and begins < end


def fall_u_dates(calendar):
    """Calendar opportunities only, with no filled-in replacement dates or actual meetings."""
    require(not calendar["overrides"] and not calendar["windows"] and not calendar["subterms"],
            "Review calendar exceptions")
    first, last = (date.fromisoformat(calendar[k]) for k in ("first", "last"))
    dates = []
    while first <= last:
        day = first.isoformat()
        if first.weekday() in (1, 3) and all(
                day < b["first"] or day > b["last"] for b in calendar["breaks"]):
            dates.append(day)
        first += timedelta(days=1)
    nominal = [date(2026, month, 1) for month in (10, 11, 12)]
    tuesdays = [(d + timedelta(days=(1 - d.weekday()) % 7)).isoformat() for d in nominal]
    return {"full_calendar": dates, "before_optional_reading": [d for d in dates if d < "2026-12-07"],
            "nominal_first_tuesdays": tuesdays,
            "nominal_intersection": [d for d in tuesdays if d in dates], "actual_conflicts": None}
