"""Verify an archived study without loading OR-Tools.

Recompute every assignment and metric from the data and anonymous moves.
The presence of a valid witness cannot certify optimality or infeasibility.
Only the direct-only feasible set is small enough for independent enumeration.
"""

from .experiment import (
    BUDGET,
    METHODS,
    SUCCESS,
    cases,
    check_method,
    load_inputs,
    problem,
    protocol_hash,
    require,
)


def expand(case, index, solution):
    rooms = sorted(case["rooms"])
    changes = []
    for move in solution.get("moves", []):
        j = move["index"]
        rank = move["room_index"]
        require(type(j) is int and 0 <= j < len(case["events"]), "Bad lecture index")
        require(type(rank) is int and 0 <= rank < len(rooms), "Bad room index")
        require(
            type(move["shift"]) is int and type(move["room_changed"]) is bool, "Bad move format"
        )
        event = case["events"][j]
        changes.append(
            dict(
                id=event["id"],
                start=event["start"] + move["shift"],
                old_start=event["start"],
                room=rooms[rank],
                old_room=event["room"],
                direct=j == index,
            )
        )
    return dict(status=solution["status"], metrics=solution["metrics"], changes=changes)


def replay(cache, study):
    inputs, accepted = load_inputs(cache)
    require(study["inputs"] == inputs, "Unexpected inputs or baseline scores")
    require(
        study["protocol_sha256"] == protocol_hash()
        and study["protocol"] == "udine-v1"
        and study["seconds_per_method"] == BUDGET,
        "Unexpected protocol",
    )
    require(len(study["records"]) == 144, "Wrong case count")
    counts = dict(cases=0, direct_verified=0, full_verified=0)
    for record, (expected, instance, rows, options) in zip(
        study["records"], cases(accepted), strict=True
    ):
        index = expected["index"]
        kind = expected["outage"]
        case = problem(instance, rows, index, kind)
        for method in METHODS:
            report = expand(case, index, record[method])
            expected[method] = check_method(
                instance,
                rows,
                index,
                kind,
                inputs[expected["instance"]],
                options,
                method == "direct",
                case,
                report,
            )
            if report["status"] in SUCCESS:
                counts[method + "_verified"] += 1
        require(record == expected, f"Archived case mismatch: {expected['case']}")
        counts["cases"] += 1
    return counts
