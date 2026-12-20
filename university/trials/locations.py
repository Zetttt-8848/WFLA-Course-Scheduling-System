"""Every existing room and every other official/assumed block on the failed profile."""
from __future__ import annotations
import argparse
from copy import deepcopy
from pathlib import Path
from .archive import require
from .profile import generate
from .run import save_once
from .cuts import Relaxation
from ..campus.protocol import digest,freeze
from ..campus.runner import read,save,environment,execute
from ..campus.metrics import measure
from ..campus.witness import line,compact,replay

DESIGN=read(Path(__file__).with_name("locations.json"))
PATH=Path(__file__).parent/"evidence"/DESIGN["id"]/"alternatives.json"
SOURCE="university/trials/evidence/"+DESIGN["id"]+"/alternatives.json"
KEY="illinois.edu"


def choices():
    """Scenario-specific room and clock permissions, leaving the old choice intact."""
    d=generate(KEY)
    for x in sorted(d["rooms"],key=lambda r:r["id"]):
        for cap in (8,57,58,64):
            alt=deepcopy(d)
            s=next(r for r in alt["sections"] if r["id"]=="Core-B")
            reason=None
            if x["capacity"]<cap:
                reason="physical_capacity"
            elif x["id"]==s["options"][0]["room"] and cap==s["options"][0]["capacity"]:
                reason="original_choice"
            option=dict(s["options"][0],room=x["id"],capacity=cap,id="alternate")
            s["options"].append(option)
            label=f"reserve_{x['id']}_{cap}"
            alt.update(scenario_id=label,counterfactual=dict(kind="location",option=option))
            yield label,alt,reason
    for k in sorted(d["patterns"]):
        alt=deepcopy(d)
        s=next(r for r in alt["sections"] if r["id"]=="Core-A")
        if k==s["options"][0]["pattern"]:
            continue
        option=dict(s["options"][0],pattern=k,id="alternate")
        s["options"].append(option)
        label="retiming_"+k
        alt.update(scenario_id=label,counterfactual=dict(kind="time",option=option))
        yield label,alt,None


def register():
    m=freeze(generate(KEY))
    cases={}
    for name,d,reason in choices():
        manifest=freeze(d)
        require(m["demand_hash"]==manifest["demand_hash"],"Roster changed")
        cases[name]=dict(manifest=digest(manifest),skip=reason)
    return dict(design=DESIGN,source=digest(m),cases=cases)


def run(directory):
    folder=Path(directory)
    env=environment()
    require(env["dirty"] is False and env["commit"],"Use a clean source revision")
    save_once(folder/"study.json",dict(registration=register(),environment=env))
    for label,d,reason in choices():
        if reason:
            continue
        path=folder/(label+".json")
        if not path.exists():
            save(path,compact(execute(d,mode="coverage",retain=True)))
        w=read(path)
        replay(d,freeze(d),w)
        print(label,w["summary"]["K"],w["log"]["status"],flush=True)


def check(study):
    require(study["meta"]["registration"]==register() and
            not study["meta"]["environment"]["dirty"],"Design drift")
    records=study["certificates"]
    require(set(records)=={k for k,_,r in choices() if not r},"Incomplete panel")
    for label,d,reason in choices():
        m=freeze(d)
        if reason:
            yield dict(school_id=KEY,term=d["term"],scenario_id=label,run_id=DESIGN["id"],
                       evidence_type="synthetic",N=m["N"],K=None,hard_violations=None,pass_95=None,
                       status="structurally_excluded",blocker=reason,artifact_path=SOURCE,
                       coverage=d["counterfactual"])
            continue
        w=records[label]
        require(w["log"]["mode"]=="coverage" and w["log"]["retain_incumbents"],"Wrong method")
        plan,a=replay(d,m,w)
        cut=Relaxation(d).certificate()
        require(w["summary"]["K"] is None or w["summary"]["K"]<=cut["K_upper"],"Proof conflict")
        info=dict(d["counterfactual"],K_upper=cut["K_upper"],bound_hash=digest(cut),
                  used=any(i=="alternate" for i in plan["open"].values()) if plan else None)
        row=line(d,w,DESIGN["id"],SOURCE,loads=measure(d,a) if a and a["valid"] else None,extra=info)
        if row["status"]=="observed_only":
            row.update(blocker="new_authorization_in_simulation")
        yield row


def progress_rows(source=PATH):
    if source.exists():
        yield from check(read(source))


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("op",choices=("run","release","verify"))
    cli.add_argument("--out",type=Path)
    args=cli.parse_args()
    if args.op!="verify" and not args.out:
        cli.error("Output directory is required")
    if args.op=="run":
        run(args.out)
        return
    if args.op=="release":
        payload=dict(meta=read(args.out/"study.json"),certificates={
            k:read(args.out/(k+".json")) for k,d,reason in choices() if not reason})
        list(check(payload))
        save_once(PATH,payload)
    for row in check(read(PATH)):
        print(row["scenario_id"],row["K"],row["N"],row["status"])


if __name__=="__main__":
    main()
