"""Independent one-seat boundary experiments on the immutable single-section ledgers."""
from __future__ import annotations

import argparse
import json
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
from time import monotonic

from ..campus.audit import _available, _calendar, _expand, audit
from ..campus.protocol import digest, freeze
from ..campus.runner import peak_mib
from ..campus.witness import unpack
from .aggregation_study import ARCHIVE as ORIGINAL
from .allocation import memberships
from .fixtures import STRESS, stress
from .oracle import require
from .study import read, store

HERE = Path(__file__).parent
ARCHIVE = HERE / "capacity-results.json"
PROTOCOL = json.loads((HERE / "capacity-protocol.json").read_text("utf8"))


def alternatives(n):
    b, t = (94 * n + 99) // 100, (95 * n + 99) // 100
    return {"authorization_only": (b, t), "physical_only": (t, b),
            "one_short": (t, t - 1), "critical": (t, t)}


def budget(doc, label, physical, authorization):
    changed = {**doc, "rooms": deepcopy(doc["rooms"]), "sections": deepcopy(doc["sections"]),
               "scenario_id": "conditional-" + label}
    changed["rooms"][0]["capacity"] = physical
    changed["sections"][0]["options"][0]["capacity"] = min(physical, authorization)
    return changed


def baseline(n):
    d = stress(n)
    m = freeze(d, variant="stress")
    archive = read(ORIGINAL)
    name = f"stress-{n}"
    require(archive["registration"]["cases"][name] == digest(m), "Baseline input changed")
    record = next(x for x in archive["results"] if x["name"] == name)
    plan = unpack(record["table"], m)
    reviewed = audit(d, plan, m)
    require(reviewed["valid"] and digest(reviewed["outcomes"]) == record["outcomes"],
            "Baseline service replay changed")
    section, = d["sections"]
    offer, = section["options"]
    room, = d["rooms"]
    require(len(d["teachers"]) == 1 and offer["room"] == room["id"] and
            reviewed["K"] == offer["capacity"] == room["capacity"] == (94 * n + 99) // 100,
            "Wrong single-room baseline")
    return d, m, plan, reviewed


def priority(doc, review):
    """Eligibility ignores competition. Sort awards by prior worst group, then frozen ID."""
    section, = doc["sections"]
    offer, = section["options"]
    calendar = _calendar(doc["calendar"])
    meetings = list(_expand(doc["patterns"][offer["pattern"]], calendar))
    ratios = {(g["axis"], *g["labels"]): Fraction(g["K"], g["N"]) for g in review["groups"]}
    eligible = []
    for p in doc["students"]:
        req, = p["requests"]
        require(req == {"id": "R1", "courses": [section["course"]]} and
                p["min_credits"] == p["max_credits"] == 3,
                "A person could complete without the sole course")
        if _available(p, meetings, calendar):
            eligible.append(p)
        else:
            require(not review["outcomes"][p["id"]]["complete"], "Unavailable prior completion")
    remaining = [p for p in eligible if not review["outcomes"][p["id"]]["complete"]]
    order = sorted((min(ratios[key] for key in memberships(p, False)), p["id"]) for p in remaining)
    return len(eligible), [uid for rate, uid in order]


def check_change(d, ref, label, physical, authorization):
    expected = budget(d, label, physical, authorization)
    require(expected == ref, "Unregistered capacity or non-capacity change")


