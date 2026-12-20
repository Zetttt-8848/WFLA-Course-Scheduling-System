"""Post-hoc comfort measurements on audited timetables, independent of solver costs."""
from __future__ import annotations
from collections import Counter, defaultdict
from datetime import date
from statistics import fmean, median
from .protocol import SPEC, cohort, digest
from .schema import Invalid

SETTINGS=SPEC["comfort"]
METRICS=("peak","adjacent_high","longest_run","high_same_day","missed_meals","long_gaps",
         "gap_minutes","fragmented_gaps","early","late","travel_minutes","building_changes",
         "campus_changes","days","class_minutes","prep_variety","prep_window_min",
         "preference_rate","unpopular","async_minutes","homework_minutes","prep_minutes","grading_minutes")
LARGER_BETTER={"prep_window_min","preference_rate"}


def distribution(values):
    a=sorted(v for v in values if v is not None)
    return dict(n=len(a),mean=fmean(a) if a else None,median=median(a) if a else None,
                p90=a[(90*len(a)-1)//100] if a else None,p95=a[(95*len(a)-1)//100] if a else None,
                min=a[0] if a else None,max=a[-1] if a else None,total=sum(a) if a else None)


def _gaps(windows,busy):
    """Number of consecutive free minutes per intersection of the supplied windows."""
    for start,end in windows:
        x=start
        for a,b in sorted(busy):
            if b<=x or a>=end:
                continue
            if x<a:
                yield a-x
            x=max(x,b)
        if x<end:
            yield end-x


def _times(rows,day):
    weekday="MTWRFSU"[date.fromisoformat(day).weekday()]
    for x in rows:
        if "date" in x:
            if x["date"]!=day:
                continue
        elif not (weekday in x["days"] and x.get("first","")<=day<=x.get("last","~")
                  and day not in x.get("omit",[])):
            continue
        yield tuple(int(x[key][:2])*60+int(x[key][3:]) for key in ("start","end"))


def _day(events,day,p,sections,campus,travel,teacher):
    c=SETTINGS
    high=c["intensity_threshold"]
    rest=c["adjacent_gap_minutes"]
    events=sorted(events)
    row=Counter()
    row["sessions"]=len(events)
    occupied=[]
    running=0
    previous=None
    weekday="MTWRFSU"[date.fromisoformat(day).weekday()]
    avoid=p.get("preferences",{}).get("avoid_days",[])
    topics=set()
    for actual_day,a,b,site,key,effort in events:
        length=b-a
        occupied.append((a,b))
        topics.add(sections[key].get("prep_key",sections[key]["course"]))
        row["class_minutes"]+=length
        row["intensity_minutes"]+=length*effort
        row["high"]+=effort>=high
        row["early"]+=a<c["early"]
        row["late"]+=b>c["late"]
        row["unpopular"]+=a<c["early"] or b>c["late"] or weekday in avoid
        row["violated_preferences"]+=weekday in avoid
        if previous:
            gap=a-previous[2]
            origin=previous[3]
            move=0 if origin==site else travel[origin][site]
            row["travel_minutes"]+=move
            row["building_changes"]+=origin!=site
            row["campus_changes"]+=campus[site]!=campus[origin]
            if move:
                occupied.append((previous[2],previous[2]+move))
            free=gap-move
            row["gap_minutes"]+=free
            row["long_gaps"]+=free>c["long_gap"]
            row["fragmented_gaps"]+=0<free<30
            if free<=rest:
                row["adjacent_high"]+=min(effort,previous[5])>=high
            else:
                running=0
        running+=length
        row["longest_run"]=max(row["longest_run"],running)
        previous=(actual_day,a,b,site,key,effort)
    row["high_same_day"]=max(0,row["high"]-1)
    meal_start,meal_end,meal_length=c["meal"]
    row["meal_window"]=max(_gaps([(meal_start,meal_end)],occupied),default=0)
    row["missed_meals"]=int(row["meal_window"]<meal_length)
    details={k:row[k] for k in ("sessions","class_minutes","intensity_minutes","longest_run",
             "high","high_same_day","adjacent_high","meal_window","missed_meals","long_gaps",
             "gap_minutes","fragmented_gaps","early","late","travel_minutes","building_changes",
             "campus_changes","unpopular","violated_preferences")}
    details["sections"]=[e[4] for e in events]
    if teacher:
        unavailable=list(_times(p.get("unavailable",()),day))
        details["prep_variety"]=len(topics)
        details["prep_window"]=(max(_gaps(list(_times(p["available"],day)),occupied+unavailable),default=0)
                                if "available" in p else None)
    return details


def _measure(p,sids,a,sections,campus,travel,teacher,details):
    schedule=defaultdict(list)
    work=defaultdict(Counter)
    keys=("prep_minutes","grading_minutes") if teacher else ("homework_minutes",)
    totals=Counter()
    for sid in sids:
        s=sections[sid]
        totals["async_minutes"]+=s.get("async_minutes",0) if s.get("status")=="async" else 0
        for x in a["events"][sid]:
            schedule[x[0]].append(x)
        for w in s.get("dated_work",[]):
            for key in keys:
                if key in w:
                    work[w["date"]][key]+=w[key]
    by_day={}
    for d,events in sorted(schedule.items()):
        entry=_day(events,d,p,sections,campus,travel,teacher)
        by_day[d]=entry
        totals.update({k:v for k,v in entry.items() if type(v) is int})
    result={k:totals[k] for k in METRICS}
    result["peak"]=max((v["intensity_minutes"] for v in by_day.values()),default=0)
    result["days"]=len(by_day)
    result["longest_run"]=max((v["longest_run"] for v in by_day.values()),default=0)
    result["meetings"]=totals["sessions"]
    result["preference_rate"]=(1-totals["violated_preferences"]/totals["sessions"]
                              if totals["sessions"] and p.get("preferences",{}).get("avoid_days") else None)
    result["pace"]=p.get("preferences",{}).get("pace")
    result["prep_variety"]=(len({sections[s].get("prep_key",sections[s]["course"]) for s in sids})
                            if teacher else None)
    result["prep_window_min"]=min((v["prep_window"] for v in by_day.values()
                                   if v.get("prep_window") is not None),default=None)
    for key in ("homework_minutes","prep_minutes","grading_minutes"):
        result[key]=(sum(sections[s][key] for s in sids) if sids and key in keys
                     and all(key in sections[s] for s in sids) else None)
    if details:
        result["daily"]=by_day
        # Only dated, source-backed work is attached to a day. Term totals are separate.
        result["dated_work"]={k:dict(v) for k,v in work.items()}
    return result


def summarize(personal):
    return {k:distribution(v[k] for v in personal.values()) for k in METRICS}


def measure(doc,review,*,daily=False):
    if not review or not review["valid"]:
        raise Invalid("Comfort is not scored on invalid plans")
    people=cohort(doc)[0]
    sections={s["id"]:s for s in doc["sections"]}
    campus={r["building"]:r["campus"] for r in doc["rooms"]}
    data={}
    for role,records in (("student",people),("instructor",{t["id"]:t for t in doc["teachers"]})):
        cache={}
        rows={}
        teacher=role=="instructor"
        for uid,p in records.items():
            ids=tuple(review["taught"][uid] if teacher else review["outcomes"][uid]["sections"])
            key=ids,digest([p.get("preferences"),p.get("available"),p.get("unavailable")])
            if key not in cache:
                cache[key]=_measure(p,ids,review,sections,campus,doc["travel"],teacher,daily)
            rows[uid]=cache[key]
        active={uid:v for uid,v in rows.items() if (review["taught"][uid] if teacher else
                review["outcomes"][uid]["complete"])}
        data[role]=dict(people=rows,all=summarize(rows),active=summarize(active),
                        active_ids=sorted(active))
    groups=defaultdict(list)
    for uid,p in people.items():
        for m in p.get("majors") or ["(unknown)"]:
            for label in (("major",m),("major_year",m,str(p.get("year") or "(unknown)"))):
                groups[label].append(uid)
    def grouped(key,ids):
        complete=[u for u in ids if review["outcomes"][u]["complete"]]
        return dict(axis=key[0],labels=list(key[1:]),N=len(ids),K=len(complete),
                    peak=distribution(data["student"]["people"][u]["peak"] for u in complete))
    data["groups"]=[grouped(key,uids) for key,uids in sorted(groups.items())]
    data["intensity_sources"]=dict(Counter(sections[s]["intensity_source"] for s in review["events"]))
    return data


def paired(left,right,ids,key):
    both=[u for u in ids if left[u][key] is not None and right[u][key] is not None]
    changes={uid:right[uid][key]-left[uid][key] for uid in both}
    sign=-1 if key in LARGER_BETTER else 1
    ambiguous=key in ("days","class_minutes","async_minutes","prep_variety","prep_minutes",
                       "grading_minutes","homework_minutes")
    return dict(before=distribution(left[u][key] for u in both),
                after=distribution(right[u][key] for u in both),
                difference=distribution(changes.values()),
                higher=sum(v>0 for v in changes.values()),lower=sum(v<0 for v in changes.values()),
                worse=None if ambiguous else sum(v*sign>0 for v in changes.values()),
                improved=None if ambiguous else sum(v*sign<0 for v in changes.values()))


def comparison(a,b,before,after):
    """No credit for dropping a student to reduce p95. Includes the entire instructor roster."""
    if not a["valid"] or not b["valid"] or set(a["outcomes"])!=set(b["outcomes"]):
        raise Invalid("Comparison requires two valid plans and identical rosters")
    lost=sorted(uid for uid,old in a["outcomes"].items()
                if old["complete"] and not b["outcomes"][uid]["complete"])
    reduced_mandatory=sorted(uid for uid,old in a["outcomes"].items()
                            if old["required_met"]>b["outcomes"][uid]["required_met"])
    out=dict(lost=lost,mandatory_losses=reduced_mandatory,K_before=a["K"],K_after=b["K"])
    strict=[]
    guard=[]
    for role in ("student","instructor"):
        x,y=before[role],after[role]
        if x["people"].keys()!=y["people"].keys():
            raise Invalid("Different resources in load comparison")
        common=sorted(set(x["active_ids"]) & set(y["active_ids"]))
        measures={k:paired(x["people"],y["people"],common,k) for k in METRICS}
        delta={u:{k:y["people"][u][k]-x["people"][u][k] for k in ("peak","adjacent_high","longest_run",
                        "days","travel_minutes","class_minutes","unpopular")} for u in common}
        out[role]=dict(common=len(common),paired=measures,deltas=delta,
                       all_before=x["all"],all_after=y["all"])
        # Compare both the stable cohort and the full population. No cross-side offset.
        peak=measures["peak"]
        strict.append(bool(common and peak["after"]["p95"]<peak["before"]["p95"]
                           and y["all"]["peak"]["p95"]<x["all"]["peak"]["p95"]))
        guard.append(bool(common and peak["after"]["max"]<=peak["before"]["max"]
                          and y["all"]["peak"]["max"]<=x["all"]["peak"]["max"]
                          and measures["adjacent_high"]["difference"]["total"]<=0
                          and y["all"]["adjacent_high"]["total"]<=x["all"]["adjacent_high"]["total"]))
    out["no_loss_guard"]=bool(not lost and not reduced_mandatory and b["K"]>=a["K"] and all(guard))
    out["both_primary_improved"]=out["no_loss_guard"] and all(strict)
    return out
