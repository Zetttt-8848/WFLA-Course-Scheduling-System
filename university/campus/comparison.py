"""Pre-registered synthetic load contrast with sensitivity checks and individual replay."""
from pathlib import Path
import argparse
from .metrics import measure,comparison
from .protocol import SPEC,digest,freeze
from .runner import environment,execute,save,read
from .witness import compact,replay,line
from .fixtures import concentration

ROOT=Path(__file__).resolve().parents[2]
FOLDER=ROOT/"university"/"evidence"/"load"


def plan_set():
    yield "published","published",(1,1)
    yield "coverage","coverage",(1,1)
    for ws,wt in SPEC["comfort"]["weights"]:
        yield f"balanced-{ws}-{wt}","balanced",(ws,wt)


def summarize(change):
    return {**{k:change[k] for k in ("K_before","K_after","lost","mandatory_losses",
                                      "no_loss_guard","both_primary_improved")},
            **{role:dict(common=change[role]["common"],
                         metrics={key:[r["before"]["p95"],r["after"]["p95"],
                                       r["difference"]["mean"],r["worse"],r["improved"]]
                                  for key,r in change[role]["paired"].items()})
               for role in ("student","instructor")}}


def produce(path):
    results=[]
    for variant in ("both","student","teacher"):
        d=concentration(side=variant)
        m=freeze(d)
        data={}
        for label,mode,weights in plan_set():
            b=execute(d,mode=mode,weights=weights,manifest=m)
            a=b["audit"]
            if not a or not a["valid"]:
                raise RuntimeError("Synthetic contrast did not return a verifiable timetable")
            data[label]=a,measure(d,a,daily=True)
            comparisons={k:summarize(comparison(*[data[t][0] for t in (k,label)],
                                                  *[data[t][1] for t in (k,label)]))
                         for k in ("published","coverage") if k in data and label!=k}
            results.append(dict(variant=variant,label=label,certificate=compact(b),comparisons=comparisons))
    save(path,dict(hardware=environment(),tests=results,
                   metric_columns=["base_p95","new_p95","mean_delta","worse","improved"]))
    return list(verify(path))


def verify(path,export=None):
    data={}
    seen=set()
    for row in read(path)["tests"]:
        label,side=row["label"],row["variant"]
        cert=row["certificate"]
        if (side,label) in seen:
            raise ValueError("Duplicate contrast")
        seen.add((side,label))
        d=concentration(side=side)
        m=freeze(d)
        _,a=replay(d,m,cert)
        loads=measure(d,a,daily=True)
        expected={k for k in ("published","coverage") if (side,k) in data}
        if set(row["comparisons"])!=expected:
            raise ValueError("Missing baseline")
        for k in sorted(expected):
            base,x=data[side,k]
            change=comparison(base,a,x,loads)
            if digest(summarize(change))!=digest(row["comparisons"][k]):
                raise ValueError("Paired metrics changed")
            if export is not None:
                save(Path(export)/f"{side}-{label}-vs-{k}.json",change)
        if export is not None:
            save(Path(export)/f"{side}-{label}.json",loads)
        data[side,label]=a,loads
        yield line(d,cert,path.stem+"-"+label,"university/evidence/load/"+path.name,
                   loads=loads,extra=dict(adjacent_students=loads["student"]["all"]["adjacent_high"]["total"],
                                          adjacent_teachers=loads["instructor"]["all"]["adjacent_high"]["total"],
                                          improved_against=[k for k,c in row["comparisons"].items()
                                                            if c["both_primary_improved"]]))
    if seen!={(s,k) for s in ("both","student","teacher") for k,_,_ in plan_set()}:
        raise ValueError("Incomplete sensitivity grid")


def progress_rows():
    for file in sorted(FOLDER.glob("*.json")):
        yield from verify(file)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new",type=Path)
    p.add_argument("--export",type=Path)
    options=p.parse_args()
    if options.new:
        produce(options.new)
    for file in [options.new] if options.new else sorted(FOLDER.glob("*.json")):
        for r in verify(file,options.export):
            print(r["school_id"],r["run_id"],r["K"],r["N"],r["student_load_p95"],r["instructor_load_p95"])
