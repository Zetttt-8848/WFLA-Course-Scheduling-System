"""Public component evidence and conditional checks. No registration requests or personal records."""
from collections import Counter
import json
from pathlib import Path

from . import _clock, _days
from .component_sources import URL
from .offerings import rooms

DATA = Path(__file__).with_name("components-fall")
PR, ST, ND = IDS = ("princeton.edu", "stanford.edu", "nd.edu")
TIME = ("days", "start", "end")


def metadata():
    facts = json.loads((DATA / "tables.json").read_text("utf8"))
    rules = json.loads((DATA / "conditions.json").read_text("utf8"))
    if (facts["term"] != rules["term"] or facts["term"] != "2026-fall"
            or facts["sources"] != URL):
        raise ValueError("Check edition")
    return facts, rules


def _princeton(facts, rules):
    # Keep cancellations in the source layer. They must not enter the candidate pool.
    cos226 = {x["section"]: x for x in facts["tables"]["pr226"]}
    for course in rules["princeton"]["course_details"]:
        for rec in course["rows"]:
            section = rec["section"]
            extra = cos226.pop(section, None) if course["course"] == "COS 226" else None
            if course["course"] == "COS 226":
                if bool(extra) != (rec["status"] != "Canceled") or (
                        extra and any(rec[k] != extra[k] for k in TIME)):
                    raise ValueError("Registrar / department mismatch")
            yield dict(rec, course=course["course"], aliases=course["aliases"],
                       room=extra["room"] if extra else None,
                       component={"L": "lecture", "P": "precept", "S": "seminar"}[section[0]],
                       source=course["url"], retrieved=rules["retrieved"],
                       clock_basis="registrar_index" if rec["start"] else None,
                       additional_source=URL["pr226"] if extra else None,
                       index_label=course["index_label"],
                       reservations=[r for r in course.get("reservations", []) if r[0] == section])
    if cos226:
        raise ValueError("Unmatched room information")
    for rec in facts["tables"]["pr126"]:
        yield dict(rec, source=URL["pr126"])


def _stanford(facts):
    tables = facts["tables"]
    def key(r):
        return tuple(r[k] for k in (*TIME, "room"))
    baseline = Counter(key(r) for r in tables["st"] if r["course"] == "MATH 51")
    lecture = Counter(key(r) for r in tables["st51"] if r["component"] == "lecture")
    if baseline != lecture:
        raise ValueError("Review MATH 51 agreement before replacing lecture rows")
    for rec in tables["st51"]:
        yield dict(rec, source=URL["st51"],
                   additional_source=URL["st"] if rec["component"] == "lecture" else None)
    for rec in tables["st"]:
        if rec["course"] != "MATH 51":
            yield dict(rec, source=URL["st"])


def _room_evidence(school, rules):
    if school == PR:
        db = {"Friend 101": rules["princeton"]["friend_101"]}
        for r in rooms(PR):
            if (r["building"], r["room"]) == ("Andlinger Center", "017"):
                db["Andlinger 017"] = r
        return db
    if school == ST:
        return {"STLC115": r for r in rooms(ST) if (r["building"], r["room"]) == ("STLC", "115")}
    return {}


def meetings(school, *, include_canceled=False):
    """Keep closed records distinct. No per-row enrollment number or student data."""
    facts, rules = metadata()
    if school == PR:
        rows = _princeton(facts, rules)
    elif school == ST:
        rows = _stanford(facts)
    elif school == ND:
        rows = (dict(r, source=URL["nd"]) for r in facts["tables"]["nd"])
    else:
        raise KeyError(school)
    spaces = _room_evidence(school, rules)
    for r in rows:
        if r["start"]:
            _days(r["days"])
            _clock(r["start"], r["end"])
        if r.get("status") == "Canceled" and not include_canceled:
            continue
        room = spaces.get(r["room"])
        yield dict({"status": None, "number": None, "aliases": [], "open_reported": None,
                    "open_error": False, "reservations": [], "retrieved": facts["retrieved"],
                    "additional_source": None, "index_label": None}, **r,
                   school_id=school, term=facts["term"], first=None, last=None,
                   room_evidence=room, room_capacity=room["capacity"] if room else None,
                   seat_available=None, section_max=None, eligibility_verified=None)


def links(school):
    """Documented relation types. No implied all-to-all authorization."""
    facts, rules = metadata()
    if school == ST:
        yield dict(course="MATH 51", paired="MATH 51", component="discussion",
                   relation="enrollment_required", source=URL["st51"])
        yield dict(course="MATH 51ACE", paired="MATH 51", component="course",
                   relation="conditional_add_on", source=URL["st51"],
                   details=rules["stanford"]["math51ace"])
    elif school == ND:
        yield dict(course="MATH 10350", paired="MATH 12350", component="tutorial",
                   relation="reciprocal_corequisite", source=rules["nd"]["catalog"],
                   pages=rules["nd"]["catalog_pages"], corroboration=rules["nd"]["advising"])
    elif school == PR:
        for course in sorted({r["course"] for r in meetings(PR) if r["component"] == "precept"}):
            yield dict(course=course, paired=course, component="precept", relation=(
                "course_syllabus_and_earlier_faq" if course in ("COS 126", "COS 226")
                else "components_listed_and_earlier_faq"),
                source=rules["princeton"]["precept_faq_2025"],
                corroboration=rules["princeton"]["cos126_syllabus"] if course == "COS 126"
                else URL["pr226"] if course == "COS 226" else None)
    else:
        raise KeyError(school)


