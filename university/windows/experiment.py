"""One timed delivery for each of the 112 registered policy and incident combinations."""
from __future__ import annotations

import argparse
import math
from pathlib import Path
from time import monotonic_ns

from ..campus.metrics import measure
from ..campus.protocol import digest
from ..campus.runner import environment, peak_mib, read, save
from ..campus.schema import check
from ..confirmation.registration import code_version
from ..confirmation.publication import BUNDLE
from ..relief import experiment as old
from ..relief.outcomes import verify_choice
from .authority import baselines, incident, policies
from .bound import bound
from .optimize import solve, value

HERE = Path(__file__).parent
PLAN = HERE.parent/"relief"/"windows.json"
ARCHIVE = HERE/"dispatch.json"
VIEWS = ("capped","unrestricted")
ENGINE = ("__init__.py","authority.py","bound.py","optimize.py","experiment.py",
          *("../relief/"+name for name in old.ENGINE))
NANO = 20_000_000_000
MEMORY = 768


def lock(recipes):
    protocol = read(PLAN)
    names = list(policies(recipes))
    previous = old.open_archive()
    controls = {r["name"]:r for r in previous["results"]}
    check(len(names) == len({p.name for p in names}) == 112 and len(controls) == 94
          and {p.control for p in names} <= controls.keys()
          and len({p.control for p in names}) == 28, "Wrong scenarios")
    check(protocol["source"] == dict(study=previous["registration"]["id"], archive=digest(previous),
                                     baseline=BUNDLE) and protocol["id"] == "approved-windows-1"
          and protocol["pass_95"] is None, "Different development archive")
    return dict(id=protocol["id"], evidence_type="synthetic", pass_95=None, protocol=digest(protocol),
                source=digest({n:(HERE/n).read_text("utf8") for n in ENGINE}), control=code_version(),
                cases=[p.name for p in names], recipes=digest(recipes), workers=1, seed=260901,
                per_solver_s=7, total_ns=NANO, memory_mib=MEMORY)


def review_view(state, key, raw, optimistic):
    status = raw["status"]
    check(status in ("OPTIMAL","FEASIBLE","INFEASIBLE","MODEL_INVALID","UNKNOWN")
          and (raw["chosen"] is not None) == (status in ("OPTIMAL","FEASIBLE"))
          and raw["seconds"] == 7 and 0 <= raw["runtime"] and math.isfinite(raw["runtime"]),
          "Unexpected solve status")
    if raw["chosen"] is None:
        return dict(report=None, status="no_schedule_by_bound" if optimistic is None else "no_witness",
                    matched=False, absolute=False)
    audit, report = verify_choice(state,raw["chosen"],capped=key=="capped")
    profiles = measure(state["changed"],audit)
    risk = {who:sum(v["high_same_day"] > 0 for v in profiles[who]["people"].values())
            for who in ("student","instructor")}
    vector = [*raw["chosen"]["score"],-sum(risk.values())]
    check(raw["score"] == vector and raw["objective"] == value(vector) <= raw["upper"]
          and (status != "OPTIMAL" or raw["objective"] == raw["upper"]), "Priority or harm mismatch")
    check(optimistic and vector[:4] <= optimistic["best"] and report["K"] <= optimistic["upper"],
          "Witness contradicts bound")
    matched = vector[:4] == optimistic["best"]
    return dict(report=report, status="matched" if matched else "gap", matched=matched,
                absolute=report["K"] == optimistic["upper"], risk=risk,
                loads={who:profiles[who]["all"]["peak"] for who in risk},
                loads_hash=digest(profiles))


def checked(state, choices):
    optimistic = bound(state)
    check(set(choices) == set(VIEWS), "Incomplete search")
    audits = {k:review_view(state,k,choices[k],optimistic[k]) for k in VIEWS}
    return dict(policy=state["policy"].record(), control=state["policy"].control, pass_95=None,
                event=digest(state["event"]), normal=digest(state["normal"]),
                demand=digest(state["changed"]["students"]), changed=digest(state["changed"]),
                history=digest(state["changed"]["history"]), cap=state["ceiling"],
                affected=sorted(state["affected"]), intact=sorted(state["intact"]),
                new=sorted(state["entrants"]), proposed=choices, ceiling=optimistic, audits=audits)


def timed(prepared, recipes, policy):
    stamp = old.utc()
    start = monotonic_ns()
    try:
        state = incident(prepared,recipes,policy)
        formed = monotonic_ns()
        answers = {key:solve(state,capped=key=="capped") for key in VIEWS}
        solved = monotonic_ns()
        response = checked(state,answers)
        packet = old.encode(response)
        receipt = digest(response)
        high = peak_mib()
        stop = monotonic_ns()
        check(high and math.isfinite(high), "Process memory unavailable")
    except (ValueError, RuntimeError, TypeError, KeyError, IndexError, AttributeError,
            MemoryError, ArithmeticError) as error:
        return dict(stamp=stamp,name=policy.name,error=type(error).__name__,message=str(error)[:240],
                    elapsed_ns=monotonic_ns()-start,peak_mib=peak_mib(),in_time=False,pass_95=None)
    return dict(stamp=stamp,name=policy.name,error=None,response=response,
                creation_ns=formed-start,optimization_ns=solved-formed,checking_ns=stop-solved,
                elapsed_ns=stop-start,peak_mib=high,payload_bytes=len(packet),receipt=receipt,
                in_time=stop-start<=NANO and high<=MEMORY,pass_95=None)

