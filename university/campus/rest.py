"""Optional independent-person time budgets for the fixed-roster timetabler.

Each date carries a conditional successor graph. Two selected meetings are
consecutive if no selected meeting lies between them. A walk occupies the
first minutes after the earlier class. Calendar multipliers count actual dates,
never nominal weeks. The auditor evaluates the finished schedule separately.
"""
from collections import Counter,defaultdict
from datetime import date
from itertools import combinations

from .protocol import SPEC,digest
from .schema import Invalid

C=SPEC["comfort"]
CAPPED=("peak","adjacent_high","longest_run","long_gaps","fragmented_gaps","travel_minutes",
        "building_changes","campus_changes","missed_meals","early","late","unpopular",
        "high_same_day")
FLOORED=("preference_rate","prep_window_min")


def losses(before,after):
    """Report every person whose rest guarantee failed, also those outside the active sample."""
    for role in ("student","instructor"):
        a,b=(s[role]["people"] for s in (before,after))
        if a.keys()!=b.keys():
            raise Invalid("Different rosters")
        for uid,x in a.items():
            y=b[uid]
            for key in CAPPED:
                if y[key]>x[key]:
                    yield role,uid,key
            for key in FLOORED:
                if x[key] is not None and (y[key] is None or y[key]<x[key]):
                    yield role,uid,key
            if x["class_minutes"]!=y["class_minutes"] or x["meetings"]!=y["meetings"]:
                yield role,uid,"contact"
            pace=x["pace"]
            if ((pace=="compact" and x["days"]<y["days"]) or
                    (pace=="spread" and x["days"]>y["days"])):
                yield role,uid,"days"


def _windows(periods,when,weekday):
    for p in periods:
        if "date" in p:
            if p["date"]!=when:
                continue
        elif (weekday not in p["days"] or when in p.get("omit",()) or
              not p.get("first","")<=when<=p.get("last","~")):
            continue
        yield tuple(60*int(p[k][:2])+int(p[k][3:]) for k in ("start","end"))


def _space(model,busy,windows,length,excused):
    """At least one interval of the requested length, or an explicit exception.

    Some feasible start is either the left window edge or the end of an
    occupied interval. Retain only inclusion-minimal blocker sets.
    """
    if not length:
        return
    alternatives=set()
    for left,right in windows:
        for begin in {left,*(b for _,b,_ in busy if left<=b<=right-length)}:
            if right-begin<length:
                continue
            blocked={v for a,b,v in busy if a<begin+length and b>begin}
            if not blocked:
                return
            if None not in blocked:
                alternatives.add(frozenset(blocked))
    choices=[excused]
    for group in sorted(alternatives,key=lambda g:sorted(v.index for v in g)):
        if any(other<group for other in alternatives):
            continue
        if len(group)==1:
            choices.append(~next(iter(group)))
        else:
            chosen=model.new_bool_var("free interval")
            model.add_bool_and([~v for v in sorted(group,key=lambda x:x.index)]).only_enforce_if(chosen)
            choices.append(chosen)
    model.add_bool_or(choices)


def _neighbor(model,opened,left,right,middle,known):
    """Exact AND of both endpoints with the complement of the interior."""
    marker=(left,right,middle)
    if marker not in known:
        selected=[opened[left],opened[right],*(~opened[k] for k in middle)]
        z=model.new_bool_var("consecutive")
        model.add_bool_and(selected).only_enforce_if(z)
        model.add_bool_or([z,*(~v for v in selected)])
        known[marker]=z
    return known[marker]


def _date_type(rows,p,teacher,when):
    day="MTWRFSU"[date.fromisoformat(when).weekday()]
    avoided=day in p.get("preferences",{}).get("avoid_days",())
    avail=tuple(_windows(p["available"],when,day)) if teacher and "available" in p else ()
    away=tuple(_windows(p.get("unavailable",()),when,day)) if avail else ()
    return tuple(sorted(rows)),avoided,avail,away


