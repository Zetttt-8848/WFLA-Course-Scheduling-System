"""After the trial, test whether a forced edit invalidates the first edit lower bound.

The certificate uses only indivisible room-times and incumbent pairings. It does not
use the placement optimizer, target-score vector, or meeting expansion in campus.audit.
"""
from __future__ import annotations

from collections import Counter
from datetime import time
from itertools import combinations

from ..campus.schema import check


def hall(neighbors):
    """Maximum deficiency over all subsets. Return a small maximizer for inspection."""
    check(len(neighbors) <= 16, "Unsupported witness size")
    best = dict(deficiency=0, obligations=[], slots=[])
    for n in range(1,len(neighbors)+1):
        for keys in combinations(sorted(neighbors),n):
            slots = sorted(set().union(*(neighbors[k] for k in keys)))
            deficit = len(keys) - len(slots)
            if deficit > best["deficiency"]:
                best = dict(deficiency=deficit, obligations=list(keys), slots=[list(k) for k in slots])
    return best


def minutes(clock):
    t = time.fromisoformat(clock)
    check(not t.second and not t.microsecond and t.tzinfo is None, "Expect local whole minutes")
    return t.hour*60+t.minute


def trip(left, right, times):
    """Directed walk, including zero-distance changes, for single dated appointments."""
    a,b = sorted((left,right))
    if a[0]!=b[0]:
        return True
    need = 0 if a[3] == b[3] else times[a[3]][b[3]]
    return a[2] + need <= b[1]


def certificate(s, retained, restored, complete):
    """Find indispensable lab moves even if the other room, team and seat limits vanish."""
    doc, evt = s["changed"],s["event"]
    opening = s["normal"]["open"]
    home = {r["id"]:r["building"] for r in doc["rooms"]}
    closed = set(evt["rooms"]) | {k for k,v in home.items() if v in evt["buildings"]}
    absent = set(evt["teachers"])
    canceled = {sec["id"] for sec in doc["sections"] if sec.get("cancelled")}
    check(canceled == set(evt["sections"]), "Different withdrawals")
    sections = {sec["id"]:sec for sec in doc["sections"] if sec["id"] in opening}
    check(sections.keys()==opening.keys(), "A published section vanished")

    def position(option):
        span, = doc["patterns"][option["pattern"]]
        a,b = minutes(span["start"]),minutes(span["end"])
        check(b-a==60 and span["date"]>=evt["cutoff"], "Need one dated, outstanding hour")
        return span["date"],a,b,home[option["room"]],option["room"]

    def unavailable(k):
        item = prior[k]
        return k in canceled or item["room"] in closed or not absent.isdisjoint(item["teachers"])

    prior = {}
    for key,sec in sections.items():
        prior[key], = [o for o in sec["options"] if o["id"] == opening[key]]
    pairs = Counter()
    for u in doc["students"]:
        if u["id"] in s["entrants"]:
            continue
        lec,lab = sorted(u["continued_sections"],key=lambda a:sections[a]["component"],reverse=True)
        check(sections[lec]["component"]=="LEC" and sections[lab]["component"]=="LAB"
              and sections[lec]["course"]==sections[lab]["course"]
              and sections[lec]["link"]==sections[lab]["link"]
              and u["requests"]==[dict(id="R1",courses=[sections[lab]["course"]])],
              "This bound requires a compulsory, already-started lecture and laboratory")
        check(u["id"] in s["intact"]|s["affected"], "Unrecognized incumbent")
        pairs[lec,lab] += 1
    flat = [k for pair in pairs for k in pair]
    check(len(flat) == len(set(flat)) and set(flat)==opening.keys(), "Sections do not partition the cohorts")
    ceiling = sum(n for ids,n in pairs.items() if canceled.isdisjoint(ids))
    check(0 <= retained <= len(s["intact"]) and 0<=restored<=len(s["affected"])
          and retained+restored<=ceiling and 0<=complete-retained-restored<=len(s["entrants"]),
          "Target contradicts fixed histories")
    forced, windows = {}, {}
    for (lec,lab),n in pairs.items():
        a,b = prior[lec],prior[lab]
        count = int(unavailable(lec))+int(unavailable(lab))
        # Even if everyone withdraws, keeping both clocks requires the same teacher to walk.
        check(len(a["teachers"])==1 and a["teachers"]==b["teachers"],"Need shared instructor")
        clash = not trip(position(a),position(b),doc["travel"])
        forced[lec+"+"+lab] = max(count,int(clash))
        if ceiling-n>=retained+restored or not canceled.isdisjoint((lec,lab)):
            continue
        if unavailable(lec) or b["room"] not in closed:
            continue
        # This lab must be changed. Keeping its lecture unchanged leaves exactly this
        # superset of its possible new positions, regardless of teacher or term limits.
        windows[lab] = {position(opt) for opt in sections[lab]["options"]
                        if opt["room"] not in closed and trip(position(a),position(opt),doc["travel"])}
    proof = hall(windows)
    extra = 2 if complete>retained+restored else 0
    if extra:
        check(s["policy"].late_pair and set(doc["published"]) == opening.keys()
              and len(doc["sections"])==len(opening)+2, "Not a separate late pair")
    lower = sum(forced.values()) + extra
    return dict(incumbent_ceiling_by_cancellations=ceiling, obligated=retained+restored,
                forced=forced, eligible_labs={k:[list(x) for x in sorted(v)] for k,v in windows.items()},
                late=extra, original=lower, hall=proof, edit_floor=lower+proof["deficiency"])
