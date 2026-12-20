"""Prospectively specified component-seat sensitivity test on frozen synthetic demand."""
from __future__ import annotations
import argparse
from collections import Counter
from copy import deepcopy
from pathlib import Path

from .archive import require, SHOCK_FIELDS
from .intake import (context, read_proof, ID as SOURCE, rebind, schools, EVENTS,
                     assess as assess_source, derive as derive_proof)
from .run import save_once
from ..campus.disrupt import impact
from ..campus.metrics import measure,comparison
from ..campus.protocol import at_least, digest, freeze
from ..campus.recovery import repair, changes, _limits
from ..campus.runner import environment,read
from ..campus.witness import compact, replay, line
from ..reports import export_book

ROOT=Path(__file__).parent
DESIGN=read(ROOT/"expansion.json")
ID=DESIGN["id"]
DEST=ROOT/"evidence"/ID
ARMS=tuple(DESIGN["conditions"])
assert DESIGN["source"]==SOURCE and ARMS==("release","floor","one_short")


def permissions(proof):
    """Translate the independently proved deficits into per-component allowances."""
    by={}
    for r in proof["units"]:
        if not r["extra"]:
            continue
        require(not (by.keys() & r["by_section"].keys()),"Overlapping component pools")
        by.update(dict.fromkeys(r["by_section"],r["extra"]))
    lower=proof["increases"]["value"]
    require(lower==sum(r["extra"] for r in proof["units"]),"Requires disjoint deficits")
    return by,lower


def authorize(doc,proof,arm):
    by,lower=permissions(proof)
    require(arm in ARMS and (arm!="one_short" or lower>0) and "seat_expansion" not in doc,
            "Invalid control or original budget")
    d=deepcopy(doc)
    d["seat_expansion"]=dict(source=ID,budget=lower-int(arm=="one_short"))
    rooms={r["id"]:r for r in d["rooms"]}
    require(by.keys()<={s["id"] for s in d["sections"]},"Unknown physical section")
    for s in d["sections"]:
        for opt in list(s["options"]):
            require("increase_from" not in opt,"Already expanded")
            for n in range(1,by.get(s["id"],0)+1):
                room=rooms[opt["room"]]
                cap=opt["capacity"]+n
                if cap>room["capacity"]:
                    if arm=="release":
                        break
                    room["capacity"]=cap
                s["options"].append(dict(opt,id=f"{opt['id']}-plus-{n}",capacity=cap,increase_from=opt["id"]))
    return d


def verify_grant(original,granted,base,arm):
    """Check all unchanged fields and every authorized alternative from raw dictionaries."""
    partial=deepcopy(granted)
    grant=partial.pop("seat_expansion")
    lower=base["increases"]["value"]
    require(grant==dict(source=ID,budget=lower-(arm=="one_short")) and grant["budget"]>=0,
            "Wrong aggregate allowance")
    rooms={r["id"]:r["capacity"] for r in original["rooms"]}
    proposed=rooms.copy()
    sources={s["id"]:s for s in original["sections"]}
    for s in partial["sections"]:
        old=sources[s["id"]]["options"]
        plus=[r["extra"] for r in base["units"] if r["extra"] and s["id"] in r["by_section"]]
        require(len(plus)<=1,"Not independent deficits")
        ceiling=plus[0] if plus else 0
        alternatives=s["options"][len(old):]
        s["options"]=s["options"][:len(old)]
        for o in old:
            location=o["room"]
            cap=o["capacity"]
            require(cap<=rooms[location],"Old classroom was already insufficient")
            max_add=min(ceiling,rooms[location]-cap) if arm=="release" else ceiling
            proposed[location]=max(proposed[location],cap+max_add)
            children=[x for x in alternatives if x.get("increase_from")==o["id"]]
            require(sorted(x["capacity"]-cap for x in children)==list(range(1,max_add+1)) and
                    all(x==dict(o,id=x["id"],increase_from=o["id"],capacity=x["capacity"]) for x in children),
                    "Incorrect authorization ladder")
        require(all(x.get("increase_from") in {o["id"] for o in old} for x in alternatives),
                "Unauthorized new placement")
    for r in partial["rooms"]:
        require(r["capacity"]==proposed[r["id"]],"Unauthorized facility change")
        r["capacity"]=rooms[r["id"]]
    require(partial==original,"An unrelated resource or person changed")
    return {rid:proposed[rid]-n for rid,n in rooms.items() if proposed[rid]!=n}


