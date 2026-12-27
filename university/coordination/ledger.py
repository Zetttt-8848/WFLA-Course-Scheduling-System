"""Compact, replayable release and progress rows for the 44 registered campus cases."""
from __future__ import annotations

import argparse
from pathlib import Path

from ..campus import recovery, runner
from ..campus.incidents import _old_loads
from ..campus.protocol import digest, freeze
from ..campus.witness import unpack
from . import study
from .oracle import require
from .runner import independent_entry_check, verify

HERE = Path(__file__).parent
ARCHIVE = HERE / "campus-results.json"
LOG = ("mode", "status", "seed", "workers", "memory_mib", "seconds", "runtime_s",
       "candidate_s", "peak_mib", "completion_hash", "complete_search", "groups", "flow_arcs")
MEASUREMENTS = {"candidate_s", "runtime_s", "peak_mib", "recovery_s"}


def brief(score):
    """Keep every reported denominator and result. Only compress repeated distributions."""
    row = {k: v for k, v in score.items() if k != "comfort"}
    for role in ("student", "instructor"):
        if score["comfort"]:
            values = score["comfort"][role]
            row[role + "_load_p95"] = values["peak"]["p95"]
            row[role + "_adjacent_high"] = values["adjacent_high"]["total"]
    return row


def compact(name, method, record):
    x = record["witness"]
    log = {k: x["log"][k] for k in LOG if k in x["log"]}
    stages = [[s["name"], s["status"], s.get("value"), s.get("bound")]
              for s in x["log"]["stages"]]
    return dict(name=name, method=method, log=log, stages=stages, table=x["table"],
                outcomes=x["outcomes_hash"], score=brief(record["score"]))


def export(folder):
    registration = study.read(folder / "registration.json")
    require(study.overview(folder) == study.read(folder / "summary.json"),
            "Local summary does not match the individual records")
    units = []
    for name in study.cases():
        original = study.read(folder / "records" / (name + ".json"))
        manifest = study.read(folder / "manifests" / (name + ".json"))
        require(digest(manifest) == original["registration"], "Registration changed")
        results = [compact(name, m, r) for m, r in original["results"].items()]
        units.append(dict(name=name, manifest=original["registration"], bounds=digest(original["bounds"]),
                          results=results))
    return dict(protocol=study.PROTOCOL["id"], synthetic=True, pass_95=None,
                started_utc=registration["started_utc"], source=registration["frozen"]["source"],
                enumeration=digest(study.read(folder / "enumeration.json")), units=units)


def validate(archive):
    require(archive["protocol"] == study.PROTOCOL["id"] and archive["synthetic"] is True and
            archive["pass_95"] is None, "Changed evidence scope")
    require([u["name"] for u in archive["units"]] == list(study.cases()), "Incomplete case matrix")
    for unit in archive["units"]:
        name = unit["name"]
        expected = ["withdraw", *study.METHODS] if name.startswith("incident.") else [name.split(".")[-1]]
        require([r["method"] for r in unit["results"]] == expected, "Missing or repeated method")
        for r in unit["results"]:
            s = r["score"]
            require(r["name"] == name and s["pass_95"] is None and s["solver"] == r["log"]["status"],
                    "Result classification mismatch")
            if s["K"] is not None:
                require(type(s["K"]) is int and 0 <= s["K"] <= s["N"] and
                        s["raw_arithmetic"] == (100 * s["K"] >= 95 * s["N"]),
                        "Invalid arithmetic")


def replay_unit(unit):
    name = unit["name"]
    doc, event = study.materialize(name)
    reg = study.register(name, doc, event)
    m = freeze(doc, variant=reg["variant"])
    require(unit["manifest"] == digest(reg), "Input or registration changed")
    victims = event["context"]["affected"] if event else ()
    bounds = [list(x) for x in study.possible(doc, victims)]
    require(digest(bounds) == unit["bounds"], "Changed individual upper limits")
    loads = (_old_loads(event["original"], event["plan"], event["context"], event["event"])
             if event else None)
    for row in unit["results"]:
        raw = {**row["log"], "plan": unpack(row["table"], m)}
        require(raw["seed"] == m["seed"] and raw["workers"] == 1 and
                raw["seconds"] <= m["limits"]["seconds"], "Solver profile mismatch")
        if row["method"] == "coordination":
            raw["individual_bounds"] = bounds
            a, summary = verify(doc, m, raw, affected=victims,
                                preserve=event["context"]["intact"] if event else ())
        else:
            a, summary = runner.signpost(doc, m, raw, affected=victims)
        require(digest(a["outcomes"] if a else None) == row["outcomes"], "Changed ID-level service")
        b = dict(audit=a, summary=summary, manifest=m, solver=raw)
        if event:
            elapsed = row["score"]["incident"]["recovery_s"]
            disruption = event["event"]
            report = recovery.changes(event["context"], disruption, b, loads,
                                      recovery._limits(disruption), elapsed)
            b["change"] = independent_entry_check(report)
        require(brief(study.score(doc, b, bounds)) == row["score"], "Different score in " + name)


