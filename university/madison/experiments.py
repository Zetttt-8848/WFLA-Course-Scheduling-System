"""Run the predeclared cases once, append only, and replay from compact plan witnesses."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from itertools import groupby
from pathlib import Path
import json

from ..campus.protocol import freeze, digest
from ..campus.runner import execute, signpost, seal, save, read
from ..campus.metrics import measure
from .instance import build, pairs
from .bounds import ceiling
from .registration import cases, arms, DESIGN, ROOT


def identity(c,mode,ws,wt):
    return f"{c['id']}-{mode}-{ws}{wt}"


def pack(doc,plan):
    """Run-length encode ordered, complete allocation maps, including the unassigned."""
    if plan is None:
        return None
    ordered=sorted(p["id"] for p in doc["students"])
    if sorted(plan["assignments"])!=ordered or plan["input_hash"]!=digest(doc):
        raise ValueError("Wrong input or incomplete ledger")
    groups=groupby(plan["assignments"][u] for u in ordered)
    runs=[[sum(1 for _ in same),alloc] for alloc,same in groups]
    return dict(open=plan["open"],runs=runs,sha256=digest(plan))


def unpack(doc,encoded):
    if encoded is None:
        return None
    ordered=sorted(p["id"] for p in doc["students"])
    if not all(type(n) is int and n>0 for n,_ in encoded["runs"]):
        raise ValueError("Invalid allocation run")
    if sum(n for n,_ in encoded["runs"])!=len(ordered):
        raise ValueError("Omitted applicant or extra row")
    rows=(alloc for n,alloc in encoded["runs"] for _ in range(n))
    plan=dict(input_hash=digest(doc),open=encoded["open"],assignments=dict(zip(ordered,rows,strict=True)))
    if digest(plan)!=encoded["sha256"]:
        raise ValueError("Plan integrity error")
    return plan


def evidence(doc,summary,review,mode):
    upper=ceiling(doc,mode)
    stats=dict(upper=sum(r["upper"] for r in upper),groups=upper,incidence_hash=digest(pairs(doc)))
    if not review or not review.get("valid"):
        return stats
    counts=Counter()
    for p in doc["students"]:
        outcome=review["outcomes"][p["id"]]
        if outcome["complete"] is True:
            counts[p["tags"][0]]+=1
        elif outcome["assigned"]:
            raise ValueError("A FIG was split")
    if sum(counts.values())!=summary["K"]:
        raise ValueError("Completion count mismatch")
    by_section={s["id"]:s for s in doc["sections"]}
    for r in upper:
        r["K"]=counts[r["fig"]]
        if r["K"]>r["upper"]:
            raise ValueError("Candidate exceeds independent proof")
        flags=set()
        if r["K"]<r["N"]:
            flags.update(v for causes in r["missing"].values() for v in causes)
            flags.update(k.rsplit("/",1)[-1] for k in r["conflicts"])
            if r["cap_witness"]:
                flags.add("reserved_limit")
            if r["K"]<r["upper"]:
                flags.add("joint_shortfall")
        r["flags"]=sorted(flags)
        r["missing_classes"]=sorted({by_section[k]["course"] for k in r["missing"]})
    comfort=measure(doc,review)
    stats.update(K_by_fig=[r["K"] for r in upper],outcomes_hash=digest(review["outcomes"]),
                 teacher_hash=digest(review["taught"]),occupancy_hash=digest(review["occupancy"]))
    for role in ("student","instructor"):
        stats[role]={key:comfort[role][key]["peak"] for key in ("all","active")}
    return stats


def record(doc,manifest,name,mode,ws,wt):
    result=execute(doc,mode=mode,manifest=manifest,variant=DESIGN["budget"],weights=(ws,wt))
    solver=result["solver"].copy()
    encoded=pack(doc,solver.pop("plan"))
    if unpack(doc,encoded)!=result["solver"]["plan"]:
        raise ValueError("Lossy encoding")
    proof=evidence(doc,result["summary"],result["audit"],mode)
    return dict(name=name,version=DESIGN["version"],design_hash=digest(DESIGN),
                manifest_hash=digest(manifest),solver=solver,plan=encoded,
                proof_hash=digest(proof),K_by_fig=proof.get("K_by_fig"),upper=proof["upper"],
                student=proof.get("student"),instructor=proof.get("instructor"),
                **{k:result[k] for k in ("summary","environment","started_utc","audit_s")})


def replay(doc,item,mode,ws,wt):
    manifest=freeze(doc,variant=DESIGN["budget"])
    s=item["solver"]
    if (item["design_hash"]!=digest(DESIGN) or item["manifest_hash"]!=digest(manifest)
            or item["version"]!=DESIGN["version"] or s["mode"]!=mode or s["weights"]!=[ws,wt]
            or s["seed"]!=manifest["seed"] or s["seed"]!=DESIGN["seed"]
            or any(s[k]!=v for k,v in manifest["limits"].items())):
        raise ValueError("Different experiment")
    plan=unpack(doc,item["plan"])
    review,summary=signpost(doc,manifest,dict(s,plan=plan))
    proof=evidence(doc,summary,review,mode)
    if (summary!=item["summary"] or digest(proof)!=item["proof_hash"] or any(
            proof.get(k)!=item[k] for k in ("upper","student","instructor","K_by_fig"))):
        raise ValueError("Independent review disagrees with publication")
    return plan,review,proof


def run(folder,*,resume=False):
    folder=Path(folder)
    if resume:
        if read(folder/"design.json")!=DESIGN:
            raise ValueError("Design changed")
    else:
        folder.mkdir(parents=True,exist_ok=False)
        save(folder/"design.json",DESIGN,pretty=True)
    for c in cases():
        doc=build(c)
        folder_case=folder/c["id"]
        manifest=seal(doc,folder_case/"manifest.json",DESIGN["budget"])
        if not (folder_case/"instance.json").exists():
            save(folder_case/"instance.json",doc)
        elif digest(read(folder_case/"instance.json"))!=manifest["input_hash"]:
            raise ValueError("Changed input")
        for mode,ws,wt in arms(c):
            name=identity(c,mode,ws,wt)
            path=folder_case/(name+".json")
            if path.exists():
                if not resume:
                    raise FileExistsError(path)
                item=read(path)
                replay(doc,item,mode,ws,wt)
            else:
                item=record(doc,manifest,name,mode,ws,wt)
                save(path,item)
            print(name,item["summary"]["status"],item["summary"]["K"],item["summary"]["N"],
                  item["upper"],round(item["solver"]["runtime_s"],2),flush=True)


def collate(folder,out):
    """Require the exact registered panels and independently reconstruct every plan."""
    folder=Path(folder)
    if read(folder/"design.json")!=DESIGN:
        raise ValueError("Unregistered design")
    rows=[]
    for c in cases():
        doc=build(c)
        for mode,ws,wt in arms(c):
            name=identity(c,mode,ws,wt)
            item=read(folder/c["id"]/(name+".json"))
            if item["name"]!=name:
                raise ValueError("Arm mismatch")
            replay(doc,item,mode,ws,wt)
            rows.append(json.dumps(item,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n")
    with Path(out).open("x",encoding="utf8",newline="\n") as f:
        f.writelines(rows)
    print(len(rows),"complete records")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("folder",type=Path)
    mode=cli.add_mutually_exclusive_group()
    mode.add_argument("--resume",action="store_true")
    mode.add_argument("--collate",type=Path)
    args=cli.parse_args()
    if args.collate:
        collate(args.folder,args.collate)
    else:
        run(args.folder,resume=args.resume)