def spending(original,live,plan,a):
    room={r["id"]:r["capacity"] for r in original["rooms"]}
    prior={(s["id"],o["id"]):o["capacity"] for s in original["sections"] for o in s["options"]}
    actual={(s["id"],o["id"]):o for s in live["sections"] for o in s["options"]}
    charges={}
    facility={}
    occupied={}
    for sid,opt in plan["open"].items():
        x=actual[sid,opt]
        loc=x["room"]
        capacity=x["capacity"]
        delta=capacity-prior[sid,x.get("increase_from",opt)]
        z=a["occupancy"][sid]
        require(z["capacity"]==capacity and z["assigned"]+z["external"]<=capacity,"Capacity was not shared")
        if delta:
            charges[sid]=delta
        if capacity>room[loc]:
            # Different sessions can reuse the same physical enlargement.
            facility[loc]=max(facility.get(loc,0),capacity-room[loc])
        taken=z["assigned"]+z["external"]
        if taken>room[loc]:
            occupied[loc]=max(occupied.get(loc,0),taken-room[loc])
    require(charges==a["seat_expansion"]["by_section"] and sum(charges.values())==a["seat_expansion"]["activated"]
            and sum(charges.values())<=live["seat_expansion"]["budget"],"Disputed activations")
    return dict(activated=sum(charges.values()),by_section=charges,needed_rooms=facility,
                occupied_room_increments=occupied,additional_places=sum(facility.values()))


def registration(key):
    packet,d,m,p,protected,events=context(key)
    proof=read_proof(key)
    fixed=dict(design=digest(DESIGN),reference=packet["digest"],bounds=digest(proof),
               term=d["term"],school_id=key,protected=digest(sorted(protected)),
               approved_schedule=digest(p),phase=m["variant"])
    return fixed,d,m,p,protected,events,proof["assessments"],packet


def cases(d,m,p,protected,events,proofs):
    for name in EVENTS:
        proof=proofs[name]
        original_event=rebind(events[name],p)
        reference=impact(d,p,original_event)
        require(digest(reference["changed"])==proof["input_hash"] and not reference["affected"]
                and reference["intact"]==protected and "history" not in reference["changed"],
                "Original event has changed")
        seen={}
        for arm in ARMS:
            if arm=="one_short" and not proof["original"]["increases"]["value"]:
                continue
            granted=authorize(d,proof["original"],arm)
            expanded=verify_grant(d,granted,proof["original"],arm)
            plan=dict(p,input_hash=digest(granted))
            event=dict(original_event,input_hash=digest(granted),original_hash=digest(plan))
            x=impact(granted,plan,event)
            live=x["changed"]
            require(x["before"]["valid"] and not x["before"]["seat_expansion"]["activated"] and
                    all(x[k]==reference[k] for k in SHOCK_FIELDS) and
                    x["before"]["outcomes"]==reference["before"]["outcomes"] and
                    live["students"]==reference["changed"]["students"],"Applicants or baseline drifted")
            f=freeze(live,variant=m["variant"])
            require(f["N"]==proof["original"]["N"] and f["evidence_type"]=="synthetic","Wrong denominator")
            seal=dict(event=digest(event),baseline=digest(plan),input=digest(granted),room_ceiling=expanded,
                      manifest_hash=digest(f),impact_hash=digest({k:sorted(x[k]) for k in SHOCK_FIELDS}),
                      source_hash=proof["input_hash"],repeat_of=seen.get(f["input_hash"]))
            seen.setdefault(f["input_hash"],arm)
            yield name,arm,granted,plan,event,x,f,seal