def inspect(entry, policy, resources=None, *, solve_again=False):
    check(entry["name"] == policy.name and entry["pass_95"] is None, "Entry does not match registration")
    if entry["error"] is not None:
        check(entry["in_time"] is False and "response" not in entry, "Failure credited")
        return
    high, ns = entry["peak_mib"], entry["elapsed_ns"]
    subdivisions = [entry[k] for k in ("creation_ns","optimization_ns","checking_ns")]
    check(type(ns) is int and ns > 0 and all(type(n) is int and n >= 0 for n in subdivisions)
          and sum(subdivisions) == ns and math.isfinite(high) and high > 0
          and entry["in_time"] is (ns<=NANO and high<=MEMORY), "Measurement inconsistent")
    response = entry["response"]
    check(digest(response) == entry["receipt"] and entry["payload_bytes"] == len(old.encode(response))
          and response["pass_95"] is None and response["policy"] == policy.record()
          and response["control"] == policy.control and set(response["audits"]) == set(VIEWS)
          and set(response["proposed"]) == set(VIEWS), "Changed delivery")
    if resources:
        state = incident(*resources,policy)
        got = checked(state,response["proposed"])
        check(digest(got) == entry["receipt"], "Unable to reproduce the audit or bound")
        if solve_again:
            for key in VIEWS:
                before = response["proposed"][key]
                after = solve(state,capped=key=="capped")
                for field in ("status","score","chosen","upper","objective"):
                    check(digest(before.get(field)) == digest(after.get(field)), "Solver replay differs")


def check_packet(packet, resource, *, replay=False, solve_again=False):
    prepared,recipes,setup = resource
    check(packet["registration"] == lock(recipes) and packet["initial"] == setup["initial"]
          and packet["preparation_ns"] > 0, "Different prepared policies")
    for row,p in zip(packet["results"],policies(recipes),strict=True):
        inspect(row,p,(prepared,recipes) if replay or solve_again else None,solve_again=solve_again)
    return packet


def collect(directory, resource):
    packet = read(directory/"registry.json")
    packet["results"] = []
    for i,p in enumerate(policies(resource[1])):
        check(read(directory/f"{i:03}.started")["name"] == p.name, "Wrong checkpoint name")
        entry = directory/f"{i:03}.json"
        packet["results"].append(read(entry) if entry.exists() else
            dict(name=p.name,error="interrupted",in_time=False,pass_95=None))
    return check_packet(packet,resource)


def run(directory):
    directory.mkdir(exist_ok=True,parents=True)
    path = directory/"registry.json"
    resource = baselines()
    prepared,recipes,setup = resource
    record = lock(recipes)
    if path.exists():
        prior = read(path)
        check(prior["registration"] == record and prior["initial"] == setup["initial"],
              "Different checkpoint input")
    else:
        check(not any(directory.iterdir()), "Unrecognized run folder")
        save(path,dict(registration=record,started=old.utc(),host=environment(),**setup))
    for i,p in enumerate(policies(recipes)):
        entry = directory/f"{i:03}.json"
        start = directory/f"{i:03}.started"
        if start.exists():
            check(read(start)["name"] == p.name,"Wrong previous trial")
            if entry.exists():
                inspect(read(entry),p)
            continue
        check(not entry.exists(),"Unmarked delivery")
        save(start,dict(name=p.name,stamp=old.utc()))
        row = timed(prepared,recipes,p)
        save(entry,row)
        inspect(row,p)
        outcome = row.get("response",{}).get("audits",{})
        print(i,p.name,row["error"] or [x["status"] for x in outcome.values()],
              round(row["elapsed_ns"]/1e9,4),row["in_time"],flush=True)
    return collect(directory,resource)


def load(path=ARCHIVE, *, replay=False, solve_again=False):
    from base64 import b64decode
    import json
    import zlib
    check(path.stat().st_size < old.MAX_BYTES,"Archive too large")
    env = read(path)
    check(env["id"] == "approved-windows-1" and env["pass_95"] is None
          and env["evidence_type"] == "synthetic", "Different evidence")
    inflater = zlib.decompressobj()
    raw = inflater.decompress(b64decode(env["json_zlib_base64"],validate=True),old.MAX_BYTES)
    check(inflater.eof and not inflater.unused_data and not inflater.unconsumed_tail
          and 0 < len(raw) == env["size"] < old.MAX_BYTES, "Incomplete archive")
    data = json.loads(raw)
    check(old.encode(data) == raw and digest(data) == env["sha256"], "Bad digest")
    return check_packet(data,baselines(),replay=replay,solve_again=solve_again)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("run","pack","check","replay","expand"))
    cli.add_argument("--out",type=Path)
    cli.add_argument("--archive",default=ARCHIVE,type=Path)
    cli.add_argument("--solve-again",action="store_true")
    args = cli.parse_args()
    if args.mode in ("run","pack","expand") and not args.out:
        cli.error("Supply a directory")
    if args.mode == "run":
        data = run(args.out)
    elif args.mode == "pack":
        data = collect(args.out,baselines())
        save(args.archive,old.compress(data))
    else:
        data = load(args.archive,replay=args.mode!="check",solve_again=args.solve_again)
        if args.mode == "expand":
            source,recipes,_ = baselines()
            args.out.mkdir(exist_ok=False,parents=True)
            save(args.out/"header.json",{k:v for k,v in data.items() if k!="results"},pretty=True)
            for i,(row,p) in enumerate(zip(data["results"],policies(recipes),strict=True)):
                s = incident(source,recipes,p)
                folder = args.out/f"{i:03}"
                save(folder/"delivery.json",row,pretty=True)
                for k in ("original","normal","event","changed"):
                    save(folder/(k+".json"),s[k],pretty=True)
    print(digest(data),sum(r["in_time"] for r in data["results"]),"of",len(data["results"]))


if __name__ == "__main__":
    main()
