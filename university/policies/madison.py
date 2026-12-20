"""Fall 2026 Madison general-assignment rooms. Equipment and nominal fit, never free-room claims."""
import argparse
from collections import Counter
import json
from pathlib import Path

from . import offerings

DATA = Path(__file__).with_name("madison-rooms.json")
GA_UPDATED = "2026-12-02"
LAYOUTS = {
    "Moveable tablet-arm chairs": ("01", "06"),
    "Moveable chairs, Tables": ("06", "07"),
    "Moveable chairs, fixed tables": ("06", "07"),
    "Fixed Seating": (),
    "Fixed seating, tables": ("07",),
    "Collaborative learning setup": ("08",),
    "Fixed; moveable tables and chairs": ("06", "07"),
}
TECH = {"Tech (passcode)": "access_required", "Tech (no passcode)": "display", "None": "none_listed"}
FEATURES = {
    "01": "tablet_arm", "06": "moveable_seating", "07": "tables", "08": "collaborative",
    "11": "laptop_display", "17": "document_camera", "22": "lecture_capture",
    "30": "writing_30ft", "36": "room_darkening", "40": "maps",
}
OPTIONAL = ("podium_computer", "laptop_input", "wireless_casting", "microphones",
            "web_conferencing", "rear_camera", "front_camera", "ceiling_microphone",
            "touch_display", "floor_outlets", "projection", "sound", "whiteboard", "writing_surface")


def metadata():
    return json.loads(DATA.read_text("utf8"))


def source(key):
    data = metadata()
    url, edition, locator = data["sources"][key]
    return dict(source=url, edition=edition, locator=locator, retrieved=data["retrieved"])


def buildings():
    """Candidate campus directory crosswalk, not a registrar-issued room key."""
    for short, code, label in metadata()["building_candidates"]:
        yield dict(building=short, candidate_number=code, candidate_label=label,
                   **source("map"), crosswalk="label_candidate", confirmed_sis_key=None)


def _details(data):
    result = {}
    for row in data["grainger"]:
        if len(data["grainger_fields"]) != len(row):
            raise ValueError("Review Grainger evidence")
        items = dict(zip(data["grainger_fields"], row))
        result[("Grainger", items["room"])] = (items, source("grainger"))
    result[("Morgridge", "B2550")] = (data["b2550"], source("b2550"))
    return result


def rooms():
    """One record per original GA key. Preserve the term and secondary capacities separately."""
    data = metadata()
    extras = _details(data)
    campus = {r["building"]: r for r in buildings()}
    boards = {tuple(x) for x in data["large_board_examples"]}
    excepted = {tuple(x) for x in data["board_exceptions"]}
    seen = set()
    for row in offerings.rooms("wisc.edu"):
        key = row["building"], row["room"]
        if key in seen or row["edition"] != "Fall 2026 (1272)" or row["source"] != data["sources"]["ga"][0]:
            raise ValueError("Review classroom version")
        seen.add(key)
        layout, tech = row["features"].split(" / ")
        evidence, ref = extras.get(key, ({}, None))
        mismatch = evidence.get("capacity") != row["capacity"] if evidence else None
        active = row["service"] == "In Service"
        flag = key[0] == "Morgridge" and key[1] in data["morgridge_second_floor"]
        attributes = dict.fromkeys([*FEATURES.values(), *OPTIONAL])
        # Positive projection from actual registrar tags. An absent darkening,
        # seating or lecture-capture tag is not evidence of unavailability.
        for code in LAYOUTS[layout]:
            attributes[FEATURES[code]] = True
        attributes["laptop_display"] = TECH[tech] != "none_listed"
        if key not in excepted:
            attributes["writing_surface"] = True
        if key in boards:
            attributes["writing_30ft"] = True
        for field in attributes.keys() & evidence.keys():
            if type(evidence[field]) is not bool:
                raise ValueError("Unexpected feature evidence")
            attributes[field] = evidence[field]
        yield dict(row, source_as_of=GA_UPDATED, building_reference=campus[key[0]], seating=layout,
                   technology=TECH[tech], attributes=attributes, characteristic_source=data["sources"]["codes"][0],
                   additional_details=evidence or None, detail_reference=ref, capacity_disagreement=mismatch,
                   board_exception=key in excepted, local_control_after="17:30" if flag else None,
                   local_control_reference=data["sources"]["morgridge"][0] if flag else None,
                   static_candidate=active and not mismatch, assigned_to_class=None, available_at_time=None,
                   enrollment_limit=None, actual_occupancy=None)
    if (set(extras) | excepted | boards) - seen:
        raise ValueError("Unmatched equipment source")


def screen(required_seats, *, features=(), subject=None):
    """Positive-only static room screen. Never infer scheduling rights or time availability."""
    if type(required_seats) is not int or required_seats < 1:
        raise ValueError("Specify a positive seat requirement")
    keys = set(features)
    if not keys <= set(FEATURES.values()) | set(OPTIONAL):
        raise ValueError("Unsupported or inactive characteristic")
    if "maps" in keys and subject not in ("416", "360"):
        raise ValueError("Map requests restricted by subject code")
    for row in rooms():
        if (row["static_candidate"] and row["capacity"] >= required_seats
                and all(row["attributes"][field] is True for field in keys)):
            yield row


def walk_examples():
    """Directed outdoor means from a historical handout. Never infer a door-to-door matrix."""
    for a, b, minutes in metadata()["walk_examples"]:
        yield dict(school_id="wisc.edu", start_landmark=a, end_landmark=b, minutes=minutes,
                   basis="historical_example", **source("walk"), verified_2026=None,
                   room_to_room_minutes=None, class_route_required=None)


def changeover():
    return dict(ordinary_break_minutes=15, paratransit_planning_minutes=30, evidence=source("passing"),
                walk_context_minutes=[5, 15], walk_context_reference=source("general"),
                guaranteed_minutes=None, required_gap=None)


def summarize():
    items = list(rooms())
    static = [r for r in items if r["static_candidate"]]
    return dict(rooms=len(items), building_labels=len({r["building"] for r in items}),
                service=dict(Counter(r["service"] for r in items)),
                with_av_details=sum(bool(r["detail_reference"]) for r in items),
                capacity_disagreement=[r["room_id"] for r in items if r["capacity_disagreement"]],
                local_control_after_1730=sum(bool(r["local_control_after"]) for r in items),
                static_candidates=len(static), features_positive={k: sum(r["attributes"][k] is True for r in static)
                for k in [*FEATURES.values(), *OPTIONAL]}, walk_examples=len(list(walk_examples())),
                confirmed_availability=None, verified_fig_rooms=None, verified_walking_matrix=None)


def progress_rows():
    yield dict(school_id="wisc.edu", term="2026-fall", scenario_id="madison_equipment_and_passing",
               run_id="madison-ga-v1-20261220", status="reference_only", evidence_type="real_partial",
               blocker="nominal_equipment_not_occupancy_or_door_to_door_routes",
               artifact_path="university/policies/MADISON.md", coverage=summarize())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--seats", type=int)
    cli.add_argument("--feature", action="append", default=[])
    cli.add_argument("--subject")
    cli.add_argument("--walk", action="store_true")
    args = cli.parse_args()
    if args.walk:
        result = dict(changeover=changeover(), examples=list(walk_examples()))
    elif args.seats is not None or args.feature:
        result = [r["room_id"] for r in screen(args.seats, features=args.feature, subject=args.subject)]
    else:
        result = list(progress_rows())
    print(json.dumps(result, indent=2))
