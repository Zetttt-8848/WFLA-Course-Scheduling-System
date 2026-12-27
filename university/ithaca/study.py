"""Measure fixed historical enrollment projections once. Recompute only for independent review."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import math
from pathlib import Path
from time import monotonic_ns

from ..campus.runner import environment, peak_mib, read, save
from ..provenance.cornell_enrollment.aggregate import incidence, fetch_raw, CSV_SHA
from . import coloring as search
from .audit import audit, ensure, fingerprint, proof, rebuild, reconcile

HERE = Path(__file__).parent
ARCHIVE = HERE / "evidence.json"
SPEC = read(HERE / "protocol.json")
LIMITS = tuple(SPEC["limits"])
TIME_NS = 120_000_000_000
MEMORY = 1024
SCOPES = ("joint", "bracket")
CODE = ("coloring.py", "audit.py", "study.py", "__init__.py",
        "../provenance/cornell_enrollment/aggregate.py", "../campus/runner.py")


def clock():
    return datetime.now(timezone.utc).isoformat()


def treatments():
    for scope in SCOPES:
        for method in ("degree", "enrollment"):
            yield dict(scope=scope, role="bound", method=method, slots=None)
        for method in search.FREE:
            yield dict(scope=scope, role="free", method=method, slots=None)
        for budget in LIMITS:
            for method in search.FIXED:
                yield dict(scope=scope, role="limited", method=method, slots=budget)


def registration():
    return dict(study=SPEC["id"], protocol=fingerprint(SPEC), sha256=CSV_SHA,
                code=fingerprint({x:(HERE/x).read_text("utf8") for x in CODE}),
                cases=list(treatments()), limit_ns=TIME_NS, memory_mib=MEMORY, workers=1,
                evidence_type="public_simulation", N=None, K=None, pass_95=None)


def prepare(baskets, flags, scope):
    start = monotonic_ns()
    g = search.build(baskets, flags, scope)
    ref = rebuild(baskets, flags, scope)
    totals = reconcile(ref, g)
    expect = ((22051, 6072, 118314, 152811, 293101) if scope == "joint" else
              (14811, 4209, 83024, 120573, 201409))
    ensure(tuple(totals[k] for k in ("people","classes","registrations","edges","weighted")) == expect
           and (scope == "joint" or totals["singletons"] == 94409), "Unexpected historical scope")
    return g, ref, dict(counts=totals, preparation_ns=monotonic_ns()-start, peak_mib=peak_mib())


def objectives(row, method):
    first = (row["weighted"], row["people"])
    return (*(first if method == "pairs" else reversed(first)), row["peak"], row["dispersion"])


def endpoint(out):
    return dict(people=out["totals"]["affected"], weighted=out["totals"]["weighted"],
                peak=out["peak"], dispersion=out["dispersion"])


def history(initial, final, steps, method):
    ensure(2 <= len(steps) <= 17 and (steps[-1]["changes"] == 0 or len(steps) == 17),
           "Invalid sweep count")
    for row, stamp in ((initial, steps[0]), (final, steps[-1])):
        ensure(all(stamp[k] == v for k, v in endpoint(row).items()), "History endpoint differs")
    for a, b in zip(steps, steps[1:]):
        better = objectives(a, method) > objectives(b, method)
        ensure((b["changes"] > 0 and better) or (b["changes"] == 0 and b == steps[-1]
               and objectives(a, method) == objectives(b, method)), "Non-improving step")


def execute(g, ref, case):
    role, method, n = (case[k] for k in ("role","method","slots"))
    if role == "bound":
        witness = search.clique(g, method)
        return proof(ref, witness, LIMITS), None
    if role == "free":
        seats = search.unrestricted(g, method)
        return audit(ref, seats, max(seats)+1, unrestricted=True)
    ensure(role == "limited" and method in search.FIXED, "Bad role")
    starting = search.greedy(g, n)
    base, before = audit(ref, starting, n)
    if method == "greedy":
        return base, before
    answer, steps = search.improve(g, starting, n, method)
    out, hits = audit(ref, answer, n, prior=before)
    history(base, out, steps, method)
    out.update(start_digest=base["assignment_digest"], trace=steps)
    return out, hits


def measure(g, ref, case):
    start_at = clock()
    start = monotonic_ns()
    try:
        result, _ = execute(g, ref, case)
        receipt = fingerprint(result)
        memory = peak_mib()
        elapsed = monotonic_ns()-start
        ensure(memory is not None and memory > 0, "Missing memory counter")
    except (ValueError, TypeError, KeyError, IndexError, RuntimeError, MemoryError, OverflowError) as err:
        return dict(case=case, started=start_at, elapsed_ns=monotonic_ns()-start,
                    error=type(err).__name__, in_time=False, pass_95=None)
    return dict(case=case, started=start_at, result=result, receipt=receipt, elapsed_ns=elapsed,
                peak_mib=memory, error=None, in_time=elapsed <= TIME_NS and memory <= MEMORY, pass_95=None)


def check(row, case):
    ensure(row["case"] == case and row["pass_95"] is None, "Misassigned trial")
    if row["error"] is not None:
        ensure(row["in_time"] is False and "result" not in row, "Failed trial has a result")
        return
    ensure(type(row["elapsed_ns"]) is int and row["elapsed_ns"] > 0 and
           math.isfinite(row["peak_mib"]) and row["peak_mib"] > 0 and
           row["in_time"] is (row["elapsed_ns"] <= TIME_NS and row["peak_mib"] <= MEMORY) and
           fingerprint(row["result"]) == row["receipt"], "Damaged delivery")
    r = row["result"]
    if case["role"] == "bound":
        ensure(r["covered_edges"] == math.comb(r["size"], 2) and
               set(r["bounds"]) == {str(n) for n in LIMITS}, "Bad bounds")
        return
    ensure(len(r["occupancy"]) == len(r["simultaneous"]) == r["slots"] and
           max(r["occupancy"]) == r["peak"] and sum(r["occupancy"]) == r["totals"]["registrations"] and
           sum(x*x for x in r["occupancy"]) == r["dispersion"], "Occupancy mismatch")
    if case["role"] == "free":
        ensure(not r["edges"] and not r["totals"]["affected"] and not r["totals"]["weighted"],
               "Inconsistent free coloring")
    else:
        ensure(r["slots"] == case["slots"], "Budget changed")


def validate(data):
    ensure(data["registration"] == registration() and set(data["graphs"]) == set(SCOPES),
           "Evidence revision differs")
    bounds = {}
    starts = {}
    for trial, case in zip(data["results"], treatments(), strict=True):
        check(trial, case)
        if trial["error"]:
            continue
        scope = case["scope"]
        r = trial["result"]
        lower = bounds.setdefault(scope, [])
        if case["role"] == "bound":
            lower.append(r)
            continue
        counts = data["graphs"][scope]["counts"]
        ensure(r["totals"]["people"] == counts["people"] and sum(r["simultaneous"]) == counts["classes"]
               and r["totals"]["registrations"] == counts["registrations"], "Cohort mismatch")
        if case["role"] == "free":
            ensure(all(r["slots"] >= x["size"] for x in lower), "Witness contradicts lower bound")
            continue
        for q in lower:
            floor = q["bounds"][str(case["slots"])]
            ensure(r["edges"] >= floor["edges"] and r["totals"]["weighted"] >= floor["weighted"]
                   and r["totals"]["affected"] >= floor["people"], "Broken lower bound")
        key = scope, case["slots"]
        if case["method"] == "greedy":
            starts[key] = r
        elif key in starts:
            base = starts[key]
            ensure(base["assignment_digest"] == r["start_digest"], "Different starting point")
            history(base, r, r["trace"], case["method"])
    return data


def source():
    begin = monotonic_ns()
    raw = fetch_raw()
    got = monotonic_ns()
    baskets, levels, _ = incidence(raw)
    del raw
    return baskets, levels, dict(download_ns=got-begin, parsing_ns=monotonic_ns()-got)


def run(folder):
    """Register a start before evaluating a method. Resume never replaces an earlier attempt."""
    folder.mkdir(parents=True, exist_ok=True)
    record = folder / "registration.json"
    if record.exists():
        ensure(read(record)["registration"] == registration(), "Resume refused for altered inputs")
    else:
        ensure(not any(folder.iterdir()), "Expected a new checkpoint folder")
        save(record, dict(registration=registration(), created=clock(), host=environment()))
    baskets, flags, timings = source()
    tag = len(list(folder.glob("session-*.json")))
    save(folder / f"session-{tag}.json", dict(number=tag, host=environment(), **timings))
    for scope in SCOPES:
        g, ref, stats = prepare(baskets, flags, scope)
        save(folder / f"{scope}-{tag}.json", stats)
        for i, case in enumerate(treatments()):
            if case["scope"] != scope:
                continue
            mark = folder / f"{i:03}.started"
            dest = folder / f"{i:03}.json"
            if mark.exists():
                ensure(read(mark)["case"] == case, "Changed trial")
                if dest.exists():
                    check(read(dest), case)
                continue
            ensure(not dest.exists(), "Unregistered previous result")
            save(mark, dict(case=case, session=tag, created=clock()))
            delivery = measure(g, ref, case)
            save(dest, delivery)
            check(delivery, case)
            print(i, scope, case["role"], case["method"], case["slots"],
                  delivery["error"] or "delivered", delivery["in_time"],
                  round(delivery["elapsed_ns"]/1e9, 4), flush=True)
        del g, ref
    return assemble(folder)


def assemble(folder):
    data = read(folder / "registration.json")
    data["sessions"] = [read(f) for f in sorted(folder.glob("session-*.json"))]
    graphs = data["graphs"] = {}
    rows = data["results"] = []
    for i, case in enumerate(treatments()):
        stamp = read(folder / f"{i:03}.started")
        ensure(stamp["case"] == case, "Missing or misplaced start")
        tag = stamp["session"]
        scope = case["scope"]
        g = read(folder / f"{scope}-{tag}.json")
        piece = graphs.setdefault(scope, dict(counts=g["counts"], by_session={}))
        ensure(piece["counts"] == g["counts"], "Changed graph")
        piece["by_session"][str(tag)] = {k:v for k,v in g.items() if k != "counts"}
        dest = folder / f"{i:03}.json"
        item = (read(dest) if dest.exists() else
                dict(case=case, in_time=False, pass_95=None, error="interrupted"))
        rows.append(dict(item, session=tag))
    return validate(data)


def changes(reference, current, lengths):
    """Paired identities stay in memory. Only population cells can leave this function."""
    from .audit import group
    cells = {}
    for prior, after, length in zip(reference, current, lengths, strict=True):
        for band in ("any", group(length)):
            cell = cells.setdefault(band, dict(people=0, prior=0, after=0, gained=0, lost=0))
            cell["people"] += 1
            cell["prior"] += prior
            cell["after"] += after
            cell["gained"] += prior and not after
            cell["lost"] += not prior and after
    return cells


def replay(data):
    """Independent post-run recomputation with paired comparisons. No replacement of a trial."""
    validate(data)
    baskets, flags, _ = source()
    stored = {}
    comparisons = dict(between_objectives={}, without_other_levels={})
    for scope in SCOPES:
        g, ref, stats = prepare(baskets, flags, scope)
        ensure(stats["counts"] == data["graphs"][scope]["counts"], "Archive no longer matches source")
        lengths = tuple(len(b) for b in ref.people)
        for action in data["results"]:
            case = action["case"]
            if action["error"] or case["scope"] != scope:
                continue
            result, vector = execute(g, ref, case)
            ensure(fingerprint(result) == action["receipt"], "Cold audit differs")
            if case["role"] != "limited":
                continue
            method, slots = case["method"], case["slots"]
            key = (scope, method, slots)
            stored[key] = vector
            if method == "people" and (scope, "pairs", slots) in stored:
                baseline = stored[scope, "pairs", slots]
                diff = changes(baseline, vector, lengths)
                comparisons["between_objectives"][f"{scope}/{slots}"] = diff
            if scope == "bracket" and ("joint", method, slots) in stored:
                baseline = tuple(x for x,f in zip(stored["joint",method,slots], flags, strict=True) if f == "0")
                diff = changes(baseline, vector, lengths)
                comparisons["without_other_levels"][f"{method}/{slots}"] = diff
        del g, ref
    return dict(study=SPEC["id"], release=fingerprint(data), paired=comparisons,
                evidence_type="public_simulation", N=None, K=None, pass_95=None)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("run", "export", "check", "replay"))
    cli.add_argument("--out", type=Path)
    cli.add_argument("--archive", type=Path, default=ARCHIVE)
    cli.add_argument("--paired", type=Path)
    args = cli.parse_args()
    if args.mode in ("run", "export") and not args.out:
        cli.error("Provide --out with the trial directory")
    if args.mode == "run":
        record = run(args.out)
    elif args.mode == "export":
        record = assemble(args.out)
        save(args.archive, record)
    else:
        record = validate(read(args.archive))
        if args.mode == "replay":
            pairs = replay(record)
            if args.paired:
                if args.paired.exists():
                    ensure(read(args.paired) == pairs, "Prior comparisons differ")
                else:
                    save(args.paired, pairs)
            print("Paired", fingerprint(pairs))
    print(SPEC["id"], fingerprint(record), sum(r["in_time"] for r in record["results"]),
          "on time of", len(record["results"]))


if __name__ == "__main__":
    main()
