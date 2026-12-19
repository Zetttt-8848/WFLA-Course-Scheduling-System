"""Compare advance planning with simulated notice at each lesson's first period."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

from benchmarks.school import LABELS, SUCCESS, summarize
from repair import solve
from wfla.repair_adapter import audit_replay, build_problem
from wfla.repair_demo import fixture


ROOT = Path(__file__).resolve().parent
WORKERS = 4
SECONDS = 5


def _setup():
    global data, result
    data, result = fixture()


def _run(problem, *, direct, earliest):
    report = solve(problem, seconds=SECONDS, direct=direct)
    if report["status"] not in SUCCESS:
        return [report["status"]]
    issues = audit_replay(data, result, problem, report, direct=direct)
    if issues:
        raise RuntimeError(issues)
    changes = report["changes"]
    if any(min(c["old_start"], c["start"]) < earliest for c in changes):
        raise RuntimeError("A lesson already in progress was changed, or a target is in the past")
    moves = [[c["id"], c["start"], c["room"]] for c in changes]
    return [report["status"], *(report["metrics"][k] for k in LABELS), moves]


def _sweep_slot(earliest):
    # Exactly one adapter build per distinct cutoff across all four workers.
    baseline = build_problem(data, result, [], scope="day", earliest=earliest)
    rows = []
    for i, lesson in enumerate(result["lessons"]):
        if lesson["start"] != earliest:
            continue
        e = baseline["events"][i]
        if e["id"] != lesson["id"]:
            raise RuntimeError("Adapter lesson order changed")
        teacher = next(r for r in e["resources"] if r.startswith("teacher:"))
        for kind, resource in (("room", "room:" + e["room"]), ("teacher", teacher)):
            problem = dict(baseline, outages=[dict(resource=resource, slot=earliest)])
            one = _run(problem, direct=True, earliest=earliest)
            many = _run(problem, direct=False, earliest=earliest)
            _check_subset(many, one)
            rows.append([e["id"], kind, one, many])
    return rows


def _check_subset(wide, narrow):
    if narrow[0] in SUCCESS and (wide[0] == "INFEASIBLE" or
                               (wide[0] == "OPTIMAL" and narrow[1:5] < wide[1:5])):
        raise RuntimeError("Contradiction between nested feasible sets")


def _matched(pairs):
    """Compare objective vectors on the same feasible cases in both regimes."""
    def total(which):
        return {label: sum(pair[which][i] for pair in pairs) for i, label in enumerate(LABELS, 1)}

    return dict(cases=len(pairs), advance=total(0), at_start=total(1),
                both_optimal=sum(a[0] == b[0] == "OPTIMAL" for a, b in pairs),
                cost_increased=sum(a[1:5] < b[1:5] for a, b in pairs),
                more_lessons=sum(a[2] < b[2] for a, b in pairs))


def _compare(source, rows, starts, periods):
    """Save only changed outcomes, in the original school-pairs row order."""
    by_key = {(r[0], r[1]): r for r in rows}
    expected = {(key, kind) for key in starts for kind in ("teacher", "room")}
    if len(rows) != len(expected) or set(by_key) != expected or (
        Counter((r[0], r[1]) for r in source["rows"]) != Counter(expected)
    ):
        raise ValueError("Missing or duplicated cases")
    deltas = []
    per_period = {p: Counter() for p in range(1, periods + 1)}
    retained = {"teacher": [], "room": []}
    for i, (key, kind, old_one, old_many) in enumerate(source["rows"]):
        _, _, one, many = by_key[key, kind]
        _check_subset(old_one, one)
        _check_subset(old_many, many)
        if old_one != one or old_many != many:
            deltas.append([i, one if old_one != one else None, many if old_many != many else None])
        counts = per_period[1 + starts[key] % periods]
        counts[kind] += 1
        counts[kind + "_advance"] += old_many[0] in SUCCESS
        counts[kind + "_at_start"] += many[0] in SUCCESS
        counts["advance"] += old_many[0] in SUCCESS
        counts["at_start"] += many[0] in SUCCESS
        if old_many[0] in SUCCESS and many[0] in SUCCESS:
            counts["retained"] += 1
            retained[kind].append((old_many, many))

    stats = summarize(rows)
    for section in stats.values():
        section["changed_histogram"] = {str(k): v for k, v in section["changed_histogram"].items()}
    return dict(synthetic=True, source="school-pairs.json", baseline_sha256=source["baseline_sha256"],
                source_rows_sha256=_digest(source["rows"]), scope="day", event_period="first",
                earliest="disrupted lesson start, inclusive", workers=WORKERS, seconds=SECONDS,
                summary=stats, linked_by_period={str(k): dict(v) for k, v in per_period.items()},
                matched_linked={k: _matched(pairs) for k, pairs in retained.items()},
                delta_columns=["source row (zero-based)", "direct or null if unchanged",
                               "linked or null if unchanged"], deltas=deltas)


def _digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def run():
    original = json.loads((ROOT / "school-pairs.json").read_text(encoding="utf-8"))
    inputs, baseline = fixture()
    if (original["baseline_sha256"] != _digest([inputs, baseline]) or original["synthetic"] is not True
            or original["event_period"] != "first" or original["seconds"] != SECONDS or original["scope"] != "day"):
        raise ValueError("Expected the same synthetic baseline, day scope, first period and search budget")
    starts = {e["id"]: e["start"] for e in baseline["lessons"]}
    rows = []
    # Start earlier periods first, where more same-day positions are still open.
    stride = inputs["config"]["periods_per_day"]
    slots = sorted(set(starts.values()), key=lambda t: (t % stride, t))
    with ProcessPoolExecutor(max_workers=WORKERS, initializer=_setup) as pool:
        for group in pool.map(_sweep_slot, slots):
            rows.extend(group)
            print(f"{len(rows)} / {2 * len(starts)}", flush=True)
    return _compare(original, rows, starts, stride)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    option = cli.add_mutually_exclusive_group()
    option.add_argument("--output", type=Path, help="Write to a new file")
    option.add_argument("--check", action="store_true", help="Compare to the published replay")
    args = cli.parse_args()
    report = run()
    print(json.dumps(report["summary"], indent=2))
    print(json.dumps(report["linked_by_period"], indent=2))
    if args.check and report != json.loads((ROOT / "notice.json").read_text(encoding="utf-8")):
        raise SystemExit("Replay differs from benchmarks/notice.json")
    if args.output:
        deltas = report.pop("deltas")
        with args.output.open("x", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(report, indent=2)[:-2] + ',\n  "deltas": [\n')
            f.write(",\n".join("    " + json.dumps(row, ensure_ascii=False) for row in deltas))
            f.write("\n  ]\n}\n")


if __name__ == "__main__":
    main()