def replay(archive):
    validate(archive)
    require(archive["source"] == study.fingerprint(), "Preregistered source fingerprint changed")
    for unit in archive["units"]:
        replay_unit(unit)
        print("Replayed", unit["name"], flush=True)


def rows():
    archive = study.read(ARCHIVE)
    validate(archive)
    for unit in archive["units"]:
        name = unit["name"]
        stem = name.split(".")[0]
        if stem == "incident":
            school = "contingency.example"
        elif stem.startswith("stress-"):
            school = "demographics.example"
        else:
            school = study.DEVELOPMENT[stem]()["school_id"]
        for result in unit["results"]:
            method, s = result["method"], result["score"]
            incident = s.get("incident", {})
            keep = ("raw_arithmetic", "solver", "optimum", "flow_arcs", "groups_compiled",
                    "fairness", "student_adjacent_high", "instructor_adjacent_high",
                    "candidate_s", "peak_mib", "within_memory")
            coverage = {k: s.get(k) for k in keep}
            if incident:
                coverage["incident"] = incident
            state = "observed_only" if incident.get("all_service_tests") else (
                "recovery_failed" if incident else s["status"])
            yield dict(school_id=school, term=study.PROTOCOL.get("term", "2026-fall"),
                       scenario_id="coordination_" + (name if incident else stem),
                       run_id=archive["protocol"] + "." + method,
                       evidence_type="synthetic", coverage=coverage, status=state, pass_95=None,
                       blocker="fixed_synthetic_experiment_only",
                       artifact_path="university/coordination/campus-results.json",
                       **{k: s.get(k) for k in ("N", "K", "hard_violations", "runtime_s",
                                                "student_load_p95", "instructor_load_p95")},
                       **{k: incident.get(k) for k in ("affected", "recovered", "newly_unserved")})


progress_rows = rows


def _deltas(a, b, prefix=""):
    if isinstance(a, dict) and isinstance(b, dict):
        for key in sorted(a.keys() | b.keys()):
            yield from _deltas(a.get(key), b.get(key), prefix + key + ".")
    elif a != b:
        yield prefix.rstrip(".")


def compare(reference, regenerated):
    """Report every row including timing-only changes and different optimal ties."""
    validate(reference)
    validate(regenerated)
    require(reference["source"] == regenerated["source"], "Different solver or source")
    differences = 0
    for x, y in zip(reference["units"], regenerated["units"], strict=True):
        require(x["manifest"] == y["manifest"] and x["bounds"] == y["bounds"], "Different case")
        for a, b in zip(x["results"], y["results"], strict=True):
            changed = list(_deltas(a["score"], b["score"]))
            measures = [k for k in changed if k.split(".")[-1] in MEASUREMENTS]
            substantive = [k for k in changed if k not in measures]
            differences += bool(substantive)
            print(a["name"], a["method"], "changed", substantive, "timing_or_memory", measures,
                  "different_witness", a["table"] != b["table"],
                  "different_stages", a["stages"] != b["stages"])
    require(not differences, f"Changed results in {differences} rows, including any deadline differences")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("export", "verify", "compare"))
    parser.add_argument("--from-dir", type=Path)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    if args.operation in ("export", "compare") and not args.from_dir:
        parser.error("--from-dir is required for this operation")
    if args.operation == "export":
        packet = export(args.from_dir)
        validate(packet)
        study.store(args.archive, packet)
    elif args.operation == "verify":
        replay(study.read(args.archive))
    else:
        compare(study.read(args.archive), export(args.from_dir))


if __name__ == "__main__":
    main()