def run(key,root):
    fixed,d,m,p,protected,events,proofs,packet=registration(key)
    env=environment()
    require(env["commit"] and env["dirty"] is False,"Use a clean code revision")
    dest=Path(root)/key
    save_once(dest/"registration.json",dict(fixed=fixed,environment=env))
    for name,arm,new,before,event,x,f,seal in cases(d,m,p,protected,events,proofs):
        leaf=dest/name/arm
        save_once(leaf/"registration.json",seal)
        target=leaf/"result.json"
        if target.exists():
            continue
        if seal["repeat_of"]:
            save_once(target,dict(shared_input=seal["repeat_of"]))
            print(key,name,arm,"same as",seal["repeat_of"],flush=True)
            continue
        answer=repair(new,before,event,strategies=["global"],variant=m["variant"],service_first=True,
                      retain=True,entry_guard=True,match_before=True)
        b=answer["methods"]["global"]
        change=b["change"]
        require(f==answer["manifest"] and digest(answer["impact"])==seal["impact_hash"],"Freeze mismatch")
        save_once(target,dict(record=compact(b),elapsed=change["recovery_s"],detection=answer["detection_s"],
                              change_hash=digest(change)))
        print(key,name,arm,b["summary"]["K"],change.get("new_K"),change["new_N"],
              change["combined_threshold"],change["changed_sections"],b["solver"]["status"],flush=True)


def collect(key,root):
    dest=Path(root)/key
    data=dict(registration=read(dest/"registration.json"),runs={})
    for name in EVENTS:
        group={}
        for arm in ARMS:
            leaf=dest/name/arm
            if leaf.exists() or arm!="one_short":
                group[arm]=dict(seal=read(leaf/"registration.json"),measurement=read(leaf/"result.json"))
        data["runs"][name]=group
    return data


