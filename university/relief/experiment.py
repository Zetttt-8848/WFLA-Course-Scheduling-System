"""One timed delivery per registered incident and treatment. Independent cold replay is separate."""
from __future__ import annotations

import argparse
from base64 import b64decode, b64encode
from datetime import datetime, timezone
import json
import math
from pathlib import Path
from time import monotonic_ns
import zlib

from ..campus.protocol import digest
from ..campus.runner import environment, peak_mib, read, save
from ..campus.schema import check
from ..confirmation.registration import code_version
from ..confirmation.publication import BUNDLE
from .ceiling import upper
from .inputs import HERE, PROTOCOL, arms, prepare, published
from .outcomes import verify_choice
from .planner import optimize

BRANCHES = ("unrestricted", "capped", "require_entrants", "capped_entrants")
ENGINE = ("__init__.py","inputs.py","planner.py","ceiling.py","outcomes.py","experiment.py",
          "../confirmation/publication.py")
ARCHIVE = HERE / "evidence.json"
MAX_BYTES = 32_000_000
TIME_NS = 20_000_000_000
MEMORY = 768


def utc():
    return datetime.now(timezone.utc).isoformat()


def encode(data):
    return json.dumps(data,allow_nan=False,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()


def seal(scopes):
    return dict(id="contingency-frontier-1", registration=digest(read(PROTOCOL)),
                source=digest({k:(HERE/k).read_text("utf8") for k in ENGINE}),
                control=code_version(), rehearsal=BUNDLE, scenarios=[unit.name for unit in scopes],
                workers=1, seed=260901, memory_mib=MEMORY, limit_ns=TIME_NS, pass_95=None)


def checked(state, proposal, ceiling):
    """A mismatch leaves optimality open. A proof never substitutes for a timetable."""
    audits = {}
    for label in BRANCHES:
        candidate = proposal[label]
        proof = ceiling[label]
        if candidate is None:
            audits[label] = dict(status="certified_empty" if proof is None else "no_witness",
                                 report=None, exact=False)
            continue
        _, report = verify_choice(state,candidate,capped=label.startswith("capped"))
        if label.endswith("entrants"):
            check(report["new_K"] == min(report["new_N"],state["arm"].capacity)>0,
                  "Incomplete additional treatment")
        check(proof is not None and proposal[label]["score"] <= proof["score"]
              and report["K"] <= proof["total"], "Invalid structural bound")
        exact = proposal[label]["score"] == proof["score"]
        audits[label] = dict(status="matched" if exact else "bound_open",report=report,
                             exact=exact, absolute_K_exact=report["K"]==proof["total"])
    return dict(arm=state["arm"].record(), event_hash=digest(state["event"]),
                original=digest(state["normal"]), changed=digest(state["changed"]),
                history=digest(state["changed"]["history"]), cap=state["ceiling"],
                affected=sorted(state["affected"]), intact=sorted(state["intact"]),
                new=sorted(state["entrants"]), proposed=proposal, ceiling=ceiling, audits=audits,
                pass_95=None)


def timed(source, arm):
    stamp = utc()
    start = monotonic_ns()
    try:
        state = prepare(source,arm)
        formed = monotonic_ns()
        proposal = optimize(state)
        solved = monotonic_ns()
        response = checked(state,proposal,upper(state))
        encoded = encode(response)
        memory = peak_mib()
        stop = monotonic_ns()
    except (ValueError,RuntimeError,TypeError,KeyError,IndexError,AttributeError,MemoryError,OverflowError) as exc:
        return dict(started=stamp,name=arm.name,error=type(exc).__name__,message=str(exc)[:300],
                    elapsed_ns=monotonic_ns()-start,peak_mib=peak_mib(),within_budget=False,
                    pass_95=None)
    return dict(started=stamp,name=arm.name,error=None, response=response,
                creation_ns=formed-start,optimization_ns=solved-formed,checking_delivery_ns=stop-solved,
                elapsed_ns=stop-start,peak_mib=memory,bytes=len(encoded),receipt=digest(response),
                within_budget=stop-start<=TIME_NS and memory<=MEMORY,pass_95=None)


def verify_slot(entry, arm, source=None, *, recalculate=False):
    check(entry["name"]==arm.name and type(entry["elapsed_ns"]) is int and entry["elapsed_ns"]>0 and
          math.isfinite(entry["peak_mib"]) and entry["peak_mib"]>0 and entry["pass_95"] is None,
          "Invalid measurement")
    if entry["error"] is not None:
        check(not entry["within_budget"] and "response" not in entry, "Failure marked as delivered")
        return
    check(entry["within_budget"] is (entry["elapsed_ns"]<=TIME_NS and entry["peak_mib"]<=MEMORY)
          and all(type(entry[k]) is int and entry[k]>=0
                  for k in ("creation_ns","optimization_ns","checking_delivery_ns")) and
          entry["creation_ns"]+entry["optimization_ns"]+entry["checking_delivery_ns"]==entry["elapsed_ns"],
          "Invalid deadline credit")
    result = entry["response"]
    check(result["arm"]==arm.record() and result["pass_95"] is None and entry["receipt"]==digest(result)
          and entry["bytes"]==len(encode(result)) and set(result["audits"])==set(BRANCHES),
          "Damaged delivery")
    if source is not None:
        state = prepare(source,arm)
        fresh = checked(state,result["proposed"],upper(state))
        check(digest(fresh)==entry["receipt"], "Independent reconstruction differs")
        if recalculate:
            check(digest(optimize(state))==digest(result["proposed"]), "Choice by edits differs")


def package(directory):
    original = published()
    scopes = list(arms(original[2]))
    about = read(directory/"registry.json")
    check(about["registration"]==seal(scopes),"Different code or data")
    results = []
    for i,arm in enumerate(scopes):
        token = directory / f"{i:03}.started"
        check(read(token)["name"] == arm.name, "Wrong position")
        target = directory / f"{i:03}.json"
        if target.exists():
            entry = read(target)
            verify_slot(entry,arm)
        else:
            entry = dict(name=arm.name,error="interrupted",pass_95=None,within_budget=False)
        results.append(entry)
    return dict(**about,results=results)


def run(directory):
    # A durable start marker rules out an unrecorded second chance on resume.
    original = published()
    scopes = list(arms(original[2]))
    registration = seal(scopes)
    directory.mkdir(exist_ok=True,parents=True)
    header = directory/"registry.json"
    if header.exists():
        check(read(header)["registration"]==registration,"Checkpoint mismatch")
    else:
        check(not any(directory.iterdir()), "Unexpected output files")
        save(header, dict(registration=registration,host=environment(),started=utc()))
    for i,arm in enumerate(scopes):
        token = directory / f"{i:03}.started"
        target = directory / f"{i:03}.json"
        if token.exists():
            check(read(token)["name"] == arm.name,"Unexpected checkpoint")
            if target.exists():
                verify_slot(read(target),arm)
            else:
                print(i,arm.name,"interrupted, remains unscored",flush=True)
            continue
        check(not target.exists(),"Unknown previous delivery")
        save(token,dict(name=arm.name,stamp=utc()))
        result = timed(original,arm)
        save(target,result)
        verify_slot(result,arm)
        print(i,arm.name,result["error"] or "delivered",
              round(result["elapsed_ns"]/1e9,4),result["within_budget"],flush=True)
    return package(directory)


def compress(packet):
    raw = encode(packet)
    check(0<len(raw)<MAX_BYTES, "Unexpected bundle size")
    return dict(id=packet["registration"]["id"], evidence_type="synthetic", pass_95=None,
                sha256=digest(packet), size=len(raw), json_zlib_base64=b64encode(
                    zlib.compress(raw,9)).decode("ascii"))


def open_archive(path=ARCHIVE, *, full=False, recalculate=False):
    check(path.stat().st_size < MAX_BYTES, "Oversized archive")
    envelope = read(path)
    check(envelope["id"]=="contingency-frontier-1" and envelope["evidence_type"]=="synthetic"
          and envelope["pass_95"] is None, "Wrong evidence class")
    inflater = zlib.decompressobj()
    raw = inflater.decompress(b64decode(envelope["json_zlib_base64"],validate=True),MAX_BYTES)
    check(inflater.eof and not inflater.unconsumed_tail and not inflater.unused_data and
          envelope["size"] == len(raw)<MAX_BYTES, "Incomplete compressed results")
    data = json.loads(raw)
    original = published()
    scopes = list(arms(original[2]))
    check(digest(data)==envelope["sha256"] and encode(data)==raw and data["registration"]==seal(scopes),
          "Unreconciled observations")
    for entry,arm in zip(data["results"],scopes,strict=True):
        if entry["error"]=="interrupted":
            check(entry==dict(name=arm.name,error="interrupted",pass_95=None,within_budget=False),
                  "Improper interrupted record")
            continue
        verify_slot(entry,arm,original if full or recalculate else None,recalculate=recalculate)
    return data


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("run","archive","verify","expand"))
    p.add_argument("--out",type=Path)
    p.add_argument("--archive",type=Path,default=ARCHIVE)
    p.add_argument("--recalculate",action="store_true")
    args = p.parse_args()
    if args.mode != "verify" and not args.out:
        p.error("--out is required")
    if args.mode == "run":
        packet = run(args.out)
    elif args.mode == "archive":
        packet = package(args.out)
        save(args.archive,compress(packet))
    else:
        packet = open_archive(args.archive,full=True,recalculate=args.recalculate)
        if args.mode == "expand":
            args.out.mkdir(parents=True,exist_ok=False)
            save(args.out / "metadata.json",{k:v for k,v in packet.items() if k!="results"},pretty=True)
            source = published()
            for i,(entry,arm) in enumerate(zip(packet["results"],arms(source[2]),strict=True)):
                state = prepare(source,arm)
                folder = args.out / f"{i:03}"
                save(folder/"record.json", entry,pretty=True)
                for key in ("original","normal","event","changed"):
                    save(folder/f"{key}.json",state[key],pretty=True)
    print("Archive",digest(packet),"trials",len(packet["results"]),
          "within budget",sum(x["within_budget"] for x in packet["results"]))


if __name__ == "__main__":
    main()
