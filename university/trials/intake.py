"""Disjoint-person and distinct-section lower bounds for fixed demand incidents."""
from __future__ import annotations
from collections import Counter,defaultdict
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from itertools import combinations
import argparse

from ..campus.disrupt import impact
from ..campus.protocol import cohort,digest
from ..campus.runner import read
from ..campus.schema import validate
from ..campus.witness import replay
from ..reports import export_book
from .readiness import references,fetch,assess,schools,EVENTS,rebind,ID as SOURCE
from .archive import require
from .cuts import Relaxation,_best_subset
from .run import save_once

ROOT=Path(__file__).parent
DESIGN=read(ROOT/"intake.json")
ID=DESIGN["id"]
DEST=ROOT/"evidence"/ID


def floor95(n):
    return (95*n+99)//100


def disjoint(weights,keys):
    """Maximum sum of deficits whose underlying resource or people sets cannot overlap."""
    if len(weights)>28 or len(keys)!=len(weights):
        raise ValueError("Unsupported disjoint certificate size")
    bad=[sum(1<<j for j,g in enumerate(keys) if key & g) for key in keys]
    @lru_cache(None)
    def solve(mask):
        if mask==0:
            return 0,()
        bit=mask&-mask
        j=bit.bit_length()-1
        discard=solve(mask^bit)
        weight,subset=solve((mask^bit)&~bad[j])
        return max(discard,(weight+weights[j],(j,*subset))) if weights[j]>0 else discard
    val,indexes=solve((1<<len(keys))-1)
    require(all(not keys[i]&keys[j] for i,j in combinations(indexes,2)),"Overlap in bound")
    return dict(value=val,taken=list(indexes))


def buckets(doc):
    """Each listed person needs at least one seat of this component to become complete."""
    courses={r["id"]:r for r in doc["courses"]}
    canon={code:k for k,c in courses.items() for code in (k,*c.get("aliases",[]))}
    identifiers=defaultdict(set)
    for uid,p in cohort(doc)[0].items():
        for request in p.get("requests",[]):
            names=tuple(sorted({canon[k] for k in request["courses"]}))
            if request.get("count",1)>=len(names):
                parts=[(name,) for name in names]
            else:
                parts=[names]
            for subset in parts:
                components=set.intersection(*(set(courses[k]["components"]) for k in subset))
                for component in components:
                    identifiers[subset,component].add(uid)
    offerings=doc["sections"]
    for (names,component),people in sorted(identifiers.items()):
        sections={r["id"]:r for r in offerings if r["course"] in names and r["component"]==component}
        yield names,component,people,sections


def capacity(sections):
    seats={}
    for key,s in sections.items():
        valid=s.get("status","scheduled") in ("scheduled","async") and not s.get("cancelled")
        options=[o["capacity"]-s.get("occupied",0) for o in s["options"]
                 if valid and s.get("locked") in (None,o["id"])]
        seats[key]=max([0,*options])
    return seats


def ceiling_rooms(d):
    """Optimistically release every physical seat in every already allowed room, dates unchanged."""
    bigger=deepcopy(d)
    rooms={r["id"]:r["capacity"] for r in bigger["rooms"]}
    for s in bigger["sections"]:
        for o in s["options"]:
            if o.get("room") is not None:
                require(o["capacity"]<=rooms[o["room"]],"Unverified room capacity")
                o["capacity"]=rooms[o["room"]]
    return bigger


def capacitated(result):
    """Tighten each basket weight before using pair exclusions in a different course.

    Each feasible person of a signature must attend every mandatory single-choice
    course in it. Bound that signature even if it had exclusive use of those seats.
    Only then bound the people who can use one common room/time option together.
    """
    limits=defaultdict(list)
    for u in result["units"]:
        total=sum(max([0,*[max(0,v["seats"]) for v in s["cases"]]]) for s in u["classes"])
        limits[u["course"]].append(total)
    forced=[{r[0] for r in s["requests"] if len(r)==1} for s in result["signatures"]]
    caps=[min([s["size"],*[n for k in group for n in limits[k]]])
          for s,group in zip(result["signatures"],forced,strict=True)]
    best=sum(caps)
    binding=None
    for u in result["units"]:
        free=sum(v for v,group in zip(caps,forced) if u["course"] not in group)
        details=[]
        for section in u["classes"]:
            choices=[]
            for x in section["cases"]:
                weights=[min(c,w) for c,w in zip(caps,x["possible_counts"],strict=True)]
                edges=[(r["left"],r["right"]) for r in x["conflicts"]]
                achievable,_=_best_subset(weights,edges)
                choices.append(dict(option=x["option"],upper=min(achievable,x["seats"]),
                                    capacities=weights,conflicts=x["conflicts"]))
            details.append(dict(section=section["section"],maximum=max([0,*[r["upper"] for r in choices]]),
                                choices=choices))
        cut=free+sum(x["maximum"] for x in details)
        if cut<best:
            best=cut
            binding=dict(course=u["course"],component=u["component"],unrestricted=free,details=details)
    return dict(upper=best,binding=binding,signature_caps=caps,
                order=[s["requests"] for s in result["signatures"]])


