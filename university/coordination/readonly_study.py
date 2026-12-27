"""A one-call validation index and exact original-audit comparisons for eight incidents."""
from __future__ import annotations

import argparse
import gc
import os
from pathlib import Path
import subprocess
import sys

from ..campus.protocol import digest
from . import online_study as prior, placement_cases, readonly, readonly_cases, readonly_trial as trial
from .oracle import require
from .placement_hosts import check_profile
from .study import read, store

HERE = Path(__file__).parent
ID = "coordination-readonly-1"
ARCHIVE = HERE / "readonly-results.json"
TABLE = HERE / "READONLY.md"
FILES = ("single-pass-protocol.json", "readonly.py", "readonly_cases.py",
         "readonly_trial.py", "readonly_study.py")


def units():
    return [f"{n}-{k}" for n in placement_cases.SIZES for k in (1, 2)]


def registration():
    return dict(id=ID, prior=digest(prior.registration()), units=units(), pins=readonly.source_hash(),
                source=digest({name: (HERE / name).read_text("utf8") for name in FILES}),
                seed=prior.SPEC["seeds"]["stress"], limits=prior.SPEC["budgets"]["stress"],
                workers=1, pass_95=None, evidence_type="synthetic")


def controls(path):
    source = read(path)
    prior.validate(source)
    require(source["registration"] == prior.registration(), "Different historical control sources")
    return source


def display(row):
    s, e, t = row["result"], row["evidence"], row["timing"]
    print(row["N"], row["exposure"], row["trace"]["status"], "all fields", e["fields_equal"],
          "delivery", f"{t['total_s']:.3f}", "restored", s["recovered_offline"], "of", s["affected"],
          "on-time count", s["recovered_by_deadline"], "local", s["local_service"], flush=True)


def validate(packet):
    reg = registration()
    require(packet["registration"] == reg and list(packet["results"]) == units(),
            "Changed validation sources or matrix")
    require(packet["differential"]["tiny"]["attempts"] == 408 and
            packet["differential"]["tiny"]["all_equal"] and
            all(x["fields_equal"] for x in packet["differential"]["roster"].values()),
            "Missing full differential checks")
    for key, r in packet["results"].items():
        check_profile(dict(r["host"], coordination_sha256=reg["source"]))
        s, e, t, x = r["result"], r["evidence"], r["timing"], r["trace"]
        require(key == f"{r['N']}-{r['exposure']}" and r["N"] == s["N"] and
                s["pass_95"] is None and s["evidence_type"] == "synthetic" and
                s["affected"] == e["affected"] and s["limit_s"] == 20 and
                s["original_verified"] == e["verified"] and s["all_fields_equal"] == e["fields_equal"],
                "Inconsistent outcome or denominator")
        require(list(r["controls"]) == list(prior.METHODS) and x["worker_count"] == 1 and x["seed"] == reg["seed"]
                and x["memory_mib"] == reg["limits"]["memory_mib"], "Missing original budget")
        require(all(value >= 0 for value in t.values()) and
                abs(t["total_s"] - sum(t[k] for k in ("solve_and_check_s", "effects_s", "serialization_s"))) < .000001 and
                r["cold"]["full_audit_s"] <= r["cold"]["total_s"], "Inconsistent delivery clock")
        if e["verified"]:
            cache = r["indices"]
            require(r["failure"] is None and e["fields_equal"] and e["guards_equal"] and
                    e["report_equal"] and e["original_valid"] and not e["differing_fields"] and
                    e["original_hash"] == e["indexed_hash"] and
                    cache["source_in"] == cache["source_out"] == reg["pins"] and
                    cache["input_in"] == cache["input_out"] and
                    0 < cache["hits"] <= cache["avoidable_key_reads"] and
                    0 <= x["audit_s"] <= t["solve_and_check_s"] and
                    cache["guard_s"] + cache["checks_s"] <= x["audit_s"] + .000001,
                    "An unverified or incomplete audit was credited")
        else:
            require(not s["local_service"] and not s["recovered_by_deadline"] and s["K"] is None,
                    "A failed review received service credit")


def run_unit(path, historical, key):
    require(key in units() and read(path / "suite.json") == registration(), "Unregistered subject")
    n, k = map(int, key.split("-"))
    item = trial.measure(n, k)
    item["controls"] = trial.compare_controls(controls(historical), item)
    store(path / "records" / (key + ".json"), item)
    display(item)