def trial(anchor, label, record=None):
    start = monotonic()
    d, original, old, prior = anchor
    n, initial = original["N"], prior["K"]
    physical, authorization = alternatives(n)[label]
    changed = budget(d, label, physical, authorization)
    m = freeze(changed, variant="stress")
    require(m["demand_hash"] == original["demand_hash"] and m["N"] == n and
            m["member_ids"] == original["member_ids"], "Population changed")
    h, waiting = priority(d, prior)
    upper = min(h, physical, authorization)
    require(initial <= upper and len(waiting) == h - initial, "Unexplained waiting list")
    added = waiting[:upper - initial]
    if record is not None:
        require(added == record["added"], "Award ledger or order changed")
    assignments = old["assignments"].copy()
    for uid in added:
        require(assignments[uid] == {}, "Cannot change an existing assignment")
        assignments[uid] = {"R1": [{"course": "A", "sections": ["A1"]}]}
    plan = dict(input_hash=m["input_hash"], open=old["open"].copy(), assignments=assignments)
    check_change(d, changed, label, physical, authorization)
    reviewed = audit(changed, plan, m)
    require(reviewed["valid"] and reviewed["N"] == n and reviewed["K"] == upper,
            "Missing audited witness attaining the resource bound")
    require(all(not assigned or assigned == assignments[uid] for uid, assigned in old["assignments"].items()),
            "An incumbent lost a seat or changed sections")
    require(plan["open"] == old["open"], "Timetable opening changed")
    before = {(g["axis"], *g["labels"]): g for g in prior["groups"]}
    require(all(g["K"] >= before[(g["axis"], *g["labels"])]["K"] and
                g["N"] == before[(g["axis"], *g["labels"])]["N"] for g in reviewed["groups"]),
            "Group loss or denominator change")
    t = (95 * n + 99) // 100
    answer = dict(scenario=label, baseline=initial, physical=physical, authorization=authorization,
                  effective=min(physical, authorization), individual=h, upper=upper,
                  K=reviewed["K"], N=n, shortfall=max(0, t - upper), hard_violations=0,
                  added=added, removed=0, raw_arithmetic=100 * upper >= 95 * n,
                  groups_below=sum(not g["threshold_met"] for g in reviewed["groups"]),
                  worst=[reviewed["groups"][0][k] for k in ("K", "N")],
                  demand_hash=m["demand_hash"], manifest_hash=digest(m), plan_hash=digest(plan),
                  outcomes_hash=digest(reviewed["outcomes"]), synthetic=True, pass_95=None)
    perf = record["timing"] if record is not None else dict(seconds=monotonic() - start, peak_mib=peak_mib())
    answer.update(timing=perf, within_budget=bool(0 < perf["peak_mib"] <= 1152 and 0 <= perf["seconds"] <= 120))
    if record is not None:
        require(record == answer, "Capacity sensitivity certificate differs")
    return answer


def release(record=None):
    results = []
    for n in STRESS:
        anchor = baseline(n)
        for label in alternatives(n):
            old = record["results"][len(results)] if record is not None else None
            item = trial(anchor, label, old)
            print(label, n, item["K"], item["shortfall"], item["within_budget"], flush=True)
            results.append(item)
        del anchor
    packet = dict(study=PROTOCOL["id"], protocol=digest(PROTOCOL),
                  source=digest(Path(__file__).read_text("utf8")), baseline=digest(read(ORIGINAL)),
                  results=results, evidence_type="synthetic", pass_95=None)
    if record is not None:
        require(packet == record, "Different input or test matrix")
    return packet


def rows():
    packet = read(ARCHIVE)
    require(packet["pass_95"] is None and packet["protocol"] == digest(PROTOCOL) and
            [(r["N"], r["scenario"]) for r in packet["results"]] ==
            [(n, label) for n in STRESS for label in alternatives(n)], "Invalid capacity matrix")
    for item in packet["results"]:
        scalar = ("physical", "authorization", "effective", "individual", "upper", "shortfall",
                  "baseline", "raw_arithmetic", "removed", "groups_below", "worst", "within_budget")
        yield dict(school_id="demographics.example", term="2026-fall",
                   scenario_id=f"capacity_{item['N']}_{item['scenario']}", run_id=packet["study"],
                   evidence_type="synthetic", coverage={k: item[k] for k in scalar},
                   N=item["N"], K=item["K"], hard_violations=item["hard_violations"], pass_95=None,
                   status=("budget_exceeded" if not item["within_budget"] else
                           "observed_only" if item["raw_arithmetic"] else "below_threshold"),
                   runtime_s=item["timing"]["seconds"], blocker="counterfactual_capacity_only",
                   artifact_path="university/coordination/capacity-results.json")


progress_rows = rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("export", "verify"))
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    if args.operation == "export":
        store(args.archive, release())
    else:
        release(read(args.archive))
