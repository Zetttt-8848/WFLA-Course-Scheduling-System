"""Evaluate published CSP group definitions without creating a seat or a priority."""
from __future__ import annotations

from ...catalogs.verify import require
from .calendar import SCHOOL, TERM, key


def _all(*values):
    if False in values:
        return False
    return None if None in values else True


def group_conditions(*, csp=None, undergraduate=None, bridge=None, year=None, transfer=None, earned=None):
    """Overlap is allowed. The published UGRD & GRAD criterion names undergraduates."""
    require(all(v is None or type(v) is bool for v in (csp,undergraduate,bridge,transfer)),
            "Group flags are boolean or unknown")
    require(year is None or (type(year) is int and year >= 1),"Expected positive program year")
    require(earned is None or (type(earned) in (float,int) and 0 <= earned < float("inf")),"Invalid credits")
    return {"CSP": csp,
            "UBRG Y1": _all(csp,bridge,None if year is None else year == 1),
            "UCSP Y1 OR UCSP Y2": _all(csp,None if year is None else year in (1,2),
                                         None if transfer is None else not transfer),
            "CSP JR OR SR": _all(csp,None if earned is None else earned >= 55),
            "UGRD & GRAD": undergraduate}


def conditions(section):
    require(key(section)[:2] == (SCHOOL,TERM),"Wrong CSP period")
    return dict(course=section["course"],class_id=section["class_id"],group_assignment=None,
                appointment_required=True,remaining_seats_csp_release="2026-12-14",
                permission_once_classes_begin=True,override_only=section["course"] == "CSP 150",
                required_companion="BIOLOGY 305" if section["course"] == "CSP 300" else None,
                separate_math_queue_rules=section["course"] in ("MATH 115","MATH 116"),
                actual_priority=None,available_seats=None,verified_eligibility=None)
