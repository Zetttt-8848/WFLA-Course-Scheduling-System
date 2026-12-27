"""Run and independently replay the frozen campus experiments, one job at a time."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic

from ..campus import recovery, runner as reference
from ..campus.choices import Instance
from ..campus.disrupt import design, impact
from ..campus.incidents import _old_loads
from ..campus.metrics import measure
from ..campus.protocol import SPEC, digest, freeze, group_counts
from ..campus.witness import compact, unpack
from .allocation import gaps
from .fixtures import DEVELOPMENT, STRESS, recovery_system, stress
from .oracle import exhaustive, require
from .runner import execute, repair, verify, independent_entry_check, provenance

HERE = Path(__file__).parent
PROTOCOL = json.loads((HERE / "preregistration.json").read_text("utf8"))
METHODS = ("fair_flow", "coordination")
SOURCE = ("__init__.py", "engine.py", "allocation.py", "runner.py",
          "fixtures.py", "oracle.py", "study.py", "preregistration.json")


def fingerprint():
    meta = provenance()
    files = {name: (HERE / name).read_text("utf8") for name in SOURCE}
    return dict(protocol=digest(PROTOCOL), study=digest(files), campus=meta["code_sha256"])


def store(path, record):
    """No replacement. Finished checkpoints are immutable across a resume."""
    reference.save(path, dict(sha256=digest(record), record=record))


def read(path):
    item = reference.read(path)
    require(item["sha256"] == digest(item["record"]), "Checkpoint record changed")
    return item["record"]


def cases():
    for name in DEVELOPMENT:
        for method in METHODS:
            yield f"{name}.{method}"
    for level in SPEC["levels"]:
        for event in SPEC["events"]:
            yield f"incident.{event}.{level}"
    yield "incident." + SPEC["extreme"]["id"] + ".extreme"
    for n in STRESS:
        for method in METHODS:
            yield f"stress-{n}.{method}"


def possible(doc, affected=()):
    """An alternate full path enumerator independent of the pooled flow graph."""
    inst = Instance(doc)
    individual = {}
    for uid in inst.people:
        found = next(inst.routes(uid, must_complete=True), None)
        individual[uid] = dict(complete=bool(found and found.complete))
    rows = group_counts(inst.people, individual, affected)
    return sorted([([g["axis"], *g["labels"]], g["N"], g["K"]) for g in rows])


def key_metrics(doc, review, limits):
    if not (review and review["valid"]):
        return None
    result = gaps(review, limits)
    result["groups"] = len(limits)
    result["zero_possible"] = len(result["zero_possible"])
    result["unreachable"] = len(result["unreachable"])
    return result


def comfort(doc, review):
    if review and review["valid"]:
        data = measure(doc, review)
        return {role: {k: data[role]["all"][k] for k in ("peak", "adjacent_high", "days")}
                for role in ("student", "instructor")}
    return None


def score(doc, b, bounds):
    summary, raw = b["summary"], b["solver"]
    k, n = summary["K"], summary["N"]
    result = dict(N=n, K=k, hard_violations=summary["hard_violations"], pass_95=None,
                  raw_arithmetic=None if k is None or not n else 100 * k >= 95 * n,
                  status=summary["status"], optimum=raw.get("complete_search"),
                  solver=raw["status"], runtime_s=raw["runtime_s"], peak_mib=raw["peak_mib"],
                  within_memory=summary.get("within_memory"), candidate_s=raw["candidate_s"],
                  flow_arcs=raw.get("flow_arcs"), groups_compiled=raw.get("groups"),
                  fairness=key_metrics(doc, b["audit"], bounds),
                  comfort=comfort(doc, b["audit"]))
    if "change" in b:
        change = b["change"]
        keys = ("affected", "recovered", "newly_unserved", "changed_sections",
                "within_deadline", "new_N", "new_K", "incumbent_K", "all_service_tests",
                "recovery_s", "within_change_limit", "entrant_threshold", "combined_threshold",
                "recovery_ok", "recovery_rate", "changed_share", "max_changed_share")
        result["incident"] = {k: change.get(k) for k in keys}
    return result


def seal_result(doc, b, bounds):
    if "change" in b:
        b["change"] = independent_entry_check(b["change"])
    packet = compact(b)
    # Full individual upper limits are stored once alongside all methods.
    if "individual_bounds" in packet["log"]:
        require(packet["log"].pop("individual_bounds") == bounds, "Different eligibility ceiling")
    return dict(witness=packet, change=b.get("change"), environment=b["environment"],
                score=score(doc, b, bounds))


def inspect(doc, record, bounds, *, method, context=None, event=None, loads=None):
    item = record["witness"]
    m = freeze(doc, variant=item["variant"])
    raw = {**item["log"], "plan": unpack(item["table"], m)}
    require(item["manifest_hash"] == digest(m) and item["input_hash"] == m["input_hash"]
            and item["roster_hash"] == m["demand_hash"] and raw["seed"] == m["seed"]
            and raw["seconds"] <= m["limits"]["seconds"] and raw["workers"] == 1,
            "Incorrect manifest, seed or resource profile")
    victims = context["affected"] if context else ()
    old = context["baseline"] if context else None
    if method == "coordination":
        raw["individual_bounds"] = bounds
        review, summary = verify(doc, m, raw, before=old, affected=victims,
                                 preserve=context["intact"] if context else ())
    else:
        review, summary = reference.signpost(doc, m, raw, affected=victims)
    require(summary == item["summary"] and digest(review["outcomes"] if review else None) ==
            item["outcomes_hash"], "Summary or complete roster changed")
    b = dict(summary=summary, solver=raw, audit=review, manifest=m)
    if context is not None:
        recorded = record["change"]
        change = recovery.changes(context, event, b, loads, recovery._limits(event),
                                  recorded["recovery_s"])
        b["change"] = independent_entry_check(change)
        require(digest(b["change"]) == digest(recorded), "Disruption replay changed")
    require(score(doc, b, bounds) == record["score"], "Diagnostic metrics changed")


def materialize(name):
    key, *parts = name.split(".")
    if key == "incident":
        d, p = recovery_system()
        event = design(d, p, *parts, seed=SPEC["seeds"]["development"], cutoff="2026-09-14")
        ctx = impact(d, p, event)
        return ctx["changed"], dict(original=d, plan=p, event=event, context=ctx)
    if key.startswith("stress-"):
        return stress(int(key[7:])), None
    return DEVELOPMENT[key](), None


def register(name, doc, incident):
    variant = "stress" if name.startswith("stress-") else "development"
    m = freeze(doc, variant=variant)
    return dict(name=name, suite=PROTOCOL["id"], manifest=digest(m), input=m["input_hash"],
                variant=variant, limits=m["limits"], seed=m["seed"], evidence_type="synthetic",
                N=m["N"], pass_95=None, event=incident["event"] if incident else None)


def unit(folder, name, mode):
    start = monotonic()
    require(name in set(cases()), "Unexpected unit")
    doc, event = materialize(name)
    registration = register(name, doc, event)
    path = folder / "records" / (name + ".json")
    manifest = folder / "manifests" / (name + ".json")
    if mode == "run" and not manifest.exists():
        store(manifest, registration)
    require(read(manifest) == registration, "Preregistered unit changed")
    bounds = [list(x) for x in possible(doc, event["context"]["affected"] if event else ())]
    if mode == "run" and not path.exists():
        if event:
            d, p, incident = (event[k] for k in ("original", "plan", "event"))
            ref = recovery.repair(d, p, incident, strategies=["none", "global"], mode="fair_flow",
                                  service_first=True, entry_guard=bool(incident["new_students"]))
            new = repair(d, p, incident, strategies=["global"])
            require(ref["impact"] == new["impact"], "Mismatched incident comparison")
            runs = {"withdraw": ref["methods"]["none"], "fair_flow": ref["methods"]["global"],
                    "coordination": new["methods"]["global"]}
        else:
            method = name.rsplit(".", 1)[1]
            solver = execute if method == "coordination" else reference.execute
            runs = {method: solver(doc, mode="fair_flow", variant=registration["variant"])}
        results = {m: seal_result(doc, b, bounds) for m, b in runs.items()}
        store(path, dict(registration=digest(registration), bounds=bounds, results=results))
        del runs, results
    payload = read(path)
    methods = {"withdraw", *METHODS} if event else {name.rsplit(".", 1)[1]}
    require(payload["registration"] == digest(registration) and set(payload["results"]) == methods
            and payload["bounds"] == bounds, "Unit registration or bound changed")
    inputs = {}
    if event:
        inputs = dict(context=event["context"], event=event["event"],
                      loads=_old_loads(event["original"], event["plan"],
                                       event["context"], event["event"]))
    for method, record in payload["results"].items():
        inspect(doc, record, bounds, method=method, **inputs)
    print(name, {m: (r["score"]["solver"], r["score"]["K"]) for m, r in payload["results"].items()},
          f"{monotonic() - start:.2f}s", flush=True)


def overview(folder):
    rows = []
    for name in cases():
        packet = read(folder / "records" / (name + ".json"))
        for method, result in packet["results"].items():
            rows.append(dict(name=name, method=method, **result["score"]))
    return dict(source=fingerprint(), evidence_type="synthetic", pass_95=None, units=list(cases()),
                reference_oracle=digest(read(folder / "enumeration.json")), rows=rows)


def run(folder, mode):
    registration = folder / "registration.json"
    frozen = dict(source=fingerprint(), protocol=PROTOCOL, units=list(cases()))
    if mode == "run" and not registration.exists():
        store(registration, dict(frozen=frozen, started_utc=datetime.now(timezone.utc).isoformat()))
    require(read(registration)["frozen"] == frozen, "Source fingerprint or cases changed")
    oracle = exhaustive()
    path = folder / "enumeration.json"
    if mode == "run" and not path.exists():
        store(path, oracle)
    if mode == "run":
        require(read(path) == oracle, "Exhaustive reference results changed")
    else:
        for field in ("groups", "joint"):
            for a, b in zip(read(path)[field], oracle[field], strict=True):
                # Solver versions may pick different optimal ties.
                require({k: v for k, v in a.items() if k != "witness"} ==
                        {k: v for k, v in b.items() if k != "witness"}, "Oracle disagreement")
    for name in cases():
        if name.startswith("stress-"):
            command = [sys.executable, "-B", "-m", "university.coordination.study",
                       mode, "--out", str(folder), "--unit", name]
            subprocess.run(command, check=True,
                           creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        else:
            unit(folder, name, mode)
    values = overview(folder)
    summary = folder / "summary.json"
    if mode == "run" and not summary.exists():
        store(summary, values)
    require(read(summary) == values, "Incomplete or altered overview")
    print("Checked", len(values["rows"]), "synthetic results. Formal pass unavailable.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("run", "verify"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--unit", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.unit:
        require(read(args.out / "registration.json")["frozen"]["source"] == fingerprint(),
                "Sources changed")
        unit(args.out, args.unit, args.operation)
    else:
        run(args.out, args.operation)


if __name__ == "__main__":
    main()