def candidates(school):
    """One lecture x one secondary component. Verify section permissions separately."""
    rows = list(meetings(school))
    for link in links(school):
        if link["component"] == "course":
            continue
        for a in rows:
            if a["course"] != link["course"] or a["component"] != "lecture":
                continue
            for b in rows:
                if b["course"] != link["paired"] or b["component"] != link["component"]:
                    continue
                if not a["days"] or not b["days"]:
                    continue
                if (set(a["days"]).intersection(b["days"]) and
                        a["start"] < b["end"] and b["start"] < a["end"]):
                    continue
                yield dict(lecture=a, secondary=b, link=link, section_authorized=None,
                           eligibility_verified=None, seat_available=None)


def review_princeton(course, *, qualifications=None, standing=None):
    """Review catalog clauses, including aliases. Qualification tags are anonymous assertions."""
    if (standing not in (None, "first_year", "sophomore", "junior", "senior", "graduate")
            or isinstance(qualifications, str)):
        raise ValueError("Check anonymous attributes")
    _, rules = metadata()
    for c in rules["princeton"]["course_details"]:
        if course == c["course"] or course in c["aliases"]:
            break
    else:
        raise KeyError(course)
    checks = c.get("check", [])
    missing = (None if qualifications is None else
               [clause for clause in c["requirements"] if not set(qualifications).intersection(clause)])
    flags = []
    if qualifications is None and c["requirements"]:
        flags.append("verify_prerequisites")
    if missing:
        flags.append("missing_qualification")
    for k, values in {"undergraduate_only": ["graduate"], "undergraduate_only_normal": ["graduate"],
                      "not_first_year_undergraduate": ["first_year"],
                      "junior_senior_graduate_only": ["first_year", "sophomore"]}.items():
        if k in checks and standing is None:
            flags.append("verify_standing")
        elif k in checks and standing in values:
            flags.append("graduate_application_exception" if "graduate_application_exception" in checks
                         else "outside_standing")
    if "department_permission" in checks:
        flags.append("verify_department_permission")
    if c.get("reservations"):
        flags.append("verify_reservation_pool")
    return dict(course=c["course"], flags=flags, unsatisfied=missing, source=c["url"],
                conditions=checks, reservations=c.get("reservations", []), eligibility_verified=None,
                seat_available=None)


def review_math51(*, math21_credit=None, first_math=None, diagnostic=None):
    """MATH 21 or recognized credit is assessed separately from the placement diagnostic."""
    if any(x is not None and type(x) is not bool for x in (math21_credit, first_math, diagnostic)):
        raise ValueError("Use booleans or None")
    _, rules = metadata()
    checks = []
    if math21_credit is not True:
        checks.append("check_math21_credit" if math21_credit is None else "missing_math21_credit")
    if first_math is None:
        checks.append("confirm_first_math_status")
    if first_math is True and diagnostic is not True:
        checks.append("check_diagnostic" if diagnostic is None else "missing_diagnostic")
    return dict(checks=checks, source=rules["stanford"]["math51_placement"],
                eligibility_verified=None, seat_available=None)


def summarize(school):
    full = list(meetings(school, include_canceled=True))
    rows = [r for r in full if r["status"] != "Canceled"]
    return {"source_rows_after_matching": len(full), "canceled": len(full) - len(rows),
            "courses": len({r["course"] for r in rows}), "rows": len(rows),
            "timed": sum(bool(r["days"]) for r in rows),
            "section_labeled": sum(bool(r["section"]) for r in rows),
            "class_numbers": sum(bool(r["number"]) for r in rows),
            "room_capacity": sum(r["room_capacity"] is not None for r in rows),
            "closed": sum(r["status"] == "Closed" for r in rows),
            "positive_open_index": sum((r["open_reported"] or 0) > 0 for r in rows),
            "negative_open_index": sum((r["open_reported"] or 0) < 0 for r in rows),
            "open_errors": sum(bool(r["open_error"]) for r in rows),
            "reservation_rules": sum(len(r["reservations"]) for r in rows),
            "candidate_pairs": sum(1 for _ in candidates(school)),
            "verified_individual_access": None}


def progress_rows():
    for school in IDS:
        yield dict(school_id=school, term="2026-fall", scenario_id="component_evidence",
                   run_id="components-v1-20261220", evidence_type="real_partial",
                   status="reference_only", blocker="no_verified_section_pair_or_live_access",
                   artifact_path="university/policies/COMPONENTS.md", coverage=summarize(school))


if __name__ == "__main__":
    print(json.dumps(list(progress_rows()), indent=2))
