"""Pair enumeration followed by dynamic programming across the shared resources.

This exact small-instance solver is intentionally limited to the registered family.
In particular there is no unobserved transfer, eligibility or availability class.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import combinations, product

from ..campus.protocol import digest
from ..campus.schema import check
from .inputs import NAMES


@dataclass(frozen=True)
class Placement:
    number: int
    section: str
    option: str
    room: str
    teacher: str
    building: str
    seats: int
    times: tuple


@dataclass(frozen=True)
class Group:
    ids: tuple
    lecture: str
    lab: str
    course: str
    added: bool


@dataclass(frozen=True)
class Choice:
    uses: int
    excludes: int
    reserve: tuple
    score: tuple
    names: tuple
    served: int


def groups(state):
    doc = state["changed"]
    by = defaultdict(list)
    additions = []
    for p in doc["students"]:
        request, = p["requests"]
        code, = request["courses"]
        check(request["id"] == "R1" and not p.get("incomplete") and not p.get("unavailable")
              and not p.get("available") and not p.get("features") and p["min_credits"] == 3 == p["max_credits"],
              "This bound requires interchangeable single-course requests")
        if p["id"] in state["entrants"]:
            check(code == state["event"]["target_course"] and not p.get("continued_sections"),
                  "Unexpected late request")
            additions.append(p["id"])
        else:
            by[code].append(p["id"])
    primary = defaultdict(dict)
    old = state["normal"]["open"]
    rows = {s["id"]:s for s in doc["sections"]}
    for name in old:
        s = rows[name]
        primary[s["course"]][s["component"]] = name
    all_people = {p["id"]:p for p in doc["students"]}
    result = []
    for code, people in sorted(by.items()):
        h, l = (primary[code][k] for k in ("LEC","LAB"))
        check(rows[h]["link"] == rows[l]["link"] and all(
            set(all_people[x]["continued_sections"]) == {h,l} for x in people), "Unverified linkage")
        check(set(people) <= state["intact"] or set(people) <= state["affected"], "Mixed injury")
        result.append(Group(tuple(sorted(people)), h, l, code, False))
    if additions:
        result.append(Group(tuple(sorted(additions)), NAMES["LEC"], NAMES["LAB"],
                            state["event"]["target_course"], True))
    check({s for x in result for s in (x.lecture,x.lab) if s in rows} == rows.keys(),
          "Unaccounted section")
    return result


def clock(text):
    h,m = map(int,text.split(":"))
    return h*60+m


def available(resource, spans):
    check(not resource.get("available"), "Unexpected positive availability window")
    for v in resource.get("unavailable", []):
        check(v["days"] == "MTWRFSU", "Unexpected recurring exception")
        if any(v["first"] <= d <= v["last"] and x < clock(v["end"]) and y > clock(v["start"])
               for d,x,y in spans):
            return False
    return True


def options(doc):
    staff = {t["id"]:t for t in doc["teachers"]}
    rooms = {r["id"]:r for r in doc["rooms"]}
    columns = []
    history = doc["history"]
    for s in doc["sections"]:
        check(not any(s.get(key) for key in
                      ("required","occupied","locked","reserves","min_size","history_finished")),
              "Unmodeled hard requirement")
        if s.get("cancelled"):
            continue
        prior = history["delivered"].get(s["id"])
        required = prior["outstanding"] if prior else 120
        for opt in s["options"]:
            teacher, = opt["teachers"]
            person = staff[teacher]
            r = rooms[opt["room"]]
            times = tuple(sorted((u["date"],clock(u["start"]),clock(u["end"]))
                                 for u in doc["patterns"][opt["pattern"]]))
            if (not available(person, times) or not available(r,times) or
                    s["course"] not in person["qualified"] or not set(s["features"]) <= set(r["features"])
                    or r["capacity"] < opt["capacity"]):
                continue
            check(sum(b-a for _,a,b in times) == required and
                  all(day >= history["cutoff"] and b-a==60 for day,a,b in times),
                  "Wrong contact minutes")
            check(all(d!=e or b<=c for (d,a,b),(e,c,f) in combinations(times,2)),
                  "Internal placement conflict")
            columns.append(Placement(len(columns), s["id"], opt["id"], r["id"], teacher,
                                     r["building"], opt["capacity"], times))
    return columns


def clash(left, right, travel=None):
    for d,a,b in left.times:
        for day,x,y in right.times:
            if d != day:
                continue
            gap = 0
            if travel is not None and left.building != right.building:
                gap = (travel[left.building][right.building] if a < x
                       else travel[right.building][left.building])
            if max(a,x) < min(b,y) + gap:
                return True
    return False


def conflicts(columns, travel):
    masks = [0] * len(columns)
    for x,y in combinations(columns, 2):
        if ((x.room == y.room and clash(x,y)) or
                (x.teacher == y.teacher and clash(x,y,travel))):
            masks[x.number] |= 1 << y.number
            masks[y.number] |= 1 << x.number
    return masks


def resources(doc, columns, parts):
    dates = sorted({d for o in columns for d,_,_ in o.times})
    group = {s:i for i,g in enumerate(parts) for s in (g.lecture,g.lab)}
    resource_groups = defaultdict(set)
    for opt in columns:
        resource_groups[opt.teacher].add(group[opt.section])
    usage = doc["history"]["teacher_usage"]
    for teacher in doc["teachers"]:
        t = teacher["id"]
        check(teacher.get("max_weekly", 10080) >= teacher["max_minutes"] and
              not teacher.get("min_minutes") and not teacher.get("min_sections"), "Staffing conditions")
        if t == "reserve":
            check(t not in usage, "Reserve staff already committed")
            caps = (teacher["max_sections"],teacher["max_minutes"],
                    *(teacher["max_daily"] for _ in dates))
        else:
            # At most two distinct previously held, hour-long duties in a single local pair.
            check(len(resource_groups[t])<=1 and
                  {o.section for o in columns if o.teacher==t} <= set(usage[t]["sections"]) and
                  len(usage[t]["sections"]) == 2 <= teacher["max_sections"] and teacher["max_daily"] >= 120
                  and teacher["max_minutes"] >= usage[t]["minutes"] + 120, "Private teaching limit")
    return dates,caps


def local(state, group, by_section, incompatible, dates):
    original = state["normal"]["open"]
    travel = state["changed"]["travel"]
    pairs = []
    for h,l in product(by_section.get(group.lecture,[None]),by_section.get(group.lab,[None])):
        if h and l and incompatible[h.number] & (1<<l.number):
            continue
        served = min(len(group.ids),h.seats,l.seats) if h and l and not clash(h,l,travel) else 0
        if not group.added:
            check(served in (0,len(group.ids)), "Unexpected partial incumbent group")
        protected = served if group.ids[0] in state["intact"] else 0
        recovered = served if group.ids[0] in state["affected"] else 0
        active = tuple(o for o in (h,l) if o)
        names = (h.option if h else "", l.option if l else "")
        edits = sum(name != original.get(key,"") for name,key in zip(names,(group.lecture,group.lab)))
        duties = 0 if served else len(active)
        score = (protected,recovered,served,-edits,-duties)
        daily = Counter()
        uses = excludes = n = 0
        for col in active:
            uses |= 1<<col.number
            excludes |= incompatible[col.number]
            if col.teacher == "reserve":
                n += 1
                for day,a,b in col.times:
                    daily[day] += b-a
        use = (n,sum(daily.values()),*(daily[d] for d in dates))
        pairs.append(Choice(uses,excludes,use,score,names,served))
    return pairs


def put(target, key, score, names, counts):
    old = target.get(key)
    if old is None or score > old[0] or (score == old[0] and names < old[1]):
        target[key] = (score, names, counts)


def optimize(state):
    doc = state["changed"]
    parts = groups(state)
    columns = options(doc)
    masks = conflicts(columns,doc["travel"])
    by = defaultdict(lambda:[None])
    for o in columns:
        by[o.section].append(o)
    dates,caps = resources(doc, columns, parts)
    alternatives = [local(state,g,by,masks,dates) for g in parts]
    suffix = [0] * (len(parts)+1)
    for i in reversed(range(len(parts))):
        suffix[i] = suffix[i+1]
        for item in alternatives[i]:
            suffix[i] |= item.uses
    states = {(0,(0,)*len(caps),0,0):((0,0,0,0,0),(),())}
    stats = []
    for i,items in enumerate(alternatives):
        # Rows sharing the same cross-group resources and edits have the same possible completions.
        support = 0
        for banned,_,_,_ in states:
            support |= banned
        table = {}
        for v in items:
            key = (v.uses & support, v.excludes & suffix[i+1], v.reserve, v.score[3],
                   v.served if parts[i].added else 0)
            best = table.get(key)
            if best is None or v.score > best.score or v.score == best.score and v.names < best.names:
                table[key] = v
        output = {}
        for (banned,used,edits,new_people),(score,names,counts) in states.items():
            for (hits,forbidden,reserve,cost,new_places),v in table.items():
                if hits & banned:
                    continue
                new = tuple(a+b for a,b in zip(used,reserve))
                if any(x>cap for x,cap in zip(new,caps)):
                    continue
                pending = (banned & suffix[i+1]) | forbidden
                key = (pending,new,edits-cost,new_people+new_places)
                put(output,key,tuple(a+b for a,b in zip(score,v.score)),
                    names+v.names,counts+(v.served,))
        stats.append(dict(pairs=len(items), transitions=len(table), states=len(output)))
        states = output
    winners, entrant_first = {}, {}
    for (_,_,edits,new_people),(score,names,counts) in states.items():
        put(winners,edits,score,names,counts)
        if new_people:
            put(entrant_first,edits,score,names,counts)
    def best(cap, options):
        possible = [row for e,row in options.items() if cap is None or e<=cap]
        if not possible:
            return None
        score,names,counts = min(possible,key=lambda row:(tuple(-x for x in row[0]),row[1]))
        plan = dict(input_hash=digest(doc),open={},assignments={p["id"]:{} for p in doc["students"]})
        for i,(g,count) in enumerate(zip(parts,counts,strict=True)):
            for sid,pick in zip((g.lecture,g.lab),names[2*i:2*i+2],strict=True):
                if pick:
                    plan["open"][sid] = pick
            for uid in g.ids[:count]:
                plan["assignments"][uid] = {"R1":[dict(course=g.course, sections=[g.lecture,g.lab])]}
        return dict(score=list(score), plan=plan)
    return dict(unrestricted=best(None,winners), capped=best(state["ceiling"],winners),
                require_entrants=best(None,entrant_first),
                capped_entrants=best(state["ceiling"],entrant_first), stages=stats,
                by_edits={str(k):list(v[0]) for k,v in sorted(winners.items())})