def assess(key,data,*,check_proofs=True):
    fixed,d,m,p,protected,events,proofs,packet=registration(key)
    meta=data["registration"]
    require(meta["fixed"]==fixed and meta["environment"]["commit"] and meta["environment"]["dirty"] is False,
            "Different source, code status or membership")
    expected={name:{arm for arm in ARMS if arm!="one_short" or z["original"]["increases"]["value"]}
              for name,z in proofs.items()}
    require({name:set(rows) for name,rows in data["runs"].items()}==expected,"Missing treatment")
    if check_proofs:
        require(derive_proof(key)==read_proof(key),"Original bounds or registrations changed")
    baseline=dict(zip(EVENTS,list(assess_source(key,packet["study"]))[1:],strict=True))
    path=f"university/trials/evidence/{ID}/{key}.json"
    for name,arm,granted,plan,event,x,f,seal in cases(d,m,p,protected,events,proofs):
        datum=data["runs"][name][arm]
        require(seal==datum["seal"],"Altered treatment conditions")
        result=datum["measurement"]
        if seal["repeat_of"]:
            require(result==dict(shared_input=seal["repeat_of"]),"Duplicate counted as new attempt")
            result=data["runs"][name][seal["repeat_of"]]["measurement"]
        evidence=proofs[name]
        base=evidence["original"]
        oldrow,reference=baseline[name]
        require(evidence["source_row_hash"]==digest(oldrow) and reference["audit"]["valid"],"Source disagrees")
        w=result["record"]
        limits=_limits(event)
        cap=round(100*limits["max_changed_share"])*len(plan["open"])//100
        live=x["changed"]
        raw=w["log"]
        require(raw.get("package_matching") and raw.get("retain_incumbents") and
            raw["entrant_target"]==base["new_N"] and raw["change_ceiling"]==cap and raw["mode"]=="coverage"
            and raw["memory_mib"]==f["limits"]["memory_mib"] and raw["workers"]==f["limits"]["workers"] and
            0<raw["seconds"]<=limits["recovery_seconds"] and result["detection"]>=0 and w["audit_s"]>=0 and
            result["elapsed"]+1e-5>=result["detection"]+raw["runtime_s"]+w["audit_s"],"Wrong limit or timing")
        new,a=replay(live,f,w,affected=x["affected"])
        after=dict(audit=a,summary=w["summary"],solver={**raw,"plan":new})
        delta=changes(x,event,after,measure(granted,x["before"]),limits,result["elapsed"])
        require(digest(delta)==result["change_hash"] and delta["new_N"]==base["new_N"] and
            delta["overall_N"]==base["N"] and not delta["affected"],"Impact or denominator disagrees")
        lower=base["increases"]["value"]
        # One changed physical registration per previously deficient independent component
        # is necessary. Existing classrooms can absorb part, not necessarily all, of the gap.
        edit_floor=sum(r["extra"]>0 for r in base["units"])
        c=dict(condition=arm,reference=SOURCE,repeat_of=seal["repeat_of"],original_K=evidence["observed_K"],
               original_new_K=evidence["observed_new_K"],original_joint_plus_entry=evidence["entry_gate"],
               original_combined=evidence["combined"],original_preferred=reference["audit"]["first_choices"],
               budget=live["seat_expansion"]["budget"],lower=lower,room_ceiling=seal["room_ceiling"],
               edit_limit=cap,edit_floor=edit_floor,entry_threshold=None,joint_plus_entry=False,
               room_only_excluded=not evidence["room_limit"]["possible_not_proved"],original_protected=len(protected))
        c.update({k:delta.get(k) for k in ("incumbent_N","incumbent_K","new_K","new_N","recovery_s",
                    "combined_threshold","within_deadline","within_change_limit","previously_unaffected_students_changed",
                    "previously_unaffected_instructors_changed")})
        pairing=loads=None
        if a and a["valid"]:
            spend=spending(d,live,new,a)
            require(not delta["newly_unserved"] and all(a["outcomes"][uid]["complete"] for uid in protected) and
                    all(n<=seal["room_ceiling"].get(loc,0) for loc,n in spend["needed_rooms"].items()),
                    "Lost prior service or unauthorized room")
            require(arm!="release" or not spend["needed_rooms"],"Unexpected extra room capacity")
            c.update(spend)
            entry=at_least(delta["new_K"],delta["new_N"])
            numeric=at_least(a["K"],a["N"]) and entry
            if numeric:
                require(spend["activated"]>=lower and delta["changed_sections"]>=edit_floor and
                        arm!="one_short" and (arm!="release" or not c["room_only_excluded"]),
                        "Counterexample to published bound")
            loads=measure(live,a)
            old=reference["audit"]
            pairing=comparison(old,a,measure(live,old),loads)
            c.update(entry_threshold=entry,overall_and_entry=numeric,
                     joint_plus_entry=bool(delta["combined_threshold"] and entry),
                     group_hash=digest(a["groups"]),first_choices=a["first_choices"],
                     preferred_delta=a["first_choices"]-old["first_choices"],paired_hash=digest(pairing),
                     lost_from_other_arm=len(pairing["lost"]),required_losses=len(pairing["mandatory_losses"]),
                     both_primary_improved=pairing["both_primary_improved"])
            if c["joint_plus_entry"]:
                require(spend["activated"]==lower and cap>=edit_floor,"Missing lower-bound witness")
        r=line(live,w,ID+"-"+arm,path,loads=loads,changes=delta,extra=c)
        if not c["joint_plus_entry"]:
            if r["status"]=="observed_only":
                r["status"]="diagnostic_gap"
            if arm=="one_short":
                r["blocker"]="below_proved_seat_bound"
            elif arm=="release" and c["room_only_excluded"]:
                r["blocker"]="existing_classrooms_insufficient"
            elif cap<edit_floor:
                r["blocker"]="component_changes_exceed_limit"
            elif not a or not a["valid"]:
                r["blocker"]="no_valid_plan"
            elif not c["within_deadline"]:
                r["blocker"]="time_or_memory"
            elif not c["within_change_limit"]:
                r["blocker"]="edit_limit"
            else:
                r["blocker"]="service_or_entry_gap"
        if seal["repeat_of"]:
            r["status"]="shared_input"
        yield r,dict(change=delta,paired=pairing,audit=a)


