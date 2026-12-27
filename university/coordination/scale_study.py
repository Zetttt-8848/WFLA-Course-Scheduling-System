"""All 41 by two resource-preserving synthetic assignment comparisons."""
from __future__ import annotations

import argparse
import gc
import json
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic

from ..campus.protocol import digest
from ..campus.runner import environment, peak_mib
from ..scale import followup, intervene, model
from ..scale.paired import loads
from .study import read, store
from .transfers import (ARMS, POLICIES, SEARCH_SECONDS, TOTAL_SECONDS, MEMORY_MIB,
                        PASSES, search)
from .transfer_audit import (check, demographics, individually_possible, reconstruct,
                             verify_transfers)

HERE = Path(__file__).parent
PROTOCOL = json.loads((HERE / "scale-protocol.json").read_text("utf8"))


def fingerprint():
    files = ["scale-protocol.json", "transfers.py", "transfer_audit.py", "scale_study.py"]
    source = {name: (HERE / name).read_text("utf8") for name in files}
    scale = {p.name: p.read_text("utf8") for p in sorted(model.HERE.iterdir())
             if p.suffix in (".py", ".json") and not p.name.startswith("test_")}
    return dict(code=digest(source), scale=digest(scale), campus=environment()["code_sha256"],
                protocol=digest(PROTOCOL))


def preregistration():
    keys = list(model.schools())
    check(len(set(keys)) == len(keys) == 41, "Unexpected population")
    units = []
    for key in keys:
        v3 = followup.released(key, guard=True)
        v1 = intervene.released(key)
        for arm in ARMS:
            units.append(dict(school=key, arm=arm, v3_hash=digest(v3[arm]),
                              v1_hash=digest(v1[arm])))
    return dict(fingerprint=fingerprint(), units=units, policies=list(POLICIES),
                search_seconds=SEARCH_SECONDS, total_seconds=TOTAL_SECONDS,
                passes=PASSES, memory_mib=MEMORY_MIB, workers=1, evidence_type="synthetic",
                pass_95=None)


def source(unit):
    """Reconstitute and check all earlier input, registration and witness layers."""
    key, arm = unit["school"], unit["arm"]
    source = followup.released(key, guard=True)[arm]
    prior = intervene.released(key)[arm]
    check(digest(source) == unit["v3_hash"] and digest(prior) == unit["v1_hash"],
          "Source changed during the comparison")
    summary, doc, ref, v3, review = followup.inspect(key, arm, source, guard=True)
    v1 = intervene.decode(doc, ref["witness"]["assignments"], prior["result"]["certificate"])
    check(digest(v1) == source["manifest"]["registration"]["protected_hash"] and
          summary["evidence_type"] == "synthetic" and review["pass_95"] is None and review["valid"],
          "Changed redesign or evidence category")
    earlier = {"original": ref["witness"], "v1": v1}
    for old in earlier.values():
        check(all(not before or now for before, now in
                  zip(old["assignments"], v3["assignments"], strict=True)),
              "v3 did not protect all previous awards")
    possible = individually_possible(doc, v3, review)
    fair, rows = demographics(doc, review, possible)
    incumbent_upper = summary["comfort"]["restricted_upper"]
    check(incumbent_upper >= review["K"], "Inconsistent verified v3 bound")
    anchors = dict(input_sha256=digest(doc), incumbent_sha256=digest(v3), audit_sha256=digest(review),
                   prior_sha256={k: digest(v) for k, v in earlier.items()},
                   N=review["N"], K=review["K"], hard_violations=review["hard_violations"],
                   raw_arithmetic=100 * review["K"] >= 95 * review["N"],
                   primary=review["preferred"], pass_95=None, protected_upper=incumbent_upper,
                   fixed_package_upper=review["K"], individually_possible=sum(
                       review["counts"].get(k, 0) for k in ("primary", "alternative", "compatible_not_selected")),
                   counterfactual=doc["counterfactual"], fairness=fair, groups=rows)
    return doc, v3, earlier, review, loads(doc, v3), anchors


def protection(policy, earlier):
    check(policy in POLICIES, "Unknown assignment policy")
    return [bool(row) and policy == "original_protected" for row in earlier["original"]["assignments"]]


def budget(stats, timing):
    check(type(stats["search_s"]) in (int, float) and 0 <= stats["search_s"] <= timing["total_s"]
          and type(stats["passes"]) is int and 0 <= stats["passes"] <= PASSES,
          "Invalid performance fields")
    if stats["timed_out"] or stats["search_s"] > SEARCH_SECONDS:
        return "search_budget_exceeded"
    if timing["total_s"] > TOTAL_SECONDS:
        return "delivery_budget_exceeded"
    if not timing["peak_mib"] or not 0 < timing["peak_mib"] <= MEMORY_MIB:
        return "memory_budget_exceeded"
    return "synthetic_only"