def bounds(d,prior,entrants):
    validate(d)
    ids=set(cohort(d)[0])
    require(prior.isdisjoint(entrants) and (prior|entrants)<=ids and bool(entrants),"Wrong cohort IDs")
    g,h=floor95(len(ids)),floor95(len(entrants))
    rows=[]
    needs,additional,group_new=[],[],[]
    for names,component,members,sections in buckets(d):
        by=capacity(sections)
        cap=sum(by.values())
        incumbents=len(members&prior)
        newcomers=members&entrants
        full_min=max(0,g-len(ids-members))
        entrant_min=max(0,h-len(entrants-members))
        min_duty=max(full_min,incumbents+entrant_min)
        require(incumbents<=cap,"Cannot preserve prior mandatory seats")
        rows.append(dict(courses=list(names),component=component,people=len(members),prior=incumbents,
                         entrants=len(newcomers),authorized_max=cap,by_section=by,
                         whole_required=full_min,with_protection_required=min_duty,
                         whole_short=max(0,len(members)-cap),
                         entry_short=max(0,len(newcomers)+incumbents-cap),
                         extra=max(0,min_duty-cap)))
        needs.append(members)
        additional.append(set(sections))
        group_new.append(newcomers)
    missing=disjoint([r["whole_short"] for r in rows],needs)
    excluded=disjoint([r["entry_short"] for r in rows],group_new)
    # The increment certificate applies to changing capacities of these fixed existing sections.
    # A completely missing pool requires a new section and is not priced as independent capacity.
    require(all(additional),"No authorized section, use an offering-level proof")
    investment=disjoint([r["extra"] for r in rows],additional)
    result=Relaxation(d).certificate()
    require(not result["blocked"] and result["K_upper"] is not None,"Mandatory supply already contradictory")
    flow=capacitated(result)
    overall=min(len(ids)-missing["value"],result["K_upper"],flow["upper"])
    newcomers=min(len(entrants)-excluded["value"],overall-len(prior))
    require(overall>=len(prior) and newcomers>=0,"Upper bound violates known guarantees")
    return dict(N=len(ids),new_N=len(entrants),protected=len(prior),goal=g,new_goal=h,
                units=rows,missing=missing,unserved_new=excluded,increases=investment,
                time_upper=result["K_upper"],capacitated=flow,proof_hash=digest(result),K_upper=overall,
                new_upper=newcomers,whole_impossible=overall<g,entrant_impossible=newcomers<h,
                possible_not_proved=overall>=g and newcomers>=h)


def context(key):
    """Yield exactly the registrations and original before/after records."""
    packet=fetch(key)
    reg,d,m,_,_,_,events,_=references(key)
    original=packet["study"]
    require(reg==original["metadata"]["fixed"],"Different source registration")
    before,a=replay(d,m,original["normal"])
    require(a["valid"],"Missing verified starting schedule")
    protected={i for i,r in a["outcomes"].items() if r["complete"]}
    return packet,d,m,before,protected,events


def derive(key):
    packet,d,m,before,protected,events=context(key)
    audited=list(assess(key,packet["study"]))
    require([r for r,v in audited]==packet["rows"],"Input outcome mismatch")
    out={}
    for name,(row,details) in zip(EVENTS,audited[1:],strict=True):
        effect=rebind(events[name],before)
        x=impact(d,before,effect)
        c=row["coverage"]
        require(x["intact"]==protected and not x["affected"] and
                row["scenario_id"]==name and details["audit"]["valid"] and row["newly_unserved"]==0 and
                c["incumbent_K"]>=len(protected) and c["new_N"]==len(x["entrants"]),
                "Supply or cohort was changed")
        live=x["changed"]
        base=bounds(live,protected,x["entrants"])
        released=bounds(ceiling_rooms(live),protected,x["entrants"])
        for proof in (base,released):
            require(proof["N"]==row["N"] and proof["K_upper"]>=row["K"] and
                    proof["new_upper"]>=c["new_K"] and
                    (not c["joint_plus_entry"] or proof["possible_not_proved"]),"Invalid bound")
        require(base["new_upper"]<=released["new_upper"] and base["K_upper"]<=released["K_upper"],
                "Certificate weakened in wrong direction")
        out[name]=dict(input_hash=digest(live),source_row_hash=digest(row),observed_K=row["K"],
                       observed_new_K=c["new_K"],combined=c["combined_threshold"],entry_gate=c["joint_plus_entry"],
                       sharp_new=base["new_upper"]==c["new_K"],sharp_K=base["K_upper"]==row["K"],
                       original=base,room_limit=released)
    return dict(source_study=SOURCE,source_digest=packet["digest"],design=digest(DESIGN),
                school_id=key,term=d["term"],assessments=out)


def read_proof(key):
    obj=read(DEST/(key+".json"))
    z=obj["data"]
    require(obj["digest"]==digest(z) and z["source_digest"]==fetch(key)["digest"] and
            z["design"]==digest(DESIGN) and z["school_id"]==key and set(z["assessments"])==set(EVENTS),
            "Unexpected intake proof")
    return z


