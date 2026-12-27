"""Derive an anonymous, offline view without generating any new candidate solution."""
from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from ..audit import Independent, require
from ..ledger import ARCHIVE
from ..move import MEMORY, MODES, TIME, TOTAL
from ..paired_ledger import reviewed as second, RELEASE as SECOND
from ..priced_ledger import reviewed as third, RELEASE as THIRD
from ..price_review import review
from ..run import inspect, digest, within
from .verify import validate

DEFAULT = "David Kinley Hall"
PATHS = ("results.json", "paired-results.json", "priced-results.json")


def calendar(windows, first):
    """Store actual teaching dates for each distinct clock interval. No recurring-day inference."""
    ranges = defaultdict(list)
    for day, start, end in windows:
        ranges[start,end].append((date.fromisoformat(day)-first).days)
    return tuple((a,b,tuple(sorted(days))) for (a,b),days in sorted(ranges.items()))


def previous_or_current(plan):
    """Timely and late search outputs remain distinct even where their counts agree."""
    state = plan["status"]
    exact = plan.get("bound_check", {}).get("all_exact")
    require(within(plan) is plan["within_limits"], "Time gate mismatch")
    return [plan["audit"]["moved"], *plan["objectives"], plan["search_seconds"],
            plan["total_seconds"], plan["within_limits"], state, exact, plan["peak_mib"]]


def source_id(what, by_room, buildings):
    kind, key = what.split("/",1)
    if kind == "building":
        return "b"+str(buildings.index(key))
    if kind == "room":
        return "r"+str(by_room[key])
    require(what == "extreme/all", "Invalid closure")
    return "all"


def build():
    studies = [inspect(),second(),third()]
    seals = (ARCHIVE, SECOND, THIRD)
    require(tuple(digest(s) for s in studies) == seals, "Unregistered release")
    audit = Independent()
    source = studies[-1]["observations"]
    audit.check_calendar(source)
    first = date.fromisoformat(min(audit.daily))
    days = [first + timedelta(days=i) for i in range(len(audit.daily))]
    require([x.isoformat() for x in days] == sorted(audit.daily), "Unknown day index")
    buildings = sorted({t["building"] for t in audit.rooms.values()})
    rooms = []
    by_room = {}
    for rid,room in sorted(audit.rooms.items(), key=lambda x:(x[1]["building"],x[1]["room"])):
        by_room[rid] = len(rooms)
        rooms.append(dict(id=rid, b=buildings.index(room["building"]), number=room["room"],
                          capacity=room["capacity"], kind=room["kind"], uncertain=audit.doubt[rid]))
    periods = {}
    blocks = []
    pos = {}
    for key in sorted(audit.block, key=lambda k:(by_room[audit.where[k]],audit.windows[k][0],k)):
        pos[key] = len(blocks)
        pattern = calendar(audit.windows[key], first)
        slot = periods.setdefault(pattern, len(periods))
        titles = sorted({audit.rows[j]["course"] for j in audit.block[key]})
        blocks.append(dict(room=by_room[audit.where[key]], slot=slot, labels=titles,
                           ug=audit.benefit[key][0], minutes=audit.benefit[key][1],
                           choices=sorted(by_room[q] for q in audit.opportunities[key]),
                           reason=audit.denials[key], moves=[None,None,None]))
    events = {}
    unique = set()
    require(tuple(MODES) == ("none", "building", "campus"), "Unexpected policy order")
    for (name, closed), *series in zip(audit.closures().items(),
                                       *(x["trials"] for x in studies),strict=True):
        short = source_id(name, by_room, buildings)
        require(all(trial["scenario"] == name and set(trial["closed"]) == closed
                    and len(trial["plans"]) == len(MODES) for trial in series), "Unmatched event")
        rows = []
        for m,mode in enumerate(MODES):
            plans = [attempt["plans"][m] for attempt in series]
            for case in plans:
                fresh = audit.review(name, mode, case)
                require(digest(fresh) == digest(case["audit"]), "Unreconciled calendar record")
            last = plans[-1]
            require(digest(review(audit,name,mode,last)) == digest(last["bound_check"]),
                    "Unreconciled proof")
            rows.append([previous_or_current(p) for p in plans])
            for key,target in last["mapping"].items():
                require(short != "all" and m > 0 and not (short.startswith("b") and m == 1),
                        "Move into an unavailable area")
                offset = (m-1) if short.startswith("r") else 2
                require((key,offset) not in unique, "Double counted assignment")
                unique.add((key,offset))
                blocks[pos[key]]["moves"][offset] = by_room[target]
        require(short not in events, "Closure key collision")
        a = series[-1]["plans"][-1]["audit"]
        events[short] = dict(key=name, count=a["affected_blocks"], minutes=a["affected_min"],
                             ug=a["affected_ug_min"], pending=a["pending"], runs=rows)
    payload = dict(version=1, term="2026-fall", evidence="public_simulation", pass_95=None,
                   studies=list(seals), archives=list(PATHS), first=first.isoformat(),
                   default="b"+str(buildings.index(DEFAULT)), buildings=buildings, rooms=rooms,
                   patterns=list(periods), blocks=blocks, events=events,
                   search_limit=TIME, total_limit=TOTAL, memory_limit_mib=MEMORY,
                   matched=source["reasons"]["projected"],
                   postings=sum(source["reasons"].values()), source_digest=source["source"])
    validate(payload)
    return payload