def _limit(model,inst,opened,linked,campus,days,p,before,teacher):
    signature=Counter(_date_type(rows,p,teacher,day) for day,rows in days.items())
    charges=defaultdict(list)
    for (rows,avoided,available,away),mult in signature.items():
        inst.check_time()
        present=model.new_bool_var("on campus day")
        model.add_max_equality(present,[opened[k] for _,_,k,_,_ in rows])
        charges["days"].append(present*mult)
        possible=[]
        high=[]
        busy=[]
        for a,b,k,site,intensity in rows:
            x=opened[k]
            busy.append((a,b,x))
            possible.append((a,b,k,site,x))
            early=a<C["early"]
            late=b>C["late"]
            if early:
                charges["early"].append(x*mult)
            if late:
                charges["late"].append(x*mult)
            if early or late or avoided:
                charges["unpopular"].append(x*mult)
            if avoided:
                charges["avoid"].append(x*mult)
            if intensity>=C["intensity_threshold"]:
                high.append(x)
        if len(high)>1:
            cap=model.new_int_var(0,len(high),"same day high")
            model.add(cap>=sum(high)-1)
            charges["high_same_day"].append(cap*mult)
        chain=[model.new_int_var(0,before["longest_run"],"continuous minutes") for _ in rows]
        for i,(a,b,k,site,x) in enumerate(possible):
            model.add(chain[i]>=(b-a)*x)
        for i,j in combinations(range(len(rows)),2):
            a,b,k,site,_=possible[i]
            u,v,h,target,_=possible[j]
            if b>u or (k[0]==h[0] and k!=h):
                continue
            walk=0 if site==target else inst.travel.get(site,{}).get(target)
            if walk is None or b+walk>u:
                continue
            middle=tuple(sorted({q for s,t,q,_,_ in rows if b<=s and t<=u}))
            if k in middle or h in middle:
                continue
            adjacent=_neighbor(model,opened,k,h,middle,linked)
            if site!=target:
                charges["building_changes"].append(adjacent*mult)
                if campus[site]!=campus[target]:
                    charges["campus_changes"].append(adjacent*mult)
            if walk:
                charges["travel_minutes"].append(adjacent*(walk*mult))
                busy.append((b,b+walk,adjacent))
            rest=u-b-walk
            if rest>C["long_gap"]:
                charges["long_gaps"].append(adjacent*mult)
            if 0<rest<30:
                charges["fragmented_gaps"].append(adjacent*mult)
            if rest<=C["adjacent_gap_minutes"]:
                model.add(chain[j]>=chain[i]+v-u).only_enforce_if(adjacent)
        a,b,needed=C["meal"]
        miss=model.new_bool_var("missed meal")
        _space(model,busy,[(a,b)],needed,miss)
        charges["missed_meals"].append(miss*mult)
        if teacher and before["prep_window_min"]:
            blocked=busy+[(s,t,None) for s,t in away]
            _space(model,blocked,available,before["prep_window_min"],~present)
    for name,parts in charges.items():
        if name=="days":
            if before["pace"]=="compact":
                model.add(sum(parts)<=before[name])
            elif before["pace"]=="spread":
                model.add(sum(parts)>=before[name])
        elif name=="avoid":
            if before["preference_rate"] is not None:
                model.add(sum(parts)<=round((1-before["preference_rate"])*before["meetings"]))
            else:
                model.add(sum(parts)==0)
        else:
            model.add(sum(parts)<=before[name])


def protect(model,inst,opened,review,stats):
    """Add hard limits, sharing models only when rosters and personal constraints agree."""
    campus={r["building"]:r["campus"] for r in inst.rooms.values()}
    used=set()
    linked={}
    for teacher,people in ((False,inst.people),(True,inst.teachers)):
        role="instructor" if teacher else "student"
        for uid,person in people.items():
            ids=tuple(sorted(review["taught"][uid] if teacher else review["outcomes"][uid]["sections"]))
            if not any(len(inst.by_section[sid])>1 for sid in ids):
                continue
            token=(teacher,ids,digest([person.get(k) for k in ("available","unavailable","preferences")]))
            if token in used:
                continue
            used.add(token)
            days=defaultdict(list)
            for sid in ids:
                for x in inst.by_section[sid]:
                    for d,a,b,site,_,intensity in x.events:
                        days[d].append((a,b,x.key,site,intensity))
            _limit(model,inst,opened,linked,campus,days,person,stats[role]["people"][uid],teacher)
    return len(used)