def save_proof(key):
    data=derive(key)
    save_once(DEST/(key+".json"),dict(data=data,digest=digest(data)))
    return read_proof(key)


def progress_rows():
    for key in schools():
        if not (DEST/(key+".json")).exists():
            continue
        pack=read_proof(key)
        for row in fetch(key)["rows"][1:]:
            data=pack["assessments"][row["scenario_id"]]
            base,expanded=data["original"],data["room_limit"]
            require(digest(row)==data["source_row_hash"] and row["evidence_type"]=="synthetic" and
                    row["pass_95"] is None,"Mismatched source")
            yield dict(row,run_id=ID,artifact_path="university/trials/evidence/"+ID+"/"+key+".json",
                       status="posthoc_bound",blocker="synthetic_diagnostic_not_new_solution",
                       coverage=dict(reference=SOURCE,original=row["run_id"],new_K=data["observed_new_K"],
                       new_N=base["new_N"],K_upper=base["K_upper"],new_upper=base["new_upper"],
                       entrant_limit_attained=data["sharp_new"],extra_lower_bound=base["increases"]["value"],
                       outside_existing_rooms_floor=expanded["increases"]["value"],
                       whole_impossible=base["whole_impossible"],entrant_impossible=base["entrant_impossible"],
                       measured_runtime_of="referenced recovery"))


def report(dest):
    ids=["学校","事件"]
    units=[ids+["N","K","K 上界","达到上界","完整目标","新增 N","新增 K","新增上界","新增达到上界","新增目标",
              "原完整者","已达原联合条件","另加新增达标","完整人数上界不足","新增上界不足","至少增加组件席位",
              "取消班额限制后上界","物理空间新增上界","仅放出余座仍需补席","只放出余座仍不可能","输入哈希"]]
    classes=[ids+["条件","课程池","组件","原完整者占用","新增需求","全部需求","乐观容量","已授权班次",
                  "两项门槛最少占用","组件缺口","计入新增人群证明","计入组件增量证明"]]
    counts={name:Counter() for name in EVENTS}
    for key in schools():
        source=read_proof(key)
        for name,case in source["assessments"].items():
            base,relax=case["original"],case["room_limit"]
            label=[key,name]
            units.append(label+[base["N"],case["observed_K"],base["K_upper"],case["sharp_K"],base["goal"],
                base["new_N"],case["observed_new_K"],base["new_upper"],case["sharp_new"],base["new_goal"],
                base["protected"],case["combined"],case["entry_gate"],base["whole_impossible"],
                base["entrant_impossible"],base["increases"]["value"],relax["K_upper"],relax["new_upper"],
                relax["increases"]["value"],not relax["possible_not_proved"],case["input_hash"]])
            for lab,data in (("原预算",base),("同教室物理上限",relax)):
                for i,r in enumerate(data["units"]):
                    classes.append(label+[lab," | ".join(r["courses"]),r["component"],r["prior"],r["entrants"],
                        r["people"],r["authorized_max"],str(r["by_section"]),r["with_protection_required"],
                        r["extra"],i in data["unserved_new"]["taken"],i in data["increases"]["taken"]])
            counts[name].update(n=1,entrants=base["new_N"],served=case["observed_new_K"],upper=base["new_upper"],
                full=case["sharp_K"],new=case["sharp_new"],cannot=base["entrant_impossible"],
                actual=case["entry_gate"],room=not relax["possible_not_proved"])
    totals=[["档位","案例","新增人次","获配人次","各例新增上界的和","K 达上界例","新增达上界例","新增上界不足",
             "达到联合与新增条件","只放余座仍不可能"]]
    for label,c in counts.items():
        totals.append([label,*[c[k] for k in ("n","entrants","served","upper","full","new","cannot","actual","room")]])
    notes=[["增长事件 · 后验上界","说明"],["范围","对原预置试验逐人复验后的诊断，保留所有失败，不是另一轮求解。"],
           ["目标","固定全部既有完整者和所有新进申请人。联合条件外另验新增 95%，每起事件分别计算。"],
           ["人数","只有相互不重叠的人群缺额可相加。另按开班冲突与时段可行课包计算上界。"],
           ["组件","同一学生可以同时需要讲课、实验和必选选修。对不同物理班集合的席位缺额才能累计。"],
           ["额外预算","增量为固定班次菜单下的必要条件。空出的椅子不等于许可名额。放出余座仅作乐观上界。"],
           ["核验","上界等于已验证分配表示在这些条件下已达到该人数上限。否则不能断言最优或可以补齐。"]]
    export_book(dest,{"说明":notes,"分档":totals,"逐校上界":units,"组件证据":classes})
    print(totals)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation",choices=["release","verify","report"])
    cli.add_argument("--out",type=Path,default=Path("output/research/intake-bounds.xlsx"))
    args=cli.parse_args()
    if args.operation=="report":
        report(args.out)
    else:
        for key in schools():
            obj=save_proof(key) if args.operation=="release" else read_proof(key)
            if args.operation=="verify":
                require(obj==derive(key),"Reconstruction mismatch")
            print(key,[(r["observed_new_K"],r["original"]["new_upper"]) for r in obj["assessments"].values()],flush=True)
