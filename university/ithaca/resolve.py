"""Amendment two. Keep the original grid, try smaller palettes, then balance concurrently seated load."""
from __future__ import annotations

import argparse
from pathlib import Path
from time import monotonic, monotonic_ns
from math import isfinite

from ..campus.runner import save, read, environment, peak_mib
from . import dense, fixed, balance
from .study import SCOPES, TIME_NS, MEMORY, HERE, source, prepare, clock
from .release import OBSERVED, load, cuts
from .audit import ensure, audit, proof, fingerprint

SPEC = read(HERE / "resolution.json")
CODE = ("__init__.py", "resolution.json", "coloring.py", "audit.py", "study.py", "dense.py",
        "fixed.py", "balance.py", "resolve.py", "../provenance/cornell_enrollment/aggregate.py",
        "../campus/runner.py")
ARCHIVE = HERE / "refinement.json"


def cases():
    for scope in SCOPES:
        for slots in [None, *SPEC["grid"][scope]["test"]]:
            yield dict(scope=scope, slots=slots)


def registry():
    first, _ = load()
    for s in SCOPES:
        g = SPEC["grid"][s]
        ensure(cuts(first,s) == (g["lower"],g["upper"]), "Different first interval")
    ensure(OBSERVED == SPEC["first_release"], "First grid digest")
    return dict(id=SPEC["id"], code=fingerprint({f:(HERE/f).read_text("utf8") for f in CODE}),
                original=OBSERVED, protocol=fingerprint(SPEC), cases=list(cases()),
                ns=TIME_NS, max_mib=MEMORY, workers=1, seed=260903,
                evidence_type="public_simulation", N=None, K=None, pass_95=None, hard_violations=None)


def ceilings(g, ref, scope, *, deadline=None, record=None):
    args = {}
    if record is not None and record["search"]["cutoff"] == "wall":
        args["branch_limit"] = record["search"]["expanded"]
    fixed_set, search = dense.find(g, deadline=deadline, **args)
    if args:
        ensure(search["expanded"] == args["branch_limit"] and not search["exhausted"], "Clique stop mismatch")
        search["cutoff"] = "wall"
    checked = proof(ref, fixed_set, SPEC["grid"][scope]["test"])
    ensure(checked["size"] >= SPEC["grid"][scope]["lower"], "Lost prior lower bound")
    return fixed_set, dict(search=search, certificate=checked)


def snapshot(r):
    return dict(assignment_digest=r["assignment_digest"], occupied=r["occupied"], edges=r["edges"],
                weighted=r["totals"]["weighted"], affected=r["totals"]["affected"],
                peak=r["peak"], dispersion=r["dispersion"])


def palette(g, ref, n, witness, *, deadline=None, record=None):
    # Do not reuse a coloring or a best-case winner from a different slot budget.
    right = proof(ref, witness, [n])
    largest = max(ref.sizes)
    total = sum(ref.sizes)
    floor = balance.floors(total, largest, n)
    prior = dict(clique=right["size"], certificate=right["digest"], arithmetic=floor)
    if n < right["size"]:
        return dict(**prior, status="clique_excludes_separation", bound=right["bounds"][str(n)])
    args = {}
    if record is not None and record["repair"]["stop"] == "wall":
        args["move_limit"] = record["repair"]["moves"]
    base, best, trace = fixed.separate(g,n,witness,deadline=deadline,**args)
    if args:
        ensure(trace["stop"] == "moves" and trace["moves"] == args["move_limit"], "Repair stop mismatch")
        trace["stop"] = "wall"
    initial, original_hits = audit(ref, base, n, proofs=[right])
    repaired, hits = audit(ref, best, n, prior=original_hits, proofs=[right])
    ensure(initial["edges"] == trace["initial_edges"] and repaired["edges"] == trace["final_edges"],
           "Residual clash count differs")
    report = dict(**prior, initial=snapshot(initial), repair=trace, repaired=snapshot(repaired))
    balancing = None
    final = repaired
    if repaired["edges"] == 0:
        args = {}
        if record is not None and record["balance"]["stop"] == "wall":
            args["max_steps"] = record["balance"]["sweeps"]
        result, balancing = balance.balance(g,best,n,deadline=deadline,**args)
        if args:
            ensure(balancing["stop"] == "steps" and balancing["sweeps"] == args["max_steps"],
                   "Balance stop mismatch")
            balancing["stop"] = "wall"
        final, final_hits = audit(ref,result,n,prior=original_hits,proofs=[right])
        ensure(final_hits == hits and not any(hits) and final["peak"] <= repaired["peak"]
               and final["dispersion"] <= repaired["dispersion"], "Invalid balancing")
    clear = not final["edges"]
    ensure(not clear or final["occupied"] >= right["size"], "Coloring contradicts clique")
    ensure(final["peak"] >= floor["peak"] and final["dispersion"] >= floor["dispersion"],
           "Arithmetic lower bounds failed")
    return dict(**report, balance=balancing, status="clear" if clear else "unresolved",
                result=final, peak_exact=clear and final["peak"] == floor["peak"],
                dispersion_exact=clear and final["dispersion"] == floor["dispersion"],
                slots_exact=clear and final["occupied"] == right["size"])


