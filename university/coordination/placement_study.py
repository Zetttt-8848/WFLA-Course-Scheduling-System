"""Frozen paired comparison of physical placement and student route representations."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import gc
import json
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic

from ..campus.audit import audit
from ..campus.disrupt import impact
from ..campus.protocol import SPEC, at_least, digest, freeze
from ..campus.runner import peak_mib
from ..campus.witness import pack, unpack
from . import placement_cases as cases
from . import placements as api
from .aggregation_study import fingerprint
from .oracle import require
from .placement_oracle import exhaustive
from .study import read, store

HERE = Path(__file__).parent
PROTOCOL = json.loads((HERE / "placements-protocol.json").read_text("utf8"))
FILES = ("placements-protocol.json", "placement-cuts.md", "placement_cases.py",
         "placements.py", "placement_study.py", "placement_oracle.py")


@dataclass
class Case:
    name: str
    doc: dict
    scope: api.Protection | None
    variant: str
    previous: int | None = None
    detection_s: float = 0
    event: dict | None = None


def synthetic(n, shocks):
    require(n in cases.SIZES and shocks in cases.SHOCKS, "Unregistered multi-room scenario")
    d, plan = cases.system(n)
    name = f"multi-{n}-{shocks}"
    if not shocks:
        return Case(name, d, api.Protection(), "stress")
    event = cases.incident(d, plan, shocks)
    start = monotonic()
    context = impact(d, plan, event)
    share = SPEC["levels"][event["level"]]["max_changed_share"]
    ceiling = round(100 * share) * len(plan["open"]) // 100
    scope = api.incident_protection(context, plan, ceiling)
    return Case(name, context["changed"], scope, "stress", context["before"]["K"],
                monotonic() - start, event)


def public():
    for name, doc, plan in cases.public():
        if plan is None:
            yield Case(name, doc, None, "development")
            continue
        reviewed = audit(doc, plan)
        guard = api.public_protection(doc, plan, reviewed)
        yield Case(name, doc, guard, "development", reviewed["K"])


def pairs():
    for name in cases.public_names():
        for method in api.METHODS:
            yield name, method
    for n in cases.SIZES:
        for shocks in cases.SHOCKS:
            for method in api.METHODS:
                yield f"multi-{n}-{shocks}", method


def registration():
    return dict(id=api.VERSION, protocol=digest(PROTOCOL), prior=fingerprint(),
                source=digest({name: (HERE / name).read_text("utf8") for name in FILES}),
                units=[list(x) for x in pairs()], pass_95=None)


def header(case, method, m):
    return dict(name=case.name, method=method, school=case.doc["school_id"], variant=case.variant,
                original_K=case.previous, N=m["N"], input=digest(m), demand=m["demand_hash"],
                category=m["evidence_type"], budget=m["limits"], seed=m["seed"],
                incident=digest(case.event), prior=digest(case.scope.before if case.scope else None),
                resources={k: len(case.doc[k]) for k in ("teachers", "rooms", "courses", "sections")},
                physical_options=sum(len(s["options"]) for s in case.doc["sections"]),
                pass_95=None)


def effects(case, review, plan):
    if not case.event:
        return None
    scope = case.scope
    result = dict(affected=len(scope.victims), intact=len(scope.preserve),
                  edit_ceiling=scope.ceiling, affected_hash=digest(sorted(scope.victims)),
                  recovered_offline=None, newly_unserved=None, changed_sections=None,
                  student_changes=None, instructor_changes=None)
    if not review or not review["valid"]:
        return result
    people = {u for u, v in review["outcomes"].items() if v["complete"]}
    modified = {s for s, o in scope.before["open"].items() if plan["open"].get(s) != o}
    changed = {u for u in plan["assignments"] if
               plan["assignments"][u] != scope.before["assignments"][u] or
               any(sid in modified for group in scope.before["assignments"][u].values()
                   for item in group for sid in item["sections"])}
    staff = {t for s in case.doc["sections"] if s["id"] in modified
             for o in s["options"] if o["id"] in (scope.before["open"][s["id"]], plan["open"].get(s["id"]))
             for t in o["teachers"]}
    result.update(recovered_offline=len(people & scope.victims), newly_unserved=len(scope.preserve - people),
                  changed_sections=len(modified), student_changes=len(changed), instructor_changes=len(staff),
                  student_change_hash=digest(sorted(changed)), instructor_change_hash=digest(sorted(staff)))
    return result


def summarize(case, raw, a, summary, guards, change, elapsed, peak):
    eq = summary.get("equity", {})
    result = dict(K=summary["K"], hard_violations=summary["hard_violations"], pass_95=None,
                  solver=raw["status"], completion_status=summary["status"],
                  complete_search=raw["complete_search"], runtime_s=raw["runtime_s"],
                  candidate_s=raw["candidate_s"], submitted_s=elapsed, peak_mib=peak,
                  flow_arcs=raw.get("flow_arcs"), academic_options=raw.get("academic_options"),
                  eligible_options=raw.get("eligible_options"), largest_class=raw.get("largest_class"),
                  stop_reason=raw.get("limit_reason"), groups_below=eq.get("groups_below"),
                  worst=eq.get("worst"), first_choices=summary.get("first_choices"),
                  protected=guards, incident=change, published_upper=raw.get("resource_proof"))
    if a and a["valid"]:
        result["raw_arithmetic"] = at_least(a["K"], a["N"])
        result["occupied_sections"] = sum(bool(row["assigned"]) for row in a["occupancy"].values())
        result["unserved"] = a["N"] - a["K"]
    else:
        result["raw_arithmetic"] = None
    if change is not None:
        deadline = SPEC["levels"][case.event["level"]]["recovery_seconds"]
        on_time = bool(elapsed <= deadline and peak is not None and 0 < peak <= raw["memory_mib"])
        recovered = change["recovered_offline"] if on_time else 0
        ok = bool(on_time and a and a["valid"] and result["raw_arithmetic"] and
                  at_least(recovered, change["affected"]) and change["newly_unserved"] == 0
                  and change["changed_sections"] <= change["edit_ceiling"])
        change.update(delivery_seconds=deadline, within_deadline=on_time,
                      recovered_by_deadline=recovered, all_service_tests=ok)
    return result


def prepare(case, method, manifest):
    if not case.scope:
        return dict(summary=dict(K=None, hard_violations=None, pass_95=None,
                                 completion_status="missing_reference"))
    start = monotonic()
    bundle = api.execute(case.doc, method=method, variant=case.variant, scope=case.scope,
                         manifest=manifest)
    a, raw = bundle["audit"], bundle["solver"]
    report = effects(case, a, raw["plan"])
    duration = case.detection_s + monotonic() - start
    peak = peak_mib()
    result = summarize(case, raw, a, bundle["summary"], bundle["commitments"], report, duration, peak)
    packed = pack(raw["plan"], manifest)
    log = {k: v for k, v in raw.items() if k not in ("plan", "excluded_options")}
    return dict(summary=result, log=log, table=packed, outcomes=digest(a["outcomes"] if a else None),
                environment=bundle["environment"], detection_s=case.detection_s)


def verify(case, m, method, result):
    if not case.scope:
        require(result["summary"]["completion_status"] == "missing_reference", "Missing incumbent")
        return
    s = result["summary"]
    raw = dict(result["log"], plan=unpack(result["table"], m))
    require(raw["method"] == method and raw["seed"] == m["seed"] and
            all(value == raw[key] for key, value in m["limits"].items()), "Changed budget")
    require(s["submitted_s"] >= result["detection_s"] + raw["runtime_s"], "Invalid elapsed time")
    a, summary, guards = api.review(case.doc, m, raw, case.scope)
    change = effects(case, a, raw["plan"])
    check = summarize(case, raw, a, summary, guards, change, s["submitted_s"], s["peak_mib"])
    require(check == s and digest(a["outcomes"] if a else None) == result["outcomes"],
            "Audited physical roster, exposure or effect changed")
    return check


def unit(folder, case, method, op):
    m = freeze(case.doc, variant=case.variant)
    info = header(case, method, m)
    path = folder / "records" / (case.name + "." + method + ".json")
    registration_path = folder / "manifests" / path.name
    if op == "run" and not registration_path.exists():
        store(registration_path, info)
    require(read(registration_path) == info, "Case conditions changed")
    if op == "run" and not path.exists():
        data = prepare(case, method, m)
        store(path, dict(info=info, result=data))
        del data
    payload = read(path)
    require(payload["info"] == info, "Incorrect result pairing")
    result = payload["result"]
    verify(case, m, method, result)
    s = result["summary"]
    print(case.name, method, s["K"], s.get("solver"), s.get("flow_arcs"),
          round(s.get("runtime_s", 0), 3), round(s.get("submitted_s", 0), 3), flush=True)


def overview(folder):
    rows = []
    for name, method in pairs():
        payload = read(folder / "records" / (name + "." + method + ".json"))
        rows.append(dict(info=payload["info"], result=payload["result"]["summary"]))
    for x, y in zip(rows[::2], rows[1::2], strict=True):
        require({k: v for k, v in x["info"].items() if k != "method"} ==
                {k: v for k, v in y["info"].items() if k != "method"}, "Unequal comparison inputs")
    return rows


def run(folder, op):
    reg = registration()
    path = folder / "suite.json"
    if op == "run" and not path.exists():
        store(path, reg)
    require(read(path) == reg, "Different registered code or comparison matrix")
    oracle = exhaustive()
    oracle_path = folder / "oracle.json"
    if op == "run" and not oracle_path.exists():
        store(oracle_path, oracle)
    require(read(oracle_path) == oracle, "Different exhaustive assignment objective")
    for study_case in public():
        for method in api.METHODS:
            unit(folder, study_case, method, op)
        gc.collect()
    for n in cases.SIZES:
        for shocks in cases.SHOCKS:
            for method in api.METHODS:
                command = [sys.executable, "-B", "-m", "university.coordination.placement_study",
                           op, "--out", str(folder), "--synthetic", str(n), str(shocks), method]
                subprocess.run(command, check=True,
                               creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
    results = overview(folder)
    summary_path = folder / "summary.json"
    if op == "run" and not summary_path.exists():
        store(summary_path, results)
    require(results == read(summary_path), "Incorrect physical comparison overview")
    print("Audited", len(results), "method and scenario pairs. All formal results are null.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation", choices=("run", "verify"))
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--synthetic", nargs=3, help=argparse.SUPPRESS)
    args = cli.parse_args()
    if args.synthetic:
        n, shocks, method = args.synthetic
        require(method in api.METHODS and read(args.out / "suite.json") == registration(),
                "Wrong synthetic policy or source")
        unit(args.out, synthetic(int(n), int(shocks)), method, args.operation)
    else:
        run(args.out, args.operation)