def fetch(key):
    obj=read(DEST/(key+".json"))
    require(obj["digest"]==digest([obj["data"],obj["rows"]]) and
            all(z["school_id"]==key and z["evidence_type"]=="synthetic" and z["pass_95"] is None
                for z in obj["rows"]),"Damaged experimental journal")
    return obj


def verify(key,out=None,*,check_proofs=True):
    data=collect(key,out) if out else fetch(key)["data"]
    details=list(assess(key,data,check_proofs=check_proofs))
    rows=[r for r,v in details]
    if out:
        save_once(DEST/(key+".json"),dict(data=data,rows=rows,digest=digest([data,rows])))
    else:
        require(rows==fetch(key)["rows"],"Ledger differs after replay")
    return details


def progress_rows():
    for key in schools():
        if (DEST/(key+".json")).exists():
            yield from fetch(key)["rows"]


def report(dest):
    lead=["学校","事件","假设"]
    units=[lead+["复用条件","原 N+新增","原方案 K","新 K","原新增获配","新增获配","新增 N","原在读完整",
                "原在读 N","原联合加验","现联合","新增过线","现联合加验","硬违规","改班下界","改班上限","实际改班",
                "组件席位下界","总预算","已用组件名额","按启用班额需扩容","所需教室","原本完整者失配",
                "其余学生受波及","其余教师受波及","修复秒","求解状态","原因","输入哈希"]]
    alloc=[lead+["对象","标识","增量"]]
    groups=[lead+["维度","分组","N","K","过线","缺口"]]
    loads=[lead+["首选人次变化","与原修复表相比失配","必修数下降","共同学生","学生峰值升","学生峰值降",
                 "学生原 P95","学生新 P95","共同教师","教师峰值升","教师峰值降","教师原 P95","教师新 P95",
                 "双方主指标改善"]]
    staff=[lead+["教师","分钟变化","峰值变化","不受欢迎时段变化","偏好损失","原受影响","冲突"]]
    tally={(name,arm):Counter() for name in EVENTS for arm in ARMS}
    for key in schools():
        for r,info in verify(key,check_proofs=False):
            c=r["coverage"]
            head=[key,r["scenario_id"],c["condition"]]
            take=lambda *fields:[c.get(k) for k in fields]
            units.append(head+[c["repeat_of"],r["N"],c["original_K"],r["K"],
                *take("original_new_K","new_K","new_N","incumbent_K","incumbent_N","original_joint_plus_entry",
                      "combined_threshold","entry_threshold","joint_plus_entry"),r["hard_violations"],
                *take("edit_floor","edit_limit","changed_sections","lower","budget","activated","additional_places"),
                str(c.get("needed_rooms",{})),r["newly_unserved"],*take("previously_unaffected_students_changed",
                      "previously_unaffected_instructors_changed","recovery_s","solver"),
                r["blocker"] if not c["joint_plus_entry"] else None,c["input_hash"]])
            t=tally[tuple(head[1:])]
            t.update(units=1,shared=bool(c["repeat_of"]),original=c["original_joint_plus_entry"],
                     entry=c["entry_threshold"] is True,met=c["joint_plus_entry"],joint=c["combined_threshold"],
                     smaller_budget=c["budget"]<c["lower"],edits=c["edit_limit"]<c["edit_floor"])
            if not info["paired"]:
                continue
            t.update(valid=1,goal=c["overall_and_entry"],people=c["new_K"],entrants=c["new_N"],
                     used=c["activated"],extra=c["additional_places"],old_loss=r["newly_unserved"],
                     original_people=c["original_new_K"],worse=c["new_K"]<c["original_new_K"],
                     reduced=c["required_losses"],preferred=c["preferred_delta"])
            for k in ("by_section","room_ceiling","needed_rooms","occupied_room_increments"):
                alloc.extend(head+[k,oid,delta] for oid,delta in c[k].items())
            for z in info["audit"]["groups"]:
                groups.append(head+[z["axis"]," · ".join(z["labels"]),z["N"],z["K"],z["threshold_met"],
                                    str(z["reasons"])])
            cols=head+take("preferred_delta","lost_from_other_arm","required_losses")
            for role in ("student","instructor"):
                p=info["paired"][role]
                s=p["paired"]["peak"]
                cols.extend([p["common"],s["worse"],s["improved"],s["before"]["p95"],s["after"]["p95"]])
            loads.append(cols+[c["both_primary_improved"]])
            for tid,e in info["change"]["instructor_effects"].items():
                staff.append(head+[tid,*[e[k] for k in ("minutes","peak","unpopular","preference_loss",
                                                         "previously_affected","conflicts")]])
        print(key,flush=True)
    totals=[["事件","假设","对照数","复用数","已核有效","原联合加验","现联合","现新增","现两项人数","现联合加验",
             "改班下界超限","总授权不足","原新增获配","新新增获配","新增人次","获配新人减少例","已用组件席",
             "按启用班额需扩容","既有完整者失配","必修数下降","首选变化"]]
    fields=("units shared valid original joint entry goal met edits smaller_budget original_people people entrants "
            "worse used extra old_loss reduced preferred").split()
    totals.extend([*keys,*[z[k] for k in fields]] for keys,z in tally.items())
    notes=[["新增申请与授权席位","口径"],["证据","同一批合成需求和初始表，不含真实校级验收。"],
           ["原方案","readiness-v1 同一事件的恢复表。新增学生已在两表分母内。负荷只比较共同完整者和共同执教者。"],
           ["release","仅增加已有房间内的授权名额。floor 还允许提高房间可容人数。one_short 少一个组件席位。"],
           ["重复","同事件完整资源输入完全相同就共用一个解，未独立再跑。下界为零时不设减一对照。"],
           ["联合加验","原有硬约束、恢复、整体人数、限时与改动门槛都达到，且至少 95% 新增者完整获配。"],
           ["by_section","各班实际激活的额外组件名额。讲课和实验分别计费。"],
           ["room_ceiling","允许的最大教室增量。needed_rooms 按启用班额逐室取最大，occupied_room_increments 按实际占用取最大。"],
           ["局限","只有通过全部目标时下界才有充分证据，最小性仅限固定班次集合下的组件名额。复用数不算第二次实验。"]]
    export_book(dest,{"说明":notes,"分档":totals,"逐校记录":units,"班次与房间":alloc,
                      "专业年级":groups,"配对与退化":loads,"教师变化":staff})
    print(totals)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation",choices=["run","release","verify","report"])
    cli.add_argument("--out",type=Path)
    cli.add_argument("--parts",type=int,default=1)
    cli.add_argument("--partition",type=int,default=0)
    args=cli.parse_args()
    if args.operation=="report":
        report(args.out or Path("output/research/intake-resources.xlsx"))
    else:
        if not 0<=args.partition<args.parts or args.operation!="verify" and not args.out:
            cli.error("Use a new folder and a valid partition")
        for i,key in enumerate(schools()):
            if i%args.parts!=args.partition:
                continue
            if args.operation=="run":
                run(key,args.out)
            else:
                details=verify(key,args.out if args.operation=="release" else None)
                print(key,[z["coverage"]["joint_plus_entry"] for z,_ in details],flush=True)
