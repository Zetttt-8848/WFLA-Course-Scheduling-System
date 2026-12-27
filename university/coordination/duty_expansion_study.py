"""Reconstruct all hypothetical duty choices while preserving the unchanged incident."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic

from ..campus.audit import audit
from ..campus.horizon import remaining_term
from ..campus.metrics import measure
from ..campus.protocol import digest
from ..campus.runner import environment, peak_mib
from . import duty, duty_expansion as calc, duty_expansion_cases as examples, duty_study, placement_cases
from .oracle import require
from .placement_hosts import check_profile
from .study import read, store

HERE = Path(__file__).parent
FILES = ("duty-expansion-protocol.json", "duty_expansion.py", "duty_expansion_cases.py", "duty_expansion_study.py")
ARCHIVE = HERE / "duty-expansion-results.json"
TABLE = HERE / "DUTY-SENSITIVITY.md"
ORIGINAL = duty_study.online_study.ARCHIVE


def registration():
    return dict(id=calc.ID, parent=digest(duty_study.registration()),
                source=digest({f: (HERE / f).read_text("utf8") for f in FILES}),
                case="800-2-indexed", workers=1, maximum=duty.LIMIT, seconds=duty.SECONDS,
                evidence_type="synthetic", counterfactual=True, pass_95=None)


def experiment(previous):
    started = monotonic()
    small = examples.miniature()
    raw = duty_study.historical(previous)["results"][registration()["case"]]
    doc, before = placement_cases.system(800)
    event = placement_cases.incident(doc, before, 2)
    changed, affected, displaced, ref = duty_study.recover(doc, before, event, raw)
    original = remaining_term(doc, before, event["cutoff"])
    exam = audit(original, dict(before, input_hash=digest(original)))
    baseline = measure(original, exam)
    threshold = raw["result"]["edit_ceiling"]
    require(exam["valid"] and exam["K"] == exam["N"] == 800 and len(affected) == 300 and
            original["history"] == changed["history"] and threshold == len(before["open"]) // 5,
            "Original cohort, edit limit or history changed")
    begin = monotonic()
    data, timing = calc.explore(changed, before, affected, displaced, threshold)
    timing["preparation_s"] = begin - started
    begin = monotonic()
    best = {cell["best"] for cell in data["cells"] if cell["best"] is not None}
    witnesses = {str(case["id"]): calc.certificate(changed, before, affected, case, baseline)
                 for case in data["cases"] if case["id"] in best}
    timing["witness_review_s"] = monotonic() - begin
    require(data["cells"][0]["K"] >= ref["K"] and
            data["cells"][0]["upper"] >= len(ref["recovered"]), "Lost the unmodified control")
    return dict(micro=small, control=raw["result"], receipt=raw["receipt"], event=raw["event"],
                input=digest(changed), prior=raw["original"], original_work=calc.workloads(original, before),
                grid=data, witnesses=witnesses, pass_95=None), timing


def validate(archive):
    reg = registration()
    check_profile(archive["host"])
    result = archive["result"]
    require(archive["registration"] == reg and reg["source"] == archive["host"]["coordination_sha256"] and
            result["pass_95"] is None, "Different experiment source")
    grid = result["grid"]
    require(grid["N"] == 800 and grid["affected"] == 300 and len(grid["cells"]) == 28 and
            grid["pass_95"] is None and grid["edit_limit"] == result["control"]["edit_ceiling"] and
            grid["combinations"] == len(grid["cases"]) + sum(grid["rejected_combinations"].values()) and
            len({r["id"] for r in grid["cases"]}) == len(grid["cases"]) and
            grid["combinations"] <= reg["maximum"], "Missing trials")
    for r in grid["cases"]:
        require(len(r["edits"]) <= grid["edit_limit"] and all(
            sum(v[i] for v in r["raises"].values()) == r["cost"][i] for i in range(3)),
            "Wrong budget or change count")
        if r["valid"]:
            require(r["violations"] == 0 and 0 <= r["recovered"] <= r["upper"] <= 300 and
                    r["K"] == 500 + r["recovered"], "Incorrect recovery count")
        else:
            require(r["violations"] > 0 and r["K"] is None and r["recovered"] is None,
                    "Invalid schedule received credit")
    for cell, b in zip(grid["cells"], calc.GRID, strict=True):
        require(cell == calc.conclude(grid["cases"], 800, 300, b), "Changed winner or upper limit")
    best = {str(v["best"]): v["recovered"] for v in grid["cells"] if v["best"] is not None}
    require(best.keys() == result["witnesses"].keys(), "Missing winning timetable")
    for key, witness in result["witnesses"].items():
        require(witness["active_affected"] == best[key] == 300 - len(witness["withdrawn"]) and
                witness["burden"]["student"]["n"] == best[key] + 500 and witness["pass_95"] is None and
                witness["work"].keys() == result["original_work"].keys(), "Changed people in a comparison")


def run(path, previous):
    reg = registration()
    if path.exists():
        archive = read(path)
        validate(archive)
        return archive
    host = dict(environment(), coordination_sha256=reg["source"])
    check_profile(host)
    start = datetime.now(timezone.utc).isoformat()
    result, timing = experiment(previous)
    archive = dict(registration=reg, host=host, started_utc=start, result=result, timing=timing, peak_mib=peak_mib())
    validate(archive)
    store(path, archive)
    return archive


def table(archive):
    validate(archive)
    result = archive["result"]
    grid = result["grid"]
    cases = {str(row["id"]): row for row in grid["cases"]}
    control = result["control"]
    lines = [
        "# What would changing faculty permissions buy?", "",
        "**Synthetic sensitivity only.** The unchanged incident has 800 students, 300 directly affected "
        "and two simultaneous room and instructor withdrawals. It keeps all earlier teaching in the record. "
        f"The previous dispatch recovered {control['recovered_offline']} affected people offline and "
        f"{control['recovered_by_deadline']} by its original deadline. Every hypothetical permission below "
        "is unapproved and excluded from that result.", "",
        "A sufficient witness must serve at least 285 of 300 affected students and 760 of 800 overall, "
        "preserve every intact award, keep each restored class bundle and pass the original independent "
        f"checker. The edit limit remains {grid['edit_limit']} appointments. Meeting times may change "
        "within the original options. Unaffected classes, student requests, teacher identities, daily "
        "limits, rooms and classes stay fixed.", "",
        f"The Cartesian product contains {grid['combinations']} placements after eliminating unavailable "
        "or duplicate options and conflicts with intact appointments. "
        f"{len(cases)} survived for full independent audit, of which "
        f"{sum(v['valid'] for v in cases.values())} produced valid complete-or-unserved plans. "
        "All rejected choices and every failed check remain counted in the archive.", "",
        "Each budget sums extra distinct teaching duties, term minutes and weekly cap increases across "
        "individuals. The standby row permits arbitrary increases to these three limits for that person "
        "alone. The optimistic ceiling ignores student conflicts when all unavoidable sections are open. "
        "Only a ceiling below target certifies a negative decision. A missing witness at a higher ceiling "
        "would leave the decision unresolved.", "",
        "| Duties | Term | Week | Options | Valid | Affected upper | Overall upper | Recovered | Total | Plan | Decision |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]

    def line(*values):
        lines.append("| " + " | ".join(str(x) if x is not None else "–" for x in values) + " |")

    for cell in grid["cells"]:
        budget = ["Standby", "Any", "Any"] if cell["budget"] == "standby" else cell["budget"]
        line(*budget, cell["candidates"], cell["verified"], cell["upper"], cell["overall_upper"],
             cell["recovered"], cell["K"], cell["best"], cell["status"].replace("_", " "))
    lines.extend(["", "## Costs and changes in each winning timetable", "",
                  "Timing effects compare the same students who retained full service with their original "
                  "remaining-term schedule. Lost students are listed separately. Instructor comparisons cover "
                  "all staff, including withdrawn and standby staff. The archive retains every changed teaching "
                  "option, teacher, room, burden count and workload. Extra course preparation, grading and "
                  "homework remain unknown.", "",
                  "| Plan | Trial increases | Unserved | Retimed students | Retimed registrations | "
                  "More student early classes | More student long gaps | Higher faculty peak | More faculty minutes |",
                  "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for key, w in result["witnesses"].items():
        cost = " / ".join(map(str, cases[key]["cost"]))
        student = w["burden"]["student"]["measures"]
        staff = w["burden"]["instructor"]["measures"]
        line(key, cost, len(w["withdrawn"]), w["retimed_students"], w["retimed_registrations"],
             student["early"]["higher"], student["long_gaps"]["higher"],
             staff["peak"]["higher"], staff["class_minutes"]["higher"])
    lines.extend(["", "All changes in the last four columns count people. They describe distributional "
                  "costs and do not establish that additional obligations would be acceptable.", "",
                  "The miniature validation enumerates 18 budgets and 108 direct submissions to the "
                  "campus checker. All three permissions must rise together in that three-person system. "
                  "The restricted experiment cannot establish the minimum staffing needed if unrelated "
                  "teaching assignments also change.", "",
                  "[Protocol](duty-expansion-protocol.json) · [All records](duty-expansion-results.json) · "
                  "[Original windows](ONLINE.md)", "", "```sh",
                  "python -m university.coordination.duty_expansion_study verify",
                  "python -m university.coordination.duty_expansion_study run --out tmp/dec27/coordination/new-permissions",
                  "python -m university.coordination.duty_expansion_study export --out tmp/dec27/coordination/new-permissions "
                  "--archive tmp/dec27/coordination/permissions.json --table tmp/dec27/coordination/permissions.md",
                  "python -m university.coordination.duty_expansion_study verify --archive "
                  "tmp/dec27/coordination/permissions.json --table tmp/dec27/coordination/permissions.md",
                  "```", ""])
    return "\n".join(lines)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation", choices=("run", "export", "verify"))
    cli.add_argument("--out", type=Path)
    cli.add_argument("--previous", type=Path, default=ORIGINAL)
    cli.add_argument("--archive", type=Path, default=ARCHIVE)
    cli.add_argument("--table", type=Path, default=TABLE)
    args = cli.parse_args()
    if args.operation == "verify":
        packet = read(args.archive)
        require(args.table.read_text("utf8") == table(packet), "Different report")
        require(experiment(args.previous)[0] == packet["result"], "Different raw sensitivity results")
        print("Reproduced 28 conditions and all their raw audit inputs", flush=True)
    elif not args.out:
        cli.error("--out is required")
    else:
        path = args.out / "sensitivity.json"
        if args.operation == "run":
            packet = run(path, args.previous)
            print("Saved", len(packet["result"]["grid"]["cells"]), "conditions", packet["timing"])
        else:
            packet = read(path)
            body = table(packet)
            store(args.archive, packet)
            with args.table.open("x", encoding="utf8", newline="\n") as stream:
                stream.write(body)
