"""Compare all eligible department course codes with public OSCAR listings."""

from __future__ import annotations

from collections import Counter
from decimal import Decimal

from ..relocations.review import NONE
from .ledger import FROZEN, NEW, OLD, _department, frozen, load, reconstruct
from .places import ROOMS, crosswalk, sources
from .public import COURSE_SET, require, spec
from .rules import PHASE, term_observations


def _freq(items):
    return dict(sorted(Counter(items).items()))


def observed_rows():
    """Yield a second observational layer. The historical department records remain separate."""
    rows = reconstruct(load())
    places = crosswalk(rows)
    for k, r in rows.items():
        if k in places:
            r["meetings"][0]["place"] = places[k]
        r["campus_eligible"] = None
        r["room_service"] = None
        r["section_limit"] = None
        r["requests"] = None
    return rows


def _comparison(rows):
    clocks, rooms, roles = {}, {}, {}
    changes = []
    prior = {r["ref"]: r for r in frozen()}
    for crn, old in prior.items():
        new = rows[crn]
        first = new["meetings"][0]
        dept = _department(old)
        a, b = dept["slot"], first["slot"]
        clocks[crn] = ("both_unknown" if a is b is None else "listing_only" if a is None else
                       "department_only" if b is None else "match" if a == b and dept["days"] == first["days"]
                       else "different")
        u, v = dept["place"], first["place"]
        rooms[crn] = ("both_unknown" if u is v is None else "listing_only" if u is None else
                      "department_only" if v is None else "match" if u == v else
                      "asterisk" if u.replace("|*", "|") == v else "different")
        roles[crn] = ("not_classified" if old["type"] is None else "unresolved" if old["type"] == "unresolved" else
                      "match" if new["kind"] == old["type"] else "different")
        if (clocks[crn] not in ("match", "both_unknown") or rooms[crn] not in ("match", "both_unknown")):
            changes.append(dict(crn=crn, course=old["course"], section=old["section"],
                                clock_label=clocks[crn], room_label=rooms[crn], departmental=dept, listing=first))
    mismatch = [k for k, label in roles.items() if label == "different"]
    certain = ["lecture", "studio"]
    return dict(clocks=_freq(clocks.values()), places=_freq(rooms.values()), roles=_freq(roles.values()),
                differing_roles_by_number=_freq(rows[k]["number"] for k in mismatch),
                differing_published_credit_and_role=_freq(rows[k]["credits"] + " " + rows[k]["kind"]
                                                          for k in mismatch),
                paired_role_count=sum(r["type"] in certain for r in prior.values()),
                checked_clock_and_place_differences=changes,
                unresolved_roles=[dict(crn=k, number=rows[k]["number"], section=rows[k]["section"],
                                       listing_type=rows[k]["kind"], credits=rows[k]["credits"],
                                       campus=rows[k]["campus"])
                                  for k, label in sorted(roles.items()) if label == "unresolved"])


def analyze(rows):
    events = list(term_observations(rows))
    exams = [r for r in events if r["kind"] == "common_exam"]
    secondary = [r for r in events if r["component_index"] and r["kind"] != "common_exam"]
    occupancy = _freq(r["days"] + " " + "-".join(r["slot"]) for r in exams)
    reserves = [k for k, r in rows.items() if "reservation_language" in r["flags"]]
    gate = [k for k, r in rows.items() if PHASE.issubset(r["note_labels"])]
    conditions = _freq(k for r in rows.values() for k in r["note_labels"])
    eligible_label = sum("ug" in r["levels"] for r in rows.values())
    grad_only = sum("grad_label" in r["note_labels"] and "ug" in r["levels"] for r in rows.values())
    extras = [{"crn": k, "number": r["number"], "section": r["section"], "campus": r["campus"],
               "slot": r["meetings"][0]["slot"], "days": r["meetings"][0]["days"]}
              for k, r in rows.items() if not r["in_department"]]
    return dict(registration_numbers=len(rows), previously_listed=len(rows) - len(extras),
                listing_only=extras, campuses=_freq(r["campus"] for r in rows.values()),
                role_totals=_freq(r["kind"] for r in rows.values()), meeting_rows=len(events),
                academic_ranges=_freq("/".join(r["dates"]) for r in events),
                registration_ranges=_freq("/".join(r["registration"] or ["unknown"]) for r in rows.values()),
                exams=len(exams), exam_periods=occupancy, exam_rooms_unknown=sum(e["place"] is None for e in exams),
                extra_class_rows=secondary, levels_including_ug=eligible_label,
                broad_ug_field_and_graduate_label=grad_only, language_counts=conditions,
                zero_credit_rows=sum(r["credits"] is not None and Decimal(r["credits"]) == 0 for r in rows.values()),
                unknown_credits=sum(r["credits"] is None for r in rows.values()),
                registration_note_set=list(COURSE_SET), explicit_phase_group_count=len(gate),
                reservation_language=sorted(reserves), comparison=_comparison(rows))


def build():
    d = spec()
    src = load()["sources"]
    timestamps = {k: sorted(v[k]["checked"] for v in src.values()) for k in (OLD, NEW)}
    rows = observed_rows()
    checks = sources()
    for claim in checks["manual_notes"]:
        require(set(claim["refs"]) <= rows.keys(), "Reviewed note has no public class")
    return dict(schema="gt_oscar_comparison_v1", design=d, source_digest=FROZEN, room_digest=ROOMS,
                checked_sources=checks, course_count=len(src), listings=analyze(rows),
                time_range={k: [v[0], v[-1]] for k, v in timestamps.items()},
                identical_response_bytes=sum(v[OLD]["response_sha256"] == v[NEW]["response_sha256"]
                                              for v in src.values()),
                evidence_type="real_partial", status="reference_only", holdout_eligible=False,
                verified_capacity=None, verified_requests=None, verified_eligibility=None, **NONE)


def progress_rows():
    x = build()
    d, a = x["design"], x["listings"]
    yield dict(school_id=d["school_id"], term=d["term"], scenario_id="math_public_listing_crosscheck",
               run_id=x["schema"], coverage=dict(courses=x["course_count"], public_crns=a["registration_numbers"],
                                                 department_overlap=a["previously_listed"],
                                                 exam_windows=a["exams"], campuses=a["campuses"],
                                                 differences=a["comparison"]["roles"]),
               status=x["status"], evidence_type=x["evidence_type"], **NONE,
               blocker="registration_labels_without_actual_person_requests_or_seat_history",
               artifact_path="university/provenance/atlanta_oscar/README.md")