def run(path, historical, op):
    register = path / "suite.json"
    reg = registration()
    if op == "run" and not register.exists():
        store(register, reg)
    require(read(register) == reg, "Registered implementation changed")
    controls(historical)
    small = path / "diff.json"
    if op == "run" and not small.exists():
        store(small, readonly_cases.differential())
    tests = read(small)
    records = {}
    for key in units():
        target = path / "records" / (key + ".json")
        if not target.exists():
            require(op == "run", "Missing validation trial")
            command = [sys.executable, "-B", "-m", "university.coordination.readonly_study", "run",
                       "--out", str(path), "--previous", str(historical), "--unit", key]
            subprocess.run(command, check=True,
                           creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        records[key] = read(target)
    packet = dict(registration=reg, differential=tests, results=records)
    validate(packet)
    return packet


def replay(packet, historical):
    validate(packet)
    require(readonly_cases.differential() == packet["differential"], "Changed control exercises")
    original = controls(historical)
    for item in packet["results"].values():
        require(trial.compare_controls(original, item) == item["controls"], "Historical controls changed")
        d, plan = placement_cases.system(item["N"])
        trial.replay_case(d, plan, item)
        display(item)
        del d, plan
        gc.collect()


def table(packet):
    validate(packet)
    tiny = packet["differential"]
    out = [
        "# One-call validation indexes", "",
        "This is an eight-incident synthetic development experiment. Every arrival time is paired with "
        "the full original cold replay. A match covers every field, including the complete student ledger, "
        "groups, violations, offerings, locations, affected identities, faculty, history and preferences. "
        "No timing measurement establishes performance at an actual campus.", "",
        f"The audit comparison also covers {tiny['tiny']['attempts']} exhaustive placement and enrollment "
        f"combinations, {len(tiny['roster'])} additional 400-person inputs and {len(tiny['rejected'])} "
        "integrity challenges. Reuse is confined to stable dictionary keys during one synchronous call. "
        "The original functions and source files remain unchanged.", "",
        "## Delivery and recovery", "",
        "A and B are the original full-rebuild and indexed observations. C changes only the handling of "
        "repeated key lookups in the initial full validation. Times in seconds start at event disclosure "
        "and include complete solution serialization. The additional cold replay is timed separately. "
        "Each row is one observation on a shared host.", "",
        "| N | Blocks | A s | B s | C s | All fields equal | Original verified | Cold s | "
        "Affected | Restored offline | By 20 s | Exact ceiling | Local target |",
        "| ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |",
    ]

    def line(*values):
        def show(x):
            if x is None:
                return "–"
            if isinstance(x, bool):
                return "yes" if x else "no"
            return f"{x:.3f}" if isinstance(x, float) else str(x)
        out.append("| " + " | ".join(map(show, values)) + " |")

    for item in packet["results"].values():
        a, b = item["controls"].values()
        s, e = item["result"], item["evidence"]
        line(s["N"], item["exposure"], a["seconds"], b["seconds"], item["timing"]["total_s"],
             e["fields_equal"], e["verified"], item["cold"]["total_s"], s["affected"],
             s["recovered_offline"], s["recovered_by_deadline"], s["recovery_ceiling"], s["local_service"])
    out.extend([
        "", "The joint local target checks 95% overall and among affected students, zero hard violations, "
        "no loss of unaffected students, a 20% section-edit cap, the 20-second deadline, the 1,152 MiB "
        "peak process limit and original replay agreement. An invalid or late delivery receives no on-time "
        "credit. Every case keeps the original staff, authorized appointments, commitments and seats.", "",
        "## Cost and integrity", "",
        "Input and source guards are included in the online audit. A hit counts one redundant conversion "
        "of a dictionary into a membership set. The nominal avoided key count sums the sizes of these "
        "dictionaries. These are operation counts. They do not measure saved seconds.", "",
        "| N | Blocks | Prepare s | Indexed audit s | Of which guards s | Full field match | "
        "Cold audit s | Indices | Hits | Nominal key reads | K | Intact lost | Edits | Peak MiB |",
        "| ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for item in packet["results"].values():
        s, e, c = item["result"], item["evidence"], item["indices"]
        line(s["N"], item["exposure"], item["timing"]["preparation_s"], item["trace"]["audit_s"],
             c.get("guard_s"), e["fields_equal"], item["cold"]["full_audit_s"], c.get("indices"),
             c.get("hits"), c.get("avoidable_key_reads"), s["K"], s["intact_lost"],
             s["changed_sections"], item["peak_mib"])
    out.extend(["", "[Protocol](single-pass-protocol.json) · [Records](readonly-results.json) · "
                "[Earlier controls](ONLINE.md) · [Reproduction](README.md)", ""])
    return "\n".join(out)


def rows():
    packet = read(ARCHIVE)
    validate(packet)
    for r in packet["results"].values():
        s = r["result"]
        yield dict(school_id="dated-enrollment.example", term="2026-fall",
                   scenario_id=f"online_{r['N']}_{r['exposure']}", run_id=ID,
                   evidence_type="synthetic", N=s["N"], K=s["K"], hard_violations=s["hard_violations"],
                   pass_95=None, runtime_s=r["timing"]["total_s"], affected=s["affected"],
                   recovered=s["recovered_by_deadline"], newly_unserved=s["intact_lost"],
                   status="observed_only" if s["local_service"] else "recovery_failed",
                   coverage={k: r[k] for k in ("result", "trace", "timing", "cold", "indices", "failure",
                                               "controls", "peak_mib")},
                   blocker="synthetic_timing_only", artifact_path="university/coordination/readonly-results.json")


progress_rows = rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation", choices=("run", "export", "verify"))
    cli.add_argument("--out", type=Path)
    cli.add_argument("--previous", type=Path, default=prior.ARCHIVE)
    cli.add_argument("--archive", type=Path, default=ARCHIVE)
    cli.add_argument("--table", type=Path, default=TABLE)
    cli.add_argument("--unit", help=argparse.SUPPRESS)
    args = cli.parse_args()
    if args.operation == "verify":
        record = read(args.archive)
        require(table(record) == args.table.read_text("utf8"), "Different timing report")
        replay(record, args.previous)
    elif not args.out:
        cli.error("--out is required")
    elif args.unit is not None:
        require(args.operation == "run", "Single subject needs a registered trial")
        run_unit(args.out, args.previous, args.unit)
    else:
        record = run(args.out, args.previous, args.operation)
        if args.operation == "export":
            body = table(record)
            store(args.archive, record)
            with args.table.open("x", encoding="utf8", newline="\n") as stream:
                stream.write(body)
