"""Capture a reproducible, tiny set of synthetic witnesses and replay them without optimizing."""
import argparse
from pathlib import Path
from .diagnostics import seat_cuts
from .fixtures import capacity_demo,joint_demo,cross_listed,registration_demo,registration_budget
from .runner import execute,read,save,signpost
from .protocol import digest,freeze

ROOT=Path(__file__).resolve().parents[2]
PROOFS=ROOT/"university"/"evidence"/"bounds"
CASES={
    "original":lambda:capacity_demo(),
    "extra-4":lambda:capacity_demo(94),
    "extra-5":lambda:capacity_demo(95),
    "joint":joint_demo,"quota":cross_listed,
    "quota-empty":lambda:cross_listed(0),
    "linked-registration":registration_demo,
    "registration-plus-one":lambda:registration_budget(1),
    "registration-plus-two":lambda:registration_budget(2),
    "registration-move":lambda:registration_budget(redistribute=True)
}


def instance(case):
    doc=CASES[case]()
    if case=="quota-empty":
        doc["scenario_id"]="no-qualified-reserve-users"
    return doc


def produce(path, cases=None):
    entries=[]
    for case in CASES if cases is None else cases:
        d=instance(case)
        modes=(["coverage","decomposed","balanced"] if case=="joint" else
               ["published","coverage","physical","balanced"] if case=="linked-registration" else ["coverage"])
        for mode in modes:
            b=execute(d,mode=mode)
            entries.append({**{k:v for k,v in b.items() if k not in ("manifest","audit")},
                            "case":case,"sealed_hash":digest(b["manifest"]),
                            "individual_hash":digest(b["audit"]["outcomes"]),
                            "cut":seat_cuts(d)})
    save(path,entries)
    return list(verify(path))


def verify(path):
    for r in read(path):
        d=instance(r["case"])
        manifest=freeze(d)
        raw=r["solver"]
        if r["sealed_hash"]!=digest(manifest) or r["cut"]!=seat_cuts(d):
            raise ValueError("Inputs or cut changed")
        audit,summary=signpost(d,manifest,raw)
        if (not audit or not audit["valid"] or summary!=r["summary"]
                or digest(audit["outcomes"])!=r["individual_hash"]
                or summary["K"]>r["cut"]["K_upper"]):
            raise ValueError("Ledger does not support summary")
        if (r["case"] in ("original","extra-4","extra-5","linked-registration") or
                r["case"].startswith("registration-")) and summary["K"]!=r["cut"]["K_upper"]:
            raise ValueError("Seat bound not sharp")
        yield dict(school_id=d["school_id"],term=d["term"],scenario_id=d["scenario_id"],
                   run_id=path.stem+"-"+raw["mode"],evidence_type="synthetic",
                   coverage=dict(threshold_met=summary["threshold_met"],upper=r["cut"]["K_upper"],
                                 target=r["cut"]["target"],required=summary["required"],
                                 required_met=summary["required_met"],primary_rate=summary["primary_rate"],
                                 groups_below=summary["groups_below"],peak_mib=raw.get("peak_mib")),
                   N=audit["N"],K=audit["K"],hard_violations=audit["hard_violations"],
                   pass_95=None,runtime_s=raw["runtime_s"],status=summary["status"],
                   blocker="capacity_bound" if r["cut"]["proved_below"] else "synthetic_only",
                   artifact_path="university/evidence/bounds/"+path.name)


def progress_rows():
    for file in sorted(PROOFS.glob("*.json")):
        yield from verify(file)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--new",type=Path,help="Write a new synthetic evidence file. Never overwrites data.")
    cli.add_argument("--case",choices=CASES,action="append",help="One or more predeclared new cases.")
    args=cli.parse_args()
    rows=produce(args.new,args.case) if args.new else progress_rows()
    for r in rows:
        print(r["school_id"],r["scenario_id"],r["run_id"],r["K"],"/",r["N"],r["status"])
