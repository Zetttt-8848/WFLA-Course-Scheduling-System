"""Fixed teaching and third-party occupancy diagnostics. No stock is released here."""
from __future__ import annotations

from collections import defaultdict

from ..berkeley.econ_check import distribution
from ..policies import austin_events
from . import holds


class Commitments:
    """Lookup by numbered component. Totals are unions, never a sum of cross-listed seats."""

    def __init__(self,school,rotation):
        from ..policies.austin_neuro import COUNTS
        blocks=list(holds.split_rooms(holds.blocks(school),school,rotation))
        focus=[v for v in blocks if v.course in COUNTS]
        self.labels=defaultdict(set)
        self.risks=defaultdict(set)
        self.unresolved=defaultdict(set)
        self.numbers=set()
        self.load={}
        self.external=defaultdict(set)
        self.unlinked=defaultdict(set)
        rooms=set()
        for b in focus:
            self.labels[b.unique].update(b.labels)
            self.numbers.add(b.unique)
            if b.location:
                rooms.add(b.location)
        cohort={p for group in self.labels.values() for p in group}
        room_book=defaultdict(list)
        staff_book=defaultdict(list)
        for b in blocks:
            if not b.timed:
                for label in cohort.intersection(b.labels):
                    self.unresolved[label].add(b.key)
                continue
            if b.location in rooms:
                for day in b.dates:
                    room_book[b.location,day].append(b)
            for p in cohort.intersection(b.labels):
                for d in b.dates:
                    staff_book[p,d].append(b)
        for (p,d),day in staff_book.items():
            minutes,duplicate,_,_=holds.sweep(day)
            self.load[p]=max(self.load.get(p,0),minutes)
            if duplicate:
                self.risks[p].add(d)
        links=holds.reciprocal(school)
        for (room,day),items in room_book.items():
            for a,b,_ in holds.sweep(items)[3]:
                if a.course==b.course:
                    continue
                for x,y in ((a,b),(b,a)):
                    if x.unique in self.numbers:
                        if y.unique not in self.numbers:
                            self.external[x.unique].add((x.key,y.key,day))
                            if frozenset((x.key,y.key)) not in links:
                                self.unlinked[x.unique].add((x.key,y.key,day))
        self.baseline=self.check(self.numbers)

    def check(self,numbers):
        keys=set(numbers)
        labels={p for k in keys for p in self.labels[k]}
        return dict(numbers=len(keys),labels=len(labels),no_timed_label=sum(p not in self.load for p in labels),
                    labels_with_undated=sum(bool(self.unresolved[p]) for p in labels),
                    labels_with_coincident_claims=sum(bool(self.risks[p]) for p in labels),
                    printed_label_peak=distribution(self.load[p] for p in labels if p in self.load),
                    external_number_count=sum(bool(self.external[k]) for k in keys),
                    external_component_pair_days=sum(len(self.external[k]) for k in keys),
                    no_explicit_link_pair_days=sum(len(self.unlinked[k]) for k in keys),
                    modified_periods=0,added_load=0,verified_staff=None,available_seats=None)


class LaterEvents:
    """Check P95 separately from frozen P82–P93. Never infer a ticket from a possible time."""

    def __init__(self,raw):
        self.raw=raw
        self.need={r["unique"]:r for r in austin_events.requirements()}
        self.review={r["unique"] for r in austin_events.review()}
        self.cache={}

    def evaluate(self,path):
        key=tuple(sorted(path))
        if key in self.cache:
            return self.cache[key]
        rows=[self.raw[x] for x in key]
        screens=list(austin_events.screen(rows))
        keys=set(key)
        active=keys.intersection(self.need)
        if len(active)>1 or bool(screens)!=bool(active):
            raise ValueError("Unknown event grouping")
        result=dict(required=int(bool(active)),review=int(bool(keys & self.review)),
                    weekend_location_unknown=int(bool(keys.intersection(austin_events.WEEKEND))),
                    clock_blocked_choices=sum(e["blocked_by_clock"] for e in screens),
                    adjacent_choices=sum(not e["blocked_by_clock"] and bool(e["flags"]) for e in screens),
                    no_clock_option=int(bool(active) and all(e["blocked_by_clock"] for e in screens)),
                    no_clear_option=int(bool(active) and all(e["flags"] for e in screens)))
        self.cache[key]=result
        return result

    def report(self,plan):
        data=defaultdict(int)
        for x in plan:
            if x:
                for k,v in self.evaluate(x).items():
                    data[k]+=v
        return dict(**data,event_seats_verified=None,travel_verified=None)
