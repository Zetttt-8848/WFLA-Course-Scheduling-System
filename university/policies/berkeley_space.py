"""Link the two frozen Berkeley CCN snapshots to independent, room-specific evidence.

Fall 2026 weekly observations only. A common address is not permission. Matching
clock and room pairs are retained as review cases, never silently merged.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from itertools import combinations
import json

from ..census.faculty_detail.extension import berkeley_eecs as registration
from . import berkeley

CHECKED = "2026-12-26"
RTL = "https://classrooms.berkeley.edu/"
GATEWAY = "https://cdss.berkeley.edu/reserve-space"
CORY = "https://eecs.berkeley.edu/resources/facilities/room-reservations/book/"
AV = "https://esg.eecs.berkeley.edu/av-facilities-and-services-by-room-2/"
ESG = "https://esg.eecs.berkeley.edu/lab-assignment-fall-2026/"
ACCESS = "https://esg.eecs.berkeley.edu/"
INST = "https://inst.eecs.berkeley.edu/~inst/iesglabs.html"
# RTL field 'Last Refreshed' describes the classroom, not the webpage retrieval date.
_RTL = {
    "Stanley 177": ("classroom-database/stanley-0177", 45, "2023-07"),
    "Morgan 109": ("classroom-database/morgan-0109", 40, "2024-04"),
    "Wheeler 120": ("classroom-database/wheeler-0120", 40, "2017-07"),
    "Wheeler 204": ("classroom-database/wheeler-0204", 54, "2021-07"),
    "Wheeler 212": ("classroom-database/wheeler-0212", 122, "2017-07"),
    "Wurster 102": ("classroom-database/wurster-0102", 61, "2023-06"),
    "Wheeler 150": ("classroom-database/wheeler-auditorium-0150", 744, "2018-08"),
    "Dwinelle 155": ("classroom-database/dwinelle-0155", 481, "2017-05"),
    "Undergrad Academic Bldg 125": ("uab-125", 32, "2026-06"),
    "Undergrad Academic Bldg 100": ("uab-100", 400, "2026-06"),
}
_SEMINARS = {"293": ("293", 30), "521": ("521", 52), "540AB": ("540", 55)}
# Dated ESG lab support lines. A short label is not a registrar equivalence.
_LABS = {
    "105": [("EECS C106A", "EECS C106A"), ("EECS C206A", "206A")],
    "117": [("ELENG 66", "EE 66")],  # 111/117 is a pair on the support page.
    "119": [("ELENG 117B", "EE 117B")],
    "125": [("EECS C128", "EE C128"), ("ELENG 64", "EE 64"),
            ("ELENG 113", "EE 113"), ("ELENG 213A", "213A"), ("ELENG 105", "EE 105")],
    "140": [("ELENG 140", "EE 140"), ("ELENG 240A", "240A"),
            ("EECS 151LA", "EECS 151 / 251 LA/B"), ("EECS 151LB", "EECS 151 / 251 LA/B"),
            ("EECS 251LA", "EECS 151 / 251 LA/B"), ("EECS 251LB", "EECS 151 / 251 LA/B"),
            ("EECS 144", "EECS 144"), ("EECS 244", "244")],
    "204": [("COMPSCI C249A", "C249A"), ("ELENG C249A", "C249A"),
            ("EECS 149", "EE C149"), ("EECS 116", "EECS C116"), ("EECS 216", "216")],
    "218": [("ELENG 143", "EE 143")],
}
# Undated instructional equipment summary, explicitly budget work areas incl. BYO.
_WORK = {"105": (0, ["projection", "wifi"]), "119": (9, ["test_measurement"]),
         "125": (55, ["oscilloscopes", "instrumentation", "test_measurement"]),
         "140": (26, ["fpga", "instrumentation", "test_measurement"]),
         "204": (13, ["control_mechatronics", "test_measurement"]),
         "218": (8, ["microfabrication", "parameter_analysis"])}


def _extra(room):
    if room in _RTL:
        path, seats, refreshed = _RTL[room]
        return dict(kind="rtl", sources=[RTL + path], seats=seats, refreshed=refreshed,
                    features=["projection", "microphone", "course_capture", "videoconference"])
    if room == "Jacobs Hall 310":
        return dict(kind="department", sources=[RTL + "classroom-database/jacobs-0310"])
    if room.startswith("The Gateway Building "):
        number = room.rsplit(" ", 1)[-1]
        classroom = number in {"B1012", "B1015", "B1016", "B1019", "B1022", "B1023", "B1026"}
        if not classroom and number not in ("1210", "1220"):
            raise ValueError("Check new Gateway classroom")
        return dict(kind="gateway_classroom" if classroom else "gateway_lecture_hall",
                    sources=[GATEWAY], event_booking_notice_business_days=7,
                    occupants_only_for_booking=True if classroom else None)
    if room.startswith("Cory "):
        number = room[5:]
        if number in _SEMINARS:
            link, seats = _SEMINARS[number]
            detail = "https://coeesg.wpengine.com/av-facilities-and-services-by-room/cory" + link + "/"
            return dict(kind="bcal", sources=[CORY, AV, detail], seats=seats,
                        features=["projection"], confirmed_reservation_required=True)
        if number in _LABS:
            extra = dict(kind="esg_lab", sources=[ESG, ACCESS], card_access=True,
                         support_first="2026-08-26", support_last="2026-12-11",
                         support_room="111/117" if number == "117" else number,
                         candidate_labels=dict(_LABS[number]))
            if number in _WORK:
                count, features = _WORK[number]
                extra.update(budget_work_areas=count, features=features.copy(), equipment_source=INST)
            return extra
    return {}


def rooms():
    """One per exact room label in the weekly table. No interpolation across buildings."""
    evidence = {}
    for m in berkeley.meetings():
        if m["room"]:
            room = m["room"]
            if evidence.setdefault(room, m["room_evidence"]) != m["room_evidence"]:
                raise ValueError("Inconsistent room evidence")
    for room, items in sorted(evidence.items()):
        if len(items) > 1:
            raise ValueError("Ambiguous ODAC join")
        old = items[0] if items else {}
        extra = _extra(room)
        bounds = {c for c in (old.get("maximum"), old.get("bcal"), extra.get("seats")) if c is not None}
        issues = []
        if old.get("standard_above_maximum"):
            issues.append("odac_standard_exceeds_maximum")
        if len(bounds) > 1:
            issues.append("room_counts_disagree")
        ceiling = next(iter(bounds)) if len(bounds) == 1 and not issues else None
        yield dict(room=room, prior=old, supplement=extra, checked=CHECKED,
                   reported_counts=sorted(bounds), issues=issues, nominal_ceiling=ceiling,
                   at_time_available=None, authorized_capacity=None)


def _index():
    classes = {}
    data = registration.read(registration.FILE)
    dates = {x["url"]: x["accessed_utc"] for x in data["sources"].values()}
    for c in registration.class_rows():
        if c["class_number"] in classes or c["term"] != "Fall 2026":
            raise ValueError("Ambiguous Class Search key")
        if c["timetable_differences"] and c["review"] != "review_999":
            raise ValueError("Review changed meeting before linking a class")
        classes[c["class_number"]] = dict(parent=c["lecture_number"], source=c["source"],
                accessed=dates[c["source"]], limit=c["limit"], mode=c["mode"],
                differences=c["timetable_differences"], dates=[
                    [v["first"], v["last"]] for v in c["meetings"] if v["first"] and v["last"]])
    return classes


def meetings():
    """Timetable occurrence key is (ccn, occurrence), 1-based. Keep every unresolved row."""
    locations = {r["room"]: r for r in rooms()}
    classes = _index()
    for m in berkeley.meetings():
        space = locations.get(m["room"], {})
        extra = space.get("supplement", {})
        search = classes.get(m["ccn"])
        support = extra.get("candidate_labels", {}).get(m["course"]) if m["component"] == "LAB" else None
        if not support:
            basis = None
        elif support == m["course"] or support.replace("EE ", "ELENG ") == m["course"]:
            basis = "same_label_or_ee_subject"
        else:
            basis = "abbreviated_or_variant_label_review"
        attrs = ("ccn", "occurrence", "source", "course", "component", "section", "band",
                 "state", "days", "start", "end", "room", "retrieved")
        yield dict({key: m[key] for key in attrs}, search=search, room_kind=extra.get("kind"),
                   nominal_ceiling=space.get("nominal_ceiling"), room_issues=space.get("issues", []),
                   support_label=support, support_basis=basis,
                   actual_capacity=None, authorized_teacher=None, actual_delivery_group=None)


def concurrent():
    """Exact, nonempty printed weekly overlaps. Keep all keys, no seat addition or auto-merge."""
    groups = defaultdict(list)
    for r in meetings():
        if r["room"] and r["state"] == "timed":
            groups[r["room"]].append(r)
    for room, values in sorted(groups.items()):
        for a, b in combinations(values, 2):
            days = "".join(day for day in a["days"] if day in b["days"])
            start, end = max(a["start"], b["start"]), min(a["end"], b["end"])
            if days and start < end:
                def label(row):
                    return {k: row[k] for k in ("ccn", "occurrence", "course", "component", "section")}
                yield dict(left=label(a), right=label(b), room=room, days=days, start=start, end=end,
                           same_pattern=all(a[k] == b[k] for k in ("days", "start", "end")),
                           confirmed_conflict=None, joint_instruction=None)


def summary():
    spaces = list(rooms())
    rows = list(meetings())
    overlaps = list(concurrent())
    linked = [r for r in rows if r["search"]]
    seats = [r for r in rows if r["nominal_ceiling"] is not None]
    return dict(checked=CHECKED, rooms=len(spaces), nominal_rooms=sum(
            r["nominal_ceiling"] is not None for r in spaces),
        room_issues=[r["room"] for r in spaces if r["issues"]],
        courses=len({r["course"] for r in rows}), ccns=len({r["ccn"] for r in rows}),
        indexed_ccns=len({r["ccn"] for r in linked}), indexed_rows=len(linked),
        associated_ccns=len({r["ccn"] for r in linked if r["search"]["parent"] != r["ccn"]}),
        occurrences=len(rows), statuses=dict(Counter(r["state"] for r in rows)),
        visible_room=sum(bool(r["room"]) for r in rows),
        supplement_rows=dict(Counter(r["room_kind"] for r in rows if r["room_kind"])),
        supported_lab_labels=dict(Counter(r["support_basis"] for r in rows if r["support_label"])),
        rows_nominal_ceiling=len(seats),
        rows_with_ceiling_and_section_limit=sum(r["search"] is not None for r in seats),
        weekly_pairs=len(overlaps), same_pattern_pairs=sum(v["same_pattern"] for v in overlaps),
        confirmed_shared_deliveries=None, available_at_time=None)


def progress_rows():
    yield dict(school_id="berkeley.edu", term="2026-fall", scenario_id="eecs_location_and_ccn",
               run_id="berkeley-space-v1-20261226", evidence_type="real_partial", status="reference_only",
               blocker="same_room_clock_not_a_delivery_group_no_staff_or_occupancy_authority",
               artifact_path="university/policies/BERKELEY_SPACE.md", coverage=summary())


if __name__ == "__main__":
    print(json.dumps(summary(), indent=2))