def timed(g, ref, case, witness=None):
    stamp = clock()
    start = monotonic_ns()
    deadline = monotonic() + 108
    common = dict(case=case,stamp=stamp,N=None,K=None,pass_95=None,hard_violations=None)
    try:
        if case["slots"] is None:
            witness, result = ceilings(g,ref,case["scope"],deadline=deadline)
        else:
            # If a separate bound attempt failed, reconstruct just the previously
            # registered greedy seed as a lower bound. Never redo its clock.
            if not witness:
                witness = dense.clique(g,"degree")
            result = palette(g,ref,case["slots"],witness,deadline=deadline)
        mark = fingerprint(result)
        high = peak_mib()
        elapsed = monotonic_ns() - start
        ensure(high and isfinite(high), "Missing high-water mark")
    except (ValueError, TypeError, KeyError, ArithmeticError, RuntimeError, MemoryError, IndexError) as err:
        return (None if case["slots"] is None else witness), dict(
            **common,elapsed_ns=monotonic_ns()-start,error=type(err).__name__,in_time=False)
    return witness, dict(**common,elapsed_ns=elapsed,peak_mib=high,receipt=mark,error=None,
                         in_time=elapsed <= TIME_NS and high <= MEMORY,result=result)


def check(row, case):
    ensure(row["case"] == case and all(row[k] is None for k in ("N","K","pass_95","hard_violations")),
           "Misidentified trial")
    if row["error"] is not None:
        ensure(row["in_time"] is False and "result" not in row, "Failure counted")
        return
    r = row["result"]
    ensure(row["receipt"] == fingerprint(r) and type(row["elapsed_ns"]) is int and row["elapsed_ns"] > 0 and
           isfinite(row["peak_mib"]) and row["peak_mib"] > 0 and row["in_time"] is
           (row["elapsed_ns"] <= TIME_NS and row["peak_mib"] <= MEMORY), "Incorrect measurement")
    k = case["slots"]
    if k is None:
        d = r["certificate"]["size"]
        ensure(r["certificate"]["covered_edges"] == d*(d-1)//2 and r["search"]["expanded"] <= 3_000_000,
               "Incorrect clique cardinality")
        return
    if r["status"] == "clique_excludes_separation":
        ensure(k < r["clique"] and r["bound"]["people"] > 0 and "result" not in r, "Invalid exclusion")
        return
    v = r["result"]
    clear = v["edges"] == 0
    ensure(k == v["slots"] == len(v["occupancy"]) == len(v["simultaneous"])
           and v["edges"] == r["repair"]["final_edges"] <= r["initial"]["edges"]
           and r["repair"]["moves"] <= 50_000 and (r["balance"] is not None) == clear
           and r["status"] == ("clear" if clear else "unresolved")
           and clear == (v["totals"]["affected"] == v["totals"]["weighted"] == 0),
           "Contradictory conflict report")
    ensure(sum(v["occupancy"]) == v["totals"]["registrations"]
           and max(v["occupancy"]) == v["peak"]
           and sum(x*x for x in v["occupancy"]) == v["dispersion"]
           and r["peak_exact"] == (clear and v["peak"] == r["arithmetic"]["peak"])
           and r["dispersion_exact"] == (clear and v["dispersion"] == r["arithmetic"]["dispersion"])
           and r["slots_exact"] == (clear and v["occupied"] == r["clique"]), "Arithmetic report")


def validate(data):
    ensure(data["registration"] == registry(), "Different frozen registration or checked code")
    prior, _ = load()
    cliques = {}
    for row, case in zip(data["results"], cases(), strict=True):
        check(row,case)
        if row["error"]:
            continue
        scope = case["scope"]
        r = row["result"]
        counts = data["graphs"][scope]
        ensure(counts == prior["graphs"][scope]["counts"], "Changed historical roster")
        if case["slots"] is None:
            cliques[scope] = r["certificate"]
        else:
            if scope in cliques:
                ensure(r["certificate"] == cliques[scope]["digest"] and r["clique"] == cliques[scope]["size"],
                       "Unrelated clique")
            if "result" in r:
                v = r["result"]
                ensure(sum(v["simultaneous"]) == counts["classes"] and v["totals"]["people"] == counts["people"]
                       and sum(v["occupancy"]) == counts["registrations"], "A registration is missing")
    return data


