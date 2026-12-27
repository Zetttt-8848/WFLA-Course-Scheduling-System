"""Can transferring other future appointments avoid the hypothetical workload increases?"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import gc
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic

from ..campus.protocol import digest
from ..campus.runner import environment, peak_mib
from ..campus.schema import Invalid
from . import duty, duty_envelope as model, duty_envelope_cases as examples, duty_expansion as restricted
from . import duty_expansion_study as exercise, duty_study as earlier, placement_cases
from .oracle import require
from .placement_hosts import check_profile
from .study import read, store

HERE = Path(__file__).parent
ARCHIVE = HERE / "duty-envelope-results.json"
TABLE = HERE / "DUTY-ENVELOPE.md"
FILES = ("duty-envelope-protocol.json", "duty_envelope.py", "duty_envelope_cases.py", "duty_envelope_study.py")


def registration():
    return dict(id=model.ID, parent=digest(exercise.registration()),
                source=digest({name: (HERE / name).read_text("utf8") for name in FILES}),
                sizes=list(placement_cases.SIZES), grids=len(restricted.GRID), workers=1,
                seconds=duty.SECONDS, combinations=duty.LIMIT, memory_mib=1152,
                evidence_type="synthetic", hypothetical=True, pass_95=None)


def controls():
    previous = earlier.historical(earlier.online_study.ARCHIVE)
    limits = read(earlier.ARCHIVE)
    earlier.validate(limits)
    prior = read(exercise.ARCHIVE)
    exercise.validate(prior)
    return previous, limits, prior["result"]


def transferred(offer, doc, before, affected, damaged, caps, edit_limit):
    # Option and faculty IDs must refer to the same existing resources at the
    # larger institution size. Other appointments remain exactly as published.
    require(set(offer["edits"]) == damaged and len(damaged) <= edit_limit, "Different damaged sections")
    staff = {t["id"]: t for t in doc["teachers"]}
    for tid in offer["raises"]:
        require(tid in staff and [staff[tid][f] for f in restricted.FIELDS] == caps[tid]["caps"],
                "Different prior workload limit")
    checked, changed, plan, verified = restricted.review(doc, before, affected, offer)
    if not checked["valid"]:
        return dict(verified=False, failure="independent_review", detail=checked)
    full = {u for u, row in verified["outcomes"].items() if row["complete"]}
    require(full | affected == before["assignments"].keys() and
            changed["history"] == doc["history"] and changed["students"] == doc["students"] and
            all(plan["assignments"][u] == before["assignments"][u] for u in full) and
            all(plan["open"].get(s) == key for s, key in before["open"].items() if s not in damaged),
            "Transfer lost an intact award or changed a different class")
    counts, cost, daily = restricted.requirements(doc, duty.fixed_positions(doc, plan, set()))
    require(not daily and counts == offer["raises"] and cost == offer["cost"],
            "Proposed permissions do not match actual workload")
    ok = checked["recovered"] * 100 >= len(affected) * 95 and checked["K"] * 100 >= len(full | affected) * 95
    return dict(verified=ok, detail=checked, raises=counts, cost=cost, edits=offer["edits"],
                budget=edit_limit, intact_lost=0, unserved=len(affected - full), pass_95=None)


def evaluate(doc, before, affected, damaged, limit, smaller):
    start = monotonic()
    failure = None
    try:
        proof = model.envelope(doc, before, affected, damaged)
    except (TimeoutError, Invalid) as exc:
        proof = None
        failure = dict(kind=type(exc).__name__, message=str(exc))
    checked = monotonic()
    cases = {str(x["id"]): x for x in smaller["grid"]["cases"]}
    actual = {}
    cells = []
    for budget, previous in zip(restricted.GRID, smaller["grid"]["cells"], strict=True):
        permitted = list(budget) if budget != "standby" else budget
        require(previous["budget"] == permitted, "Wrong budget ordering")
        surviving = model.surviving(proof, budget) if proof else None
        status = "unresolved" if surviving is None or surviving else "excluded"
        witness = None
        if previous["status"] == "verified_witness":
            witness = str(previous["best"])
            option = cases[witness]
            require(restricted.fits(option, budget), "Incorrect budget for a proposed witness")
            if witness not in actual:
                try:
                    actual[witness] = transferred(option, doc, before, affected, damaged,
                                                   smaller["original_work"], limit)
                except (Invalid, KeyError) as exc:
                    actual[witness] = dict(verified=False, failure=type(exc).__name__, message=str(exc))
            if actual[witness]["verified"]:
                require(status != "excluded", "A successful complete schedule was excluded")
                if proof is not None:
                    status = "witness"
        cells.append(dict(budget=permitted, eligible=len(surviving) if surviving is not None else None,
                          status=status, witness=witness, pass_95=None))
    return dict(proof=proof, failure=failure, cells=cells, witnesses=actual, pass_95=None), dict(
        proof_s=checked - start, witness_s=monotonic() - checked)


def analyze(n, control):
    started = monotonic()
    previous, limits, smaller = control
    key = f"{n}-2"
    historical = previous["results"][key + "-indexed"]
    documented = limits["results"][key]["result"]
    d, plan = placement_cases.system(n)
    event = placement_cases.incident(d, plan, 2)
    doc, affected, damaged, old = earlier.recover(d, plan, event, historical)
    require(len(affected) == 300 and documented["input"] == digest(doc)
            and documented["receipt"] == historical["receipt"] and documented["event"] == digest(event)
            and documented["K"] == old["K"] and documented["recovered"] == len(old["recovered"]),
            "Different dispatch or prior lower limit")
    cost = monotonic() - started
    data, timing = evaluate(doc, plan, affected, damaged, historical["result"]["edit_ceiling"], smaller)
    data.update(N=n, original_recovered=len(old["recovered"]), original_K=old["K"], input=historical["evidence"]["input"],
                event=historical["event"], awards=historical["original"], receipt=historical["receipt"])
    timing["reconstruct_and_verify_s"] = cost
    return data, timing


def measured(data, peak):
    """An over-budget search never supplies a negative or positive decision."""
    within = peak is not None and 0 < peak <= 1152
    data["within_memory"] = within
    if not within:
        for cell in data["cells"]:
            cell["status"] = "unresolved"
    return data


def validate(packet):
    reg = registration()
    require(packet["registration"] == reg and [x["result"]["N"] for x in packet["results"]] == reg["sizes"],
            "Missing units or changed source")
    for row in packet["results"]:
        check_profile(row["host"])
        x = row["result"]
        p = x["proof"]
        require(x["within_memory"] == (row["peak_mib"] is not None and 0 < row["peak_mib"] <= 1152),
                "Different memory observation")
        require(x["pass_95"] is None and row["host"]["coordination_sha256"] == reg["source"] and
                x["original_K"] == x["N"] - 300 + x["original_recovered"], "Incorrect control")
        if p is not None:
            require(p["N"] == x["N"] and p["affected"] == 300 and p["target"] == 285 and
                    p["combinations"] <= reg["combinations"] and p["pass_95"] is None and x["failure"] is None,
                    "Invalid teaching proof")
        else:
            require(x["failure"], "Missing failure report")
        for cell, budget in zip(x["cells"], restricted.GRID, strict=True):
            expected = len(model.surviving(p, budget)) if p is not None else None
            decision = "unresolved" if expected is None or expected else "excluded"
            if cell["witness"] is not None:
                proof = x["witnesses"][cell["witness"]]
                if proof["verified"]:
                    require(proof["intact_lost"] == 0 and len(proof["edits"]) <= proof["budget"] and
                            restricted.fits(proof, budget) and not proof["detail"]["violations"]
                            and proof["detail"]["K"] >= (95 * x["N"] + 99) // 100
                            and proof["detail"]["recovered"] >= 285 and decision != "excluded",
                            "Invalid transferred schedule")
                    if p is not None:
                        decision = "witness"
            if not x["within_memory"]:
                decision = "unresolved"
            require(cell["eligible"] == expected and cell["status"] == decision and cell["pass_95"] is None and
                    cell["budget"] == (list(budget) if budget != "standby" else budget),
                    "Changed permission claim")


def unit(path, n):
    reg = registration()
    require(read(path / "suite.json") == reg and n in reg["sizes"], "Subject not registered")
    host = dict(environment(), coordination_sha256=reg["source"])
    check_profile(host)
    start = datetime.now(timezone.utc).isoformat()
    data, timing = analyze(n, controls())
    peak = peak_mib()
    item = dict(started_utc=start, host=host, result=measured(data, peak), timing=timing, peak_mib=peak)
    store(path / "records" / f"{n}.json", item)
    print(n, Counter(x["status"] for x in data["cells"]), timing, flush=True)


def run(path, op):
    reg = registration()
    suite = path / "suite.json"
    tiny = path / "tiny.json"
    if op == "run" and not suite.exists():
        store(suite, reg)
    require(read(suite) == reg, "Source or matrix changed")
    if op == "run" and not tiny.exists():
        store(tiny, examples.exhaustive())
    records = []
    for n in reg["sizes"]:
        part = path / "records" / f"{n}.json"
        if not part.exists():
            require(op == "run", "Missing workload conditions")
            call = [sys.executable, "-B", "-m", "university.coordination.duty_envelope_study",
                    "run", "--out", str(path), "--unit", str(n)]
            subprocess.run(call, check=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        records.append(read(part))
    packet = dict(registration=reg, tiny=read(tiny), results=records)
    validate(packet)
    return packet


def replay(packet):
    validate(packet)
    require(examples.exhaustive() == packet["tiny"], "Micro study changed")
    previous = controls()
    for item in packet["results"]:
        n = item["result"]["N"]
        answer, _ = analyze(n, previous)
        require(measured(answer, item["peak_mib"]) == item["result"], "Different workload proof or raw witness")
        print("Reproduced workload bounds and transferred schedules for", n, flush=True)
        gc.collect()


def table(packet):
    validate(packet)
    data = [row["result"] for row in packet["results"]]
    lines = [
        "# Can moving other classes save faculty workload?", "",
        "**Synthetic, hypothetical and offline.** These four previously registered systems lose two "
        "instructors and their rooms at the same time. The original staffing limits remain the operational "
        "baseline. The following tests ask whether existing qualified instructors could take additional "
        "work if an institution explicitly authorized higher maximum loads. No instructor gains a new "
        "qualification, availability interval, daily limit, room or equipment.", "",
        "Workload permissions count the sum of individual increases in distinct teaching assignments, "
        "term contact minutes and maximum weekly minutes. A person who taught part of an earlier class "
        "still counts that assignment. Replacing the rest of the class cannot refund it.", "",
        "## What a decision means", "",
        "A negative cell excludes every surviving arrangement in a relaxation that frees other future "
        "teachers, rooms and clocks. The relaxation ignores unrelated student conflicts and capacity "
        "competition. An appointment contributes to the staff floor only if every affordable option "
        "requires it. The minutes for each teacher, day and week use separate optimistic minima. "
        "These minima may be mutually incompatible, which can leave a cell unresolved.", "",
        "A witness means the actual hypothetical assignment passed the unmodified whole-roster audit "
        "with the exact prior history and the original edit ceiling. The available witness comes from "
        "the earlier 800-person exercise and is checked again against each full input. No hypothetical "
        "schedule changes an earlier deadline result. The standby row permits unlimited changes to only "
        "that instructor's three workload caps while preserving all other constraints.", "",
        "| System | Previously served | Previously recovered | Affected target | Overall target | "
        "Necessary classes | Necessary damaged | Examined combinations | Excluded | Witness | Unresolved |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    def line(*values):
        lines.append("| " + " | ".join(str(x) if x is not None else "–" for x in values) + " |")

    for x in data:
        p = x["proof"] or {}
        numbers = Counter(v["status"] for v in x["cells"])
        line(x["N"], x["original_K"], x["original_recovered"], p.get("target"), p.get("total_target"),
             p.get("forced"), len(p["forced_damaged"]) if p else None, p.get("combinations"),
             numbers["excluded"], numbers["witness"], numbers["unresolved"])
    lines.extend(["", "Each system has 300 directly affected students. The other students must retain "
                  "complete service. Counts of necessary classes are conservative. The projection can miss "
                  "some necessary classes if there are alternative registrations.", "",
                  "## All workload budgets", "",
                  "| Duties | Term | Week | 800 | 4,000 | 10,000 | 50,000 |",
                  "| ---: | ---: | ---: | --- | --- | --- | --- |"])
    for grid, *cells in zip(restricted.GRID, *(x["cells"] for x in data), strict=True):
        labels = ("Standby", "Any", "Any") if grid == "standby" else grid
        line(*labels, *(c["status"] for c in cells))
    lines.extend(["", "Cells cover only the indicated budgets. A statement about what is necessary "
                  "with at most two additional distinct assignments does not extend to larger teaching "
                  "pools or arbitrary changes to the available offerings.", "",
                  "## Independently verified hypothetical schedules", "",
                  "| System | Prior plan index | Added workload caps | Total K | Affected K | Unserved | "
                  "Intact lost | Edited appointments | Edit limit | Violations |",
                  "| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for x in data:
        for key, witness in x["witnesses"].items():
            if witness["verified"]:
                detail = witness["detail"]
                line(x["N"], key, " / ".join(map(str, witness["cost"])), detail["K"], detail["recovered"],
                     witness["unserved"], witness["intact_lost"], len(witness["edits"]),
                     witness["budget"], detail["violations"])
    lines.extend(["", "## Why an unrelated class may matter", "",
                  "In the three-person checks an affected class needs a substitute instructor. If another "
                  "qualified teacher can take the substitute's existing class, its remaining minutes may "
                  "move elsewhere. Holding those minutes fixed would overstate the necessary increase. "
                  "The rows show componentwise minimal sufficient budgets from independent enumeration. "
                  "Team teaching continues to charge every instructor who must attend.", "",
                  "| Example | Submitted timetables | Valid | Full service | Minimal budgets |",
                  "| --- | ---: | ---: | ---: | --- |"])
    for x in packet["tiny"]:
        line(x["case"], x["trials"], x["valid"], x["full"],
             " or ".join(" / ".join(map(str, v)) for v in x["minimal"]))
    lines.extend(["", "[Protocol](duty-envelope-protocol.json) · [Full certificates](duty-envelope-results.json) "
                  "· [Fixed appointments](DUTY-SENSITIVITY.md) · [Earlier upper bounds](DUTIES.md)", "",
                  "```sh", "python -m university.coordination.duty_envelope_study verify",
                  "python -m university.coordination.duty_envelope_study run --out tmp/dec27/coordination/new-envelope",
                  "python -m university.coordination.duty_envelope_study export --out tmp/dec27/coordination/new-envelope "
                  "--archive tmp/dec27/coordination/envelope.json --table tmp/dec27/coordination/envelope.md",
                  "python -m university.coordination.duty_envelope_study verify --archive "
                  "tmp/dec27/coordination/envelope.json --table tmp/dec27/coordination/envelope.md",
                  "```", ""])
    return "\n".join(lines)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation", choices=("run", "export", "verify"))
    cli.add_argument("--out", type=Path)
    cli.add_argument("--archive", type=Path, default=ARCHIVE)
    cli.add_argument("--table", type=Path, default=TABLE)
    cli.add_argument("--unit", type=int, help=argparse.SUPPRESS)
    args = cli.parse_args()
    if args.operation == "verify":
        archive = read(args.archive)
        require(args.table.read_text("utf8") == table(archive), "Different report")
        replay(archive)
    elif not args.out:
        cli.error("--out is required")
    elif args.unit:
        require(args.operation == "run", "Unregistered unit")
        unit(args.out, args.unit)
    else:
        archive = run(args.out, args.operation)
        if args.operation == "export":
            body = table(archive)
            store(args.archive, archive)
            with args.table.open("x", encoding="utf8", newline="\n") as stream:
                stream.write(body)
