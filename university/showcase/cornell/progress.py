"""Index every fixed merger as a sensitivity, with no campus outcome."""
from itertools import combinations

from .data import build


def progress_rows():
    release = build()
    for scope, study in release["scopes"].items():
        for plan in study["plans"]:
            if plan["merges"] is None:
                continue
            slots = plan["slots"]
            pairs = combinations(range(1, slots + 1), 2)
            for (a, b), (people, edges) in zip(pairs, plan["merges"], strict=True):
                registrations = plan["load"][a-1] + plan["load"][b-1]
                yield dict(school_id="cornell.edu", term=release["term"],
                           scenario_id=f"fixed_merge_{scope}_{slots}_{a}_{b}",
                           run_id="recorded-basket-merger-v1", evidence_type=release["evidence_type"],
                           N=None, K=None, hard_violations=None, pass_95=None,
                           coverage=dict(setting=f"{scope} · {slots} slots · {a} + {b}",
                                         method="fixed_slot_union", scope=scope, slots=slots,
                                         first=a, second=b, registrations=registrations,
                                         distinct=registrations-people, double_booked=people,
                                         pairs=edges, assignment=plan["assignment"]),
                           status="sensitivity_only",
                           blocker="historical_registration_projection_without_full_requests_or_resources",
                           artifact_path="university/showcase/cornell/replay.json")