def comparison(policy, baseline, stored=None):
    doc, v3, earlier, review, old_loads, anchors = baseline
    start = monotonic()
    protected = protection(policy, earlier)
    stats = stored["log"] if stored is not None else search(doc, v3, review, protected)
    plan = reconstruct(v3, stats["pairs"], protected)
    result = verify_transfers(doc, v3, earlier, review, stats["pairs"], protected, plan,
                              old_loads=old_loads)
    if policy == "original_protected":
        check(not result["changes"]["original"]["lost"], "Protected award lost")
    if stored is not None:
        timing = stored["timing"]
    else:
        timing = dict(total_s=monotonic() - start, peak_mib=peak_mib())
    packet = dict(log=stats, timing=timing, status=budget(stats, timing), result=result)
    if stored is not None:
        check(packet == stored, "Exchange result differs on independent replay")
    return packet


def row(unit, anchors, name, result):
    prior = anchors["fairness"]
    stats = result["result"]
    now, changes = stats["fairness"], stats["changes"]
    return dict(school=unit["school"], arm=unit["arm"], policy=name, status=result["status"],
                K=stats["K"], N=stats["N"], raw_arithmetic=stats["raw_arithmetic"],
                pass_95=None, primary=stats["primary"], hard_violations=stats["hard_violations"],
                protected_upper=anchors["protected_upper"], fixed_package_upper=anchors["fixed_package_upper"],
                individually_possible=anchors["individually_possible"], groups=prior["group_count"],
                before_below=prior["below"], after_below=now["below"], zero_possible=prior["zero_possible"],
                unreachable=prior["unreachable"], prior_worst=prior["worst"], current_worst=now["worst"],
                prior_max_gap=prior["largest_capped_gap"], current_max_gap=now["largest_capped_gap"],
                before_deficit=prior["raw_deficit"], after_deficit=now["raw_deficit"],
                unavoidable=prior["structural_deficit"], swaps=len(result["log"]["pairs"]),
                losses={k: len(v["lost"]) for k, v in changes.items()},
                gains={k: len(v["gained"]) for k, v in changes.items()},
                peak={role: v["peak"]["new_active"]["p95"] for role, v in stats["experience"].items()},
                added_rooms=anchors["counterfactual"]["added_rooms"],
                search_s=result["log"]["search_s"], **result["timing"])


def run_unit(folder, op, unit):
    started = datetime.now(timezone.utc).isoformat()
    start = monotonic()
    baseline = source(unit)
    replay_s = monotonic() - start
    anchors = baseline[-1]
    path = folder / "cases" / (unit["school"] + "." + unit["arm"] + ".json")
    if op == "run" and not path.exists():
        policies = {p: comparison(p, baseline) for p in POLICIES}
        packet = dict(unit=unit, started_utc=started, baseline_s=replay_s, environment=environment(),
                      protocol=digest(PROTOCOL), anchors=anchors, policies=policies)
        store(path, packet)
    else:
        packet = read(path)
        check(packet["unit"] == unit and set(packet["policies"]) == set(POLICIES) and
              packet["protocol"] == digest(PROTOCOL) and packet["anchors"] == anchors,
              "Changed case or original award manifest")
        policies = {p: comparison(p, baseline, packet["policies"][p]) for p in POLICIES}
    rows = [row(unit, anchors, name, value) for name, value in policies.items()]
    print(unit["school"], unit["arm"], anchors["N"], anchors["K"],
          [r["swaps"] for r in rows], [r["after_below"] for r in rows],
          f"{monotonic() - start:.2f}s", flush=True)
    return rows


def run(folder, op):
    frozen = preregistration()
    registration = folder / "registration.json"
    if op == "run" and not registration.exists():
        store(registration, dict(frozen=frozen, started_utc=datetime.now(timezone.utc).isoformat()))
    check(frozen == read(registration)["frozen"], "Algorithm, source, school or budget mismatch")
    records = []
    for unit in frozen["units"]:
        records.extend(run_unit(folder, op, unit))
        gc.collect()
    check(len(records) == 164, "Incomplete progress matrix")
    result = dict(registration=digest(frozen), evidence_type="synthetic", pass_95=None,
                  units=len(frozen["units"]), rows=records)
    path = folder / "summary.json"
    if op == "run" and not path.exists():
        store(path, result)
    check(read(path) == result, "Summary differs from the underlying timetable certificates")
    print("Checked 82 v3 baselines and 164 separate synthetic comparisons.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("run", "verify"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    run(args.out, args.operation)
