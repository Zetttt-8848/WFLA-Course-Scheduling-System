"""Read-only source comparison and protected timetable proposals on the original blind subjects."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import gc
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic

from ..campus.audit import audit
from ..campus.metrics import measure
from ..campus.protocol import digest, freeze
from ..campus.runner import environment, peak_mib
from ..campus.schema import Invalid
from ..campus.witness import unpack
from . import connected_offerings_study as connected, new_offerings_study as blind
from . import placement_cases, placement_ledger, welfare_study
from . import protected_clocks as clocks, protected_clocks_audit as check, protected_clocks_cases as cases
from .oracle import require
from .placement_hosts import check_profile
from .study import read, store

HERE = Path(__file__).parent
ARCHIVE = HERE / "protected-clocks-results.json"
TABLE = HERE / "PROTECTED-CLOCKS.md"
FILES = ("protected-clocks-protocol.json", "protected_clocks.py", "protected_clocks_audit.py",
         "protected_clocks_cases.py", "protected_clocks_study.py")
METHODS = {"blind": blind, "connected": connected}
UNITS = [f"{n}-{name}" for n in placement_cases.SIZES for name in METHODS]


def registration():
    return dict(id=clocks.ID, parents=[digest(module.registration()) for module in (blind, connected, welfare_study)],
                source=digest({name: (HERE / name).read_text("utf8") for name in FILES}),
                units=UNITS, workers=1, seconds=120, memory_mib=1152,
                day_limit=clocks.MAX_DAY, component_limit=clocks.MAX_COMPONENT,
                evidence_type="synthetic", pass_95=None)


def _existing(archive, module, n):
    module.validate(archive)
    source, = [r for r in archive["results"] if r["N"] == n]
    return source


def _source(key):
    n, method = key.split("-")
    original, doc, m, _ = connected.setup(int(n))
    module = METHODS[method]
    old = _existing(read(module.ARCHIVE), module, int(n))
    data = placement_ledger.unpack(old)
    require(digest(m) == old["manifest"] == data["manifest_hash"] and
            m["demand_hash"] == old["demand"] == data["roster_hash"] and
            m["input_hash"] == old["input_hash"] == data["input_hash"] and
            "published" not in doc, "Different blinded timetable or population")
    prior = unpack(data["table"], m)
    reviewed = audit(doc, prior, m) if prior is not None else None
    require(blind.check.dual(original, prior, reviewed) == old["original"] and
            digest(reviewed) == data["checked"] and (prior is None) == (old["result"]["K"] is None),
            "A source receipt cannot be reconstructed")
    receipt = dict(archive=digest(old), K=old["result"]["K"], status=old["solver"],
                   method=method, N=m["N"], input=m["input_hash"], demand=m["demand_hash"],
                   manifest=digest(m), proposal=digest(prior), checked=digest(reviewed), pass_95=None)
    return original, doc, prior, reviewed, receipt


def _reference(original, receipt):
    old = _existing(read(welfare_study.ARCHIVE), welfare_study, receipt["N"])
    require(old["manifest"] == digest(freeze(original, variant="stress"))
            and old["input"] == digest(original) and old["demand"] == receipt["demand"],
            "Earlier welfare comparison changed cohort")
    result = old["variants"]["reference"]["result"]
    return dict(reference_table=old["original"], N=result["N"], K=result["K"], review=result["full_audit"],
                roles={role: dict(all=info["all"], active_metrics=info["active_metrics"],
                                  profiles=info["profiles"]["digest"])
                       for role, info in result["people"].items()}, pass_95=None)


def analyze(key):
    start = monotonic()
    original, doc, source, initial, receipt = _source(key)
    inputs = monotonic()
    output = dict(source=receipt, previous=None, revised=None, diagnostic=None, failure=None, pass_95=None)
    timing = dict(source_audit_s=inputs-start)
    if source is None:
        output["failure"] = "no_source_witness"
    else:
        require(initial["K"] == initial["N"], "A partial schedule cannot enter this study")
        before = measure(doc, initial, daily=True)
        output["previous"] = check.summaries(doc, initial, before)
        beginning = monotonic()
        timing["source_workload_s"] = beginning-inputs
        try:
            candidate, diagnostic, costs = clocks.solve(doc, source, initial)
            stop = monotonic()
            timing.update(costs, proposal_s=stop-beginning)
            require(timing["proposal_s"] <= 120, "Exceeded proposal deadline")
            output["diagnostic"] = diagnostic
            scores, measured = check.evaluate(doc, source, initial, before, candidate, diagnostic)
            timing.update(measured)
            now = monotonic()
            restored = dict(candidate, input_hash=digest(original))
            raw = audit(original, restored)
            require(raw["valid"] and digest(raw) == scores["verified"]["checked"], "Source recheck disagrees")
            timing["candidate_original_audit_s"] = monotonic()-now
            output["revised"] = dict(**scores, timetable=digest(candidate), original=digest(restored))
        except (Invalid, TimeoutError) as exc:
            output["failure"] = type(exc).__name__ + " / " + str(exc)
            if "proposal_s" not in timing:
                timing["proposal_s"] = monotonic()-beginning
    # The earlier welfare benchmark is read only after all scheduling and checks.
    output["reference"] = _reference(original, receipt)
    timing["total_s"] = monotonic()-start
    return output, timing


def unit(path, key):
    reg = registration()
    require(read(path / "suite.json") == reg and key in UNITS, "Unregistered subject")
    host = dict(environment(), coordination_sha256=reg["source"])
    check_profile(host)
    utc = datetime.now(timezone.utc).isoformat()
    result, timing = analyze(key)
    peak = peak_mib()
    if not peak or peak > reg["memory_mib"]:
        result.update(failure="unresolved_memory_limit", revised=None)
    store(path / "records" / (key + ".json"),
          dict(host=host, started_utc=utc, timing=timing, peak_mib=peak, result=result, pass_95=None))
    print(key, result["failure"], timing, flush=True)


def validate(packet):
    reg = registration()
    require(packet["registration"] == reg and list(packet["results"]) == UNITS and
            [r["name"] for r in packet["tiny"]] == list(cases.MICRO) and packet["pass_95"] is None,
            "Missing registered schedules")
    refs = {}
    for key, row in packet["results"].items():
        check_profile(row["host"])
        trial = row["result"]
        source, prior, comparison, reference = (trial[k] for k in ("source", "previous", "revised", "reference"))
        n = source["N"]
        require(row["host"]["coordination_sha256"] == reg["source"]
                and key == f"{n}-{source['method']}" and n == reference["N"] == reference["K"]
                and all(record["pass_95"] is None for record in (row, trial, source, reference))
                and refs.setdefault(n, reference) == reference, "Different source reference or population")
        if source["K"] is None:
            require(not comparison and not prior and trial["failure"] and not trial["diagnostic"],
                    "Missing original timetable received a comparison")
            continue
        require(prior["K"] == n == prior["N"] == source["K"] and prior["checked"] == source["checked"]
                and not prior["hard_violations"] and prior["pass_95"] is None,
                "Source coverage changed")
        if not comparison:
            require(trial["failure"], "No evidence for the missing comparison")
            continue
        revised = comparison["verified"]
        report = comparison["comparison"]
        proof = trial["diagnostic"]
        delta, timing = proof["delta"], row["timing"]
        require(not trial["failure"] and 0 < row["peak_mib"] <= reg["memory_mib"]
                and 0 <= timing["proposal_s"] <= reg["seconds"] and
                0 <= timing["restrictions_s"] + timing["search_s"] <= timing["proposal_s"] + .000001 and
                revised["K"] == n == revised["N"] and not revised["hard_violations"]
                and revised["pass_95"] is proof["pass_95"] is None and
                all(revised[k] == prior[k] for k in ("assignments", "teaching"))
                and not report["both_primary_improved"] and report["no_loss_guard"]
                and not report["lost"] and not report["mandatory_losses"] and
                delta["edits"] == len(proof["changes"]), "Missing protections or deadlines")
        for role in check.ROLES:
            old, new = (v["roles"][role] for v in (prior, revised))
            require(not report[role]["daily_guard"]["worse"] and
                    all(old[k] == new[k] for k in ("identities", "active_ids", "n", "active"))
                    and old["all"]["peak"] == new["all"]["peak"]
                    and old["active_metrics"]["peak"] == new["active_metrics"]["peak"],
                    "Activity or daily exposure changed")
            for k in ("prep_window_min", "prep_minutes", "homework_minutes", "grading_minutes", "preference_rate"):
                require(old["all"][k] == new["all"][k] and
                        (old["all"][k]["n"] or report[role]["paired"][k]["worse"] is None),
                        "Unknown data received a value")
        for k in check.BURDENS:
            changes = [revised["roles"][r]["all"][k]["total"] - prior["roles"][r]["all"][k]["total"]
                       for r in check.ROLES]
            require(delta[k] == sum(changes) and max(changes) <= 0, "Burden delta mismatch")


def run(folder, operation):
    suite, micro = folder / "suite.json", folder / "micro.json"
    reg = registration()
    if operation == "run" and not suite.exists():
        store(suite, reg)
    require(reg == read(suite), "Registration changed")
    if operation == "run" and not micro.exists():
        store(micro, cases.exhaustive())
    results = {}
    for key in UNITS:
        row = folder / "records" / (key + ".json")
        if not row.exists():
            require(operation == "run", "Missing registered observation")
            cmd = [sys.executable, "-B", "-m", "university.coordination.protected_clocks_study",
                   "run", "--out", str(folder), "--unit", key]
            subprocess.run(cmd, check=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        results[key] = read(row)
    packet = dict(registration=reg, results=results, tiny=read(micro), pass_95=None)
    validate(packet)
    return packet


def replay(packet):
    validate(packet)
    require(cases.exhaustive() == packet["tiny"], "Different finite clock comparisons")
    for key, row in packet["results"].items():
        previous = row["result"]
        original, doc, source, initial, receipt = _source(key)
        require(receipt == previous["source"] and _reference(original, receipt) == previous["reference"],
                "Different prior review, permissions or original welfare reference")
        if source is not None:
            before = measure(doc, initial, daily=True)
            require(check.summaries(doc, initial, before) == previous["previous"], "Changed original workloads")
            if previous["revised"]:
                proof = previous["diagnostic"]
                candidate = dict(source, open={**source["open"], **proof["changes"]})
                scores, _ = check.evaluate(doc, source, initial, before, candidate, proof)
                restored = dict(candidate, input_hash=digest(original))
                require(dict(**scores, timetable=digest(candidate), original=digest(restored)) ==
                        previous["revised"] and digest(audit(original, restored)) == scores["verified"]["checked"],
                        "Changed retimed options or individual profiles")
                del candidate, scores, restored
            del before
        print("Reproduced", key, previous["failure"] or "protected schedule", flush=True)
        del source, initial, original, doc
        gc.collect()


def table(packet):
    validate(packet)
    lines = [
        "# Can the schedules built without hints be made easier to attend?", "",
        "All eight synthetic subjects remain here, including missing proposals. The first table "
        "retains the [earlier workload reference](WELFARE.md) independently of each scheduling method. "
        "Differences from the reference can reflect different teachers, room choices or registrations. "
        "Only the within-method change isolates the protected clock decision.", "",
        "The new step freezes all student assignments, classes, rooms, instructors, working dates, "
        "duration and chronological order. A change must be an explicitly authorized option. "
        "Daily intensity minutes are invariant for every individual, so **neither role can reach "
        "a lower P95 peak** in this search. Improvements in early starts, demanding pairs or "
        "gaps are secondary. A lower secondary burden alone cannot establish the main welfare goal.", "",
        "## Absolute student experience", "",
        "Each count covers the original dates, with one observation per participant and occurrence. "
        "A gap minute is unoccupied time after the required walk. A dash is unavailable.",
        "", "| N | Source | Stage | Peak P95 | Adjacent high pairs | Early | Long gaps | Gap minutes |",
        "| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |"
    ]

    def line(*values):
        lines.append("| " + " | ".join(str(x) if x is not None else "–" for x in values) + " |")

    def show(n, source, label, record, role):
        if not record:
            line(n, source, label, *([None] * 5))
            return
        scores = record["roles"][role]["all"]
        line(n, source, label, scores["peak"]["p95"], *(scores[k]["total"] for k in check.BURDENS))

    for role in check.ROLES:
        if role == "instructor":
            lines.extend(["", "## Absolute instructor experience", "",
                          "| N | Source | Stage | Peak P95 | Adjacent high pairs | Early | Long gaps | Gap minutes |",
                          "| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |"])
        for key, item in packet["results"].items():
            n, name = key.split("-")
            r = item["result"]
            if name == "blind":
                show(n, "original", "reference", r["reference"], role)
            show(n, name, "before", r["previous"], role)
            show(n, name, "after", r["revised"]["verified"] if r["revised"] else None, role)

    lines.extend(["", "## Paired effect within each method", "",
                  "Improved counts are distinct people with a reduction in at least one guarded "
                  "measure. Every person and date must pass the checks. Unknowns in homework, "
                  "grading, preparation and preferences are retained. No simultaneous move can "
                  "be inferred from an unaudited table.", "",
                  "| N | Method | K | Clock edits | Students improved | Instructors improved | "
                  "Students worse | Instructors worse | Both peaks improved |",
                  "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |"])
    for key, item in packet["results"].items():
        r = item["result"]
        n, name = key.split("-")
        if not r["revised"]:
            line(n, name, *([None] * 7))
            continue
        compared = r["revised"]["comparison"]
        line(n, name, r["revised"]["verified"]["K"], r["diagnostic"]["delta"]["edits"],
             *(compared[role]["daily_guard"][key] for key in ("improved_count", "worse") for role in check.ROLES),
             "yes" if compared["both_primary_improved"] else "no")

    lines.extend(["", "## Search and audit", "",
                  "The search enforces all dated protection tables simultaneously with physical "
                  "room exclusions. A component above the registered size limit remains fixed. "
                  "Any result is restricted to these clocks. The total time includes reconstructing "
                  "the earlier course offers and student schedules. Independent audit time includes "
                  "both the blinded and the original input checks of the proposal.", "",
                  "| N | Method | Components | Largest | Frozen | Tested | Proposal s | Raw checks s | "
                  "Total s | Peak MiB | Status |",
                  "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"])
    for key, item in packet["results"].items():
        n, name = key.split("-")
        r, costs = item["result"], item["timing"]
        graph = r["diagnostic"] or {}
        audited = (costs["candidate_audit_s"] + costs["candidate_original_audit_s"]) if r["revised"] else None
        outcome = r["failure"] or ("restricted" if graph["restricted"] else "verified")
        line(n, name, *(graph.get(k) for k in ("components", "largest", "frozen_components", "tested")),
             round(costs["proposal_s"], 3) if "proposal_s" in costs else None,
             round(audited, 3) if audited is not None else None, round(costs["total_s"], 3),
             round(item["peak_mib"], 2) if item["peak_mib"] else None, outcome)
    lines.extend(["", "The archive contains metrics for both the entire roster and those active on "
                  "both timetables. It gives the original denominators, distributions, overlap checks "
                  "for the worst groups, exact daily profile digests, search decisions and every "
                  "changed option. No institutional acceptance decision is made.", "",
                  "[Protocol](protected-clocks-protocol.json) · [Outcomes](protected-clocks-results.json) "
                  "· [Blind method](NEW-OFFERINGS.md) · [Connected method](CONNECTED-OFFERINGS.md)", "",
                  "```sh", "python -m university.coordination.protected_clocks_study verify",
                  "python -m university.coordination.protected_clocks_study run --out tmp/dec27/coordination/new-clocks",
                  "python -m university.coordination.protected_clocks_study export --out tmp/dec27/coordination/new-clocks "
                  "--archive tmp/dec27/coordination/clocks.json --table tmp/dec27/coordination/clocks.md",
                  "python -m university.coordination.protected_clocks_study verify "
                  "--archive tmp/dec27/coordination/clocks.json --table tmp/dec27/coordination/clocks.md",
                  "```", ""])
    return "\n".join(lines)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation", choices=("run", "export", "verify"))
    cli.add_argument("--out", type=Path)
    cli.add_argument("--archive", type=Path, default=ARCHIVE)
    cli.add_argument("--table", type=Path, default=TABLE)
    cli.add_argument("--unit", help=argparse.SUPPRESS)
    args = cli.parse_args()
    if args.operation == "verify":
        packet = read(args.archive)
        require(args.table.read_text("utf8") == table(packet), "Different workload report")
        replay(packet)
    elif not args.out:
        cli.error("--out is required")
    elif args.unit:
        require(args.operation == "run", "Unregistered operation")
        unit(args.out, args.unit)
    else:
        packet = run(args.out, args.operation)
        if args.operation == "export":
            body = table(packet)
            store(args.archive, packet)
            with args.table.open("x", encoding="utf8", newline="\n") as stream:
                stream.write(body)
