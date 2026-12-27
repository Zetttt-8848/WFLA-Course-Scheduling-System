"""Independent calendar reconstruction using daily interval sweeps and raw keys.

This file does not import the projection, its time masks or the assignment model.
It accepts the independently loaded immutable registrar snapshot, then rechecks
both the published denominator and each proposed remapping.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, timedelta
from itertools import combinations

from ..campus.protocol import digest
from ..policies import load_profiles
from ..policies.offerings import meetings, rooms

DOMAIN = "illinois.edu"


class Rejected(ValueError):
    """The report or proposed room substitutions disagree with the source."""


def require(ok, what):
    if not ok:
        raise Rejected(what)


def _clock(s):
    return int(s[:2]) * 60 + int(s[3:])


def _roll(days, row):
    """Check dates against weekdays and breaks independently of teaching_dates."""
    return tuple((d,_clock(row["start"]),_clock(row["end"])) for d,w in days
                 if row["first"] <= d <= row["last"] and w in row["days"])


def _join(items):
    merged = []
    for d,x,y in sorted(items):
        if merged and merged[-1][0] == d and x <= merged[-1][2]:
            first = merged[-1][1]
            merged[-1] = (d,first,max(y,merged[-1][2]))
        else:
            merged.append((d,x,y))
    return tuple(merged)


def _intersects(fixed, claim):
    return any(lo < right and left < hi for day,lo,hi in claim for left,right in fixed.get(day,()))


def _occupy(fixed, claim):
    for day,x,y in claim:
        fixed.setdefault(day,[]).append((x,y))


def _size(intervals):
    return sum(b-a for _,a,b in intervals)


def _band(course):
    code = course.split(" ")[-1]
    if len(code) != 3 or not code.isdigit():
        return "unknown"
    return {"0":"prep","1":"ug","2":"ug","3":"ug","4":"mixed"}.get(code[0],"other")


def _classification(row, by_place):
    location = tuple(" ".join((row[k] or "").lower().split()) for k in ("building","room"))
    if not all(location):
        return None, "unresolved_location"
    if location not in by_place:
        return None, "unlisted_location"
    room = by_place[location]
    if row["clock_status"] != "fixed" or not (row["start"] and row["end"] and row["days"]):
        return room,"room_missing_clock"
    if not row["first"] or not row["last"]:
        return room,"room_missing_dates"
    return room,"roll"


class Independent:
    def __init__(self, inputs=None):
        places, data, profile = inputs or (list(rooms(DOMAIN)),list(meetings(DOMAIN)),
                                            load_profiles()[DOMAIN])
        self.input_hash = digest([places,data,profile])
        c = profile["calendar"]
        require(not c["overrides"] and not c["windows"],"Revisit weekday exceptions before reuse")
        day = date.fromisoformat(c["first"])
        days = []
        self.daily = {}
        while day.isoformat() <= c["last"]:
            d = day.isoformat()
            if not any(b["first"]<=d<=b["last"] for b in c["breaks"]):
                days.append((d,"MTWRFSU"[day.weekday()]))
            self.daily[d] = dict.fromkeys(("posted_min","overlap_min","prime_min","ug_min","mixed_min"),0)
            day += timedelta(days=1)
        self.rooms = {p["room_id"]:p for p in places}
        by_place = {tuple(" ".join(p[k].lower().split()) for k in ("building","room")):
                    p["room_id"] for p in places}
        require(len(by_place)==len(places)==len(self.rooms),"Duplicate directory room")
        self.rows, self.spans, self.where = {}, {}, {}
        self.holds = {r:{} for r in self.rooms}
        self.by_room = {r:set() for r in self.rooms}
        self.doubt = Counter()
        self.cover = Counter()
        self.reasons = {}
        claims = defaultdict(lambda: defaultdict(list))
        for r in data:
            k = " / ".join(map(str,[r["course"],r["ref"],r["index"]]))
            require(k not in self.rows, "Duplicate raw occurrence")
            self.rows[k] = r
            q, reason = _classification(r,by_place)
            require(q==r["room_id"],"Unreconciled room normalization")
            if reason == "roll":
                spans = _roll(days,r)
                if not spans:
                    reason = "no_teaching_dates"
                else:
                    reason = "projected"
                    self.spans[k] = spans
                    self.where[k] = q
                    self.by_room[q].add(k)
                    _occupy(self.holds[q],spans)
                    for d,x,y in spans:
                        require(0<=x<y<=1440,"Invalid minute")
                        claims[q][d].append((x,1,k))
                        claims[q][d].append((y,-1,k))
            if reason in ("room_missing_dates","room_missing_clock"):
                self.doubt[q] += 1
            self.cover[reason] += 1
            self.reasons[k] = reason

        self.totals = {q:dict.fromkeys(("posted_min","duplicate_min","prime_min","ug_min","mixed_min"),0)
                       for q in self.rooms}
        collisions = Counter()
        adj = defaultdict(set)
        for room, daily in claims.items():
            for d, edges in daily.items():
                active = set()
                prev = 0
                for t, direction, k in sorted(edges):
                    if active and prev<t:
                        n = t-prev
                        lv = {_band(self.rows[key]["course"]) for key in active}
                        p = (max(0,min(t,840)-max(prev,600)) if date.fromisoformat(d).weekday()<5 else 0)
                        changes = {"posted_min":n,"prime_min":p,"duplicate_min":n if len(active)>1 else 0,
                                   "ug_min":n if "ug" in lv else 0,"mixed_min":n if "mixed" in lv else 0}
                        for field,m in changes.items():
                            self.totals[room][field] += m
                            self.daily[d]["overlap_min" if field=="duplicate_min" else field] += m
                        for a,b in combinations(sorted(active),2):
                            collisions[room,a,b] += n
                            adj[a].add(b)
                            adj[b].add(a)
                    if direction==1:
                        active.add(k)
                    else:
                        active.remove(k)
                    prev = t
                require(not active,"Unclosed raw occurrence")
        self.pairs = []
        for (room,a,b),n in sorted(collisions.items()):
            ra, rb = self.rows[a], self.rows[b]
            if n!=_size(self.spans[a]) or n!=_size(self.spans[b]):
                kind = "partial_overlap"
            elif ra["course"] == rb["course"]:
                kind = "same_course"
            elif ra["course"] in rb["cross_list"] or rb["course"] in ra["cross_list"]:
                kind = "catalog_link"
            else:
                kind = "simultaneous"
            self.pairs.append((room,a,b,kind,n))
        self.block = {}
        self.used = defaultdict(set)
        self.windows = {}
        self.benefit = {}
        for r, ids in self.by_room.items():
            todo = set(ids)
            while todo:
                key = min(todo)
                reached, queue = set(), [key]
                while queue:
                    k = queue.pop()
                    if k in reached:
                        continue
                    reached.add(k)
                    queue.extend(adj[k]-reached)
                require(reached <= todo,"Non-disjoint collision component")
                todo.difference_update(reached)
                self.block[key] = tuple(sorted(reached))
                self.used[r].add(key)
                self.windows[key] = _join(i for j in reached for i in self.spans[j])
                ug = _join(i for j in reached if _band(self.rows[j]["course"])=="ug"
                           for i in self.spans[j])
                self.benefit[key] = (_size(ug),_size(self.windows[key]))
        self.opportunities = {}
        self.denials = {}
        for k in self.block:
            a = self.rooms[self.where[k]]
            similar = {r for r,p in self.rooms.items() if r!=self.where[k] and p["kind"]
                       and p["kind"]==a["kind"] and p["capacity"] and a["capacity"]
                       and a["capacity"]<=p["capacity"]}
            known = similar - set(self.doubt)
            possible = {r for r in known if not _intersects(self.holds[r],self.windows[k])}
            self.opportunities[k] = possible
            self.denials[k] = ("no_equivalent" if not similar else "uncertain_dates" if not known
                               else "prior_booking" if not possible else "closed_or_out_of_scope")

    def check_calendar(self, result):
        """Reconcile every stratum, day, eligible room and paired overlap."""
        require(self.input_hash==result["source"],"Different source")
        require(len(self.block)==result["blocks"],"Changed bundle count")
        require(self.cover==result["reasons"],"Changed exclusions")
        require(result["simultaneous_pairs"]==digest(self.pairs),"Mismatched collision")
        require(result["collision_pairs"]==Counter(p[3] for p in self.pairs),"Incorrect link counts")
        require(result["claim_min"]==sum(_size(s) for s in self.spans.values()),"Claim minutes")
        require(len(self.daily)==len(result["dates"]),"Incomplete daily coverage")
        for (d,stats),row in zip(self.daily.items(),result["dates"],strict=True):
            require(row==dict(date=d,**stats),"Miscount on "+d)
        for metric,field in [("posted_min","unique_min"),("overlap_min","overlap_min"),
                             ("prime_min","prime_min"),("ug_min","undergraduate_min")]:
            require(sum(r[metric] for r in self.daily.values())==result[field],field)
        require(len(self.rooms)==len(result["rooms"]),"Incomplete rooms")
        for q, row in zip(sorted(self.rooms),result["rooms"],strict=True):
            p = self.rooms[q]
            require(row==dict(room=q,building=p["building"],kind=p["kind"],capacity=p["capacity"],
                              blocks=len(self.used[q]),pending=self.doubt[q],**self.totals[q]),q)
        for group in ("building","kind"):
            by = defaultdict(Counter)
            for q,p in self.rooms.items():
                item = by[p[group]]
                item.update(self.totals[q])
                item["rooms"] += 1
                item["pending"] += self.doubt[q]
            require({k:dict(v) for k,v in by.items()}==result["aggregates"][group],group)
        levels = ("ug","mixed","prep","other","unknown")
        for level,row in zip(levels,result["levels"],strict=True):
            raw = {k for k,p in self.rows.items() if _band(p["course"])==level}
            valid = raw & self.spans.keys()
            courses = {self.rows[k]["course"] for k in raw}
            sections = {(self.rows[k]["course"],self.rows[k]["ref"]) for k in raw}
            require(row==dict(level=level,rows=len(raw),projected=len(valid),
                              rooms=len({self.where[k] for k in valid}),sections=len(sections),
                              candidates=len(courses),dates_unresolved=sum(
                                  self.reasons[k]=="room_missing_dates" for k in raw)),level)

    def closures(self):
        result = {"room/"+r:{r} for r in sorted(self.rooms)}
        buildings = sorted({p["building"] for p in self.rooms.values()})
        for b in buildings:
            result["building/"+b] = {r for r,p in self.rooms.items() if p["building"]==b}
        result["extreme/all"] = set(self.rooms)
        return result

    def options(self, closed, mode):
        require(mode in ("none","building","campus"),"Invalid intervention")
        options = {}
        for room in closed:
            for k in self.used[room]:
                allowed = self.opportunities[k] - closed
                if mode == "none":
                    allowed.clear()
                if mode == "building":
                    allowed = {q for q in allowed
                               if self.rooms[q]["building"]==self.rooms[room]["building"]}
                options[k] = allowed
        return options

    def review(self, event_name, mode, plan):
        """Rebuild assignments without using solver options, precomputed scores or audit flags."""
        closed = self.closures()[event_name]
        require(mode==plan.get("mode"),"Mislabeled policy")
        opts = self.options(closed,mode)
        require(type(plan.get("mapping")) is dict and plan["mapping"].keys()<=opts.keys(),
                "A locked or unknown posting was moved")
        relocated = defaultdict(dict)
        score = [0,0,0,0]
        for k,t in plan["mapping"].items():
            src = self.rooms[self.where[k]]
            require(t in opts[k] and t not in closed, "Illegal destination for "+k)
            require(not _intersects(relocated[t],self.windows[k]),"Repair created a collision")
            _occupy(relocated[t],self.windows[k])
            score[0] += self.benefit[k][0]
            score[1] += self.benefit[k][1]
            score[2] += int(src["building"]!=self.rooms[t]["building"])
            score[3] += self.rooms[t]["capacity"]-src["capacity"]
        require(digest(score)==digest(plan["objectives"]), "Claimed objective differs from assignment")
        lost = Counter()
        for k,targets in opts.items():
            if k not in plan["mapping"]:
                reason = "no_action" if mode=="none" else self.denials[k] if not targets else "joint_search"
                lost[reason] += 1
        affected = [sum(self.benefit[k][j] for k in opts) for j in (0,1)]
        upper = [sum(self.benefit[k][j] for k in opts if opts[k]) for j in (0,1)]
        return dict(affected_blocks=len(opts),moved=len(plan["mapping"]),score=score,
                    affected_ug_min=affected[0],affected_min=affected[1],upper_ug_min=upper[0],
                    upper_min=upper[1],pending=sum(self.doubt[q] for q in closed),
                    excluded_places=len(self.doubt),missing=dict(sorted(lost.items())),
                    individually_possible=sum(bool(x) for x in opts.values()),
                    available_choices=sum(len(x) for x in opts.values()))