def verification(g, ref, case, row, witness):
    check(row,case)
    if row["error"]:
        return witness
    if case["slots"] is None:
        witness, result = ceilings(g,ref,case["scope"],record=row["result"])
    else:
        result = palette(g,ref,case["slots"],witness or dense.clique(g,"degree"),record=row["result"])
    ensure(fingerprint(result) == row["receipt"], "Cold replay differs")
    return witness


def run(directory):
    directory.mkdir(parents=True,exist_ok=True)
    path = directory/"registration.json"
    if path.exists():
        ensure(read(path)["registration"] == registry(), "Trial registry differs")
    else:
        ensure(not any(directory.iterdir()), "Expected a new folder")
        save(path,dict(registration=registry(),host=environment(),stamp=clock()))
    people, flags, periods = source()
    t = len(list(directory.glob("session-*.json")))
    save(directory/f"session-{t}.json",dict(number=t,host=environment(),**periods))
    for scope in SCOPES:
        g,ref,stats = prepare(people,flags,scope)
        save(directory/f"{scope}-{t}.json",stats)
        witness = None
        for i, case in enumerate(cases()):
            if case["scope"] != scope:
                continue
            entry = directory/f"{i:03}.json"
            token = directory/f"{i:03}.started"
            if token.exists():
                ensure(read(token)["case"] == case, "Incorrect start record")
                if entry.exists():
                    saved = read(entry)
                    check(saved,case)
                    if case["slots"] is None:
                        witness = verification(g,ref,case,saved,None)
                continue
            ensure(not entry.exists(), "Unmarked previous measurement")
            save(token,dict(case=case,session=t,stamp=clock()))
            witness, row = timed(g,ref,case,witness)
            save(entry,row)
            check(row,case)
            result = row.get("result",{})
            print(i,scope,case["slots"],row["error"] or result.get("status","clique"),
                  result.get("certificate",{}).get("size") if not case["slots"] else
                  result.get("result",{}).get("edges"),row["in_time"],round(row["elapsed_ns"]/1e9,4),flush=True)
        del g,ref,witness
    return collect(directory)


def collect(directory):
    obj = read(directory/"registration.json")
    obj.update(results=[],graphs={},preparation={},sessions=[read(f) for f in sorted(directory.glob("session-*.json"))])
    for i,case in enumerate(cases()):
        started = read(directory/f"{i:03}.started")
        ensure(started["case"] == case, "Unmatched start")
        tag = started["session"]
        scope = case["scope"]
        times = read(directory/f"{scope}-{tag}.json")
        ensure(obj["graphs"].setdefault(scope,times["counts"]) == times["counts"], "Different input")
        obj["preparation"][f"{scope}/{tag}"] = times
        entry = directory/f"{i:03}.json"
        row = read(entry) if entry.exists() else dict(case=case,error="interrupted",in_time=False,
                                                       N=None,K=None,pass_95=None,hard_violations=None)
        obj["results"].append(dict(row,session=tag))
    return validate(obj)


def replay(data):
    people, flags, _ = source()
    for scope in SCOPES:
        g, ref, stats = prepare(people,flags,scope)
        ensure(stats["counts"] == data["graphs"][scope], "Source check failed")
        witness = None
        for row in data["results"]:
            case = row["case"]
            if case["scope"] == scope:
                witness = verification(g,ref,case,row,witness)
        del g,ref,witness


def main():
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("mode",choices=("run","export","check","replay"))
    cmd.add_argument("--out",type=Path)
    cmd.add_argument("--archive",type=Path, default=ARCHIVE)
    args = cmd.parse_args()
    if args.mode in ("run","export") and not args.out:
        cmd.error("Provide a checkpoint directory")
    if args.mode == "run":
        data = run(args.out)
    elif args.mode == "export":
        data = collect(args.out)
        save(args.archive,data)
    else:
        data = validate(read(args.archive))
        if args.mode == "replay":
            replay(data)
    print(SPEC["id"], fingerprint(data), sum(x["in_time"] for x in data["results"]),
          "on time of",len(data["results"]))


if __name__ == "__main__":
    main()
