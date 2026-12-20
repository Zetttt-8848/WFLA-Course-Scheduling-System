"""Reference estimates for route review. Never an automatic feasibility test."""
from __future__ import annotations

from argparse import ArgumentParser
import json
from pathlib import Path
from urllib.parse import urlsplit


def routes():
    source = json.loads(Path(__file__).with_suffix(".json").read_text("utf8"))
    if source["scope"] != "advisory_only":
        raise ValueError("Unrecognized travel evidence")
    for r in source["routes"]:
        if r["basis"] not in {"advice", "estimate", "example"} or r["direction"] not in {"both", "forward"}:
            raise ValueError("Invalid route scope")
        if not 0 < r["low"] <= r["high"]:
            raise ValueError("Invalid published minutes")
        for key in ("url", "policy_url"):
            if key not in r:
                continue
            link = urlsplit(r[key])
            if link.scheme != "https" or not link.hostname.endswith("." + r["school_id"]):
                raise ValueError("Review travel source")
        yield dict(r, version=source["version"], scope_type=source["scope"])


def progress_rows():
    by_school = {}
    for entry in routes():
        by_school.setdefault(entry["school_id"], []).append(entry)
    for key, items in sorted(by_school.items()):
        yield dict(school_id=key, term="2026-fall", scenario_id="published_travel_estimates",
                   run_id=items[0]["version"] + "-advisory", evidence_type="real_partial",
                   coverage=dict(routes=len(items), directions=[r["direction"] for r in items]),
                   status="reference_only", blocker="not_verified_door_to_door",
                   artifact_path="university/policies/travel.json")


def review(school_id, origin, destination, gap):
    """Compare free minutes with estimates. Missing routes and unverified legs stay open."""
    if type(gap) is not int or gap < 0:
        raise ValueError("Supply a nonnegative gap in whole minutes")
    evidence = []
    for r in routes():
        if r["school_id"] != school_id:
            continue
        pair = (r["origin"], r["destination"])
        if not (pair == (origin, destination) or
                r["direction"] == "both" and pair == (destination, origin)):
            continue
        state = "below" if gap < r["low"] else "within" if gap < r["high"] else "at_or_above"
        evidence.append(dict(r, comparison=state, gap_to_upper_minutes=gap - r["high"]))
    return {"school_id": school_id, "origin": origin, "destination": destination,
            "gap": gap, "options": evidence, "verified_feasibility": None}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--school")
    parser.add_argument("--origin")
    parser.add_argument("--destination")
    parser.add_argument("--gap", type=int)
    args = parser.parse_args()
    if any(v is not None for v in (args.origin, args.destination, args.gap)):
        if not all((args.school, args.origin, args.destination)) or args.gap is None:
            parser.error("Provide school, origin, destination, and gap together")
        result = review(args.school, args.origin, args.destination, args.gap)
    else:
        result = [r for r in routes() if not args.school or args.school == r["school_id"]]
    print(json.dumps(result, ensure_ascii=False, indent=2))
