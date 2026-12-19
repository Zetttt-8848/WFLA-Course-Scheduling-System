"""Post-hoc, one-extra-day replay of proved same-day teacher failures."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from repair import verify
from wfla.exchange import scan_exchange
from wfla.repair_adapter import audit_replay, build_problem
from wfla.repair_demo import fixture


ROOT = Path(__file__).resolve().parent


def _selection(source, data, result):
    digest = sha256(json.dumps([data, result], sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    if (source["baseline_sha256"] != digest or source["synthetic"] is not True
            or source["scope"] != "day" or source["event_period"] != "first"):
        raise ValueError("Expected the same synthetic baseline, day scope and first period")
    teacher_cases = [(key, linked[0]) for key, kind, _, linked in source["rows"] if kind == "teacher"]
    if Counter(key for key, _ in teacher_cases) != Counter(e["id"] for e in result["lessons"]):
        raise ValueError("Missing or repeated teacher case")
    return {key for key, status in teacher_cases if status == "INFEASIBLE"}


def analyze(source):
    data, result = fixture()
    selection = _selection(source, data, result)
    indices = {e["id"]: i for i, e in enumerate(result["lessons"])}
    baseline = build_problem(data, result, [], scope="week")
    rows = []
    by_duration = {1: Counter(), 2: Counter()}
    totals, options, timing = Counter(), Counter(), Counter()
    for event in baseline["events"]:
        if event["id"] not in selection:
            continue
        key = event["id"]
        teacher = next(r for r in event["resources"] if r.startswith("teacher:"))
        problem = dict(baseline, outages=[dict(resource=teacher, slot=event["start"])])
        candidate, counts = scan_exchange(problem)
        kind = "no_match"
        row = dict(index=indices[key], lesson=key, start=event["start"], room=event["room"],
                   duration=event["duration"], status="NO_MATCH")
        if candidate is not None:
            # Rebuild from the original input with this incident, separately
            # from the cached declarations used to enumerate alternatives.
            d, p = divmod(event["start"], baseline["periods"])
            outage = dict(kind="teacher", resource=teacher.split(":", 1)[1], day=d + 1, period=p + 1)
            check = build_problem(data, result, [outage], scope="week")
            issues = verify(check, candidate) + audit_replay(data, result, check, candidate)
            if issues:
                raise RuntimeError((key, issues))
            changes = candidate["changes"]
            kind = "move" if len(changes) == 1 else "exchange"
            # Count cases, not candidates. A prospective weekly timetable has
            # no wall clock and can therefore suggest moving to an earlier day.
            timing["later_available" if max(counts) > d + 1 else "earlier_only"] += 1
            row.update(status="FEASIBLE", method=kind, indices=[indices[c["id"]] for c in changes],
                       changes=changes, metrics=candidate["metrics"],
                       other_day=1 + changes[0]["start"] // baseline["periods"],
                       options_by_day={str(day): count for day, count in counts.items()})
            for count in counts.values():
                options.update(count)
        by_duration[event["duration"]][kind] += 1
        totals[kind] += 1
        rows.append(row)
    summary = dict(cases=len(rows), verified=totals["move"] + totals["exchange"],
                   selected=dict(totals), target_day=dict(timing),
                   by_duration={str(k): dict(v) for k, v in by_duration.items()},
                   eligible_options=dict(options))
    return dict(synthetic=True, source="school-pairs.json", baseline_sha256=source["baseline_sha256"],
                filter="teacher, first period, linked same-day INFEASIBLE",
                scope="one direct move or exact-start exchange with one other day",
                indices="0-based result.lessons; 0-based weekly start; 1-based day",
                periods_per_day=baseline["periods"], summary=summary, rows=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    target = parser.add_mutually_exclusive_group()
    target.add_argument("--output", type=Path, help="Write to a new file")
    target.add_argument("--check", action="store_true", help="Compare all rows to second-day.json")
    args = parser.parse_args()
    source = json.loads((ROOT / "school-pairs.json").read_text(encoding="utf-8"))
    report = analyze(source)
    if args.check and report != json.loads((ROOT / "second-day.json").read_text(encoding="utf-8")):
        raise SystemExit("Replay differs from benchmarks/second-day.json")
    print(json.dumps(report["summary"], indent=2))
    if args.output:
        rows = report.pop("rows")
        with args.output.open("x", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(report, indent=2)[:-2] + ',\n  "rows": [\n')
            f.write(",\n".join("    " + json.dumps(row, ensure_ascii=False) for row in rows))
            f.write("\n  ]\n}\n")


if __name__ == "__main__":
    main()
