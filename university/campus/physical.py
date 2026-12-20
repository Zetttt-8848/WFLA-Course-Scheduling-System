"""Factor room, time, teacher and capacity choices out of student package columns.

A positive flow on a physical allocation implies every selected section is
open at an individually admissible placement. For every co-used section pair,
rule out all placement combinations with an actual date or travel clash.
This represents an exact conjunction, including for choices shared by many
people. A section is never replicated per department, course alias or route.
"""
from __future__ import annotations

from collections import defaultdict
from copy import copy
from dataclasses import replace
from itertools import combinations

from .choices import allowed,intersect
from .protocol import digest


class PhysicalModel:
    def __init__(self,inst,model,opened):
        self.inst=inst
        self.model=model
        self.opened=opened
        self.permits={}
        self.pairs={}
        self.clashes={}
        self.fingerprints={}
        self.constraints=0
        self.catalog=defaultdict(list)
        for sid,options in inst.by_section.items():
            # Course, link, section tags and cross-listed access are fixed per
            # physical class. Keep no pretend event in the objective or export.
            if any(x.seats>0 for x in options):
                x=options[0]
                self.catalog[x.course,x.component].append(replace(x,events=(),room=None,seats=1,contact=0))

    def options(self,p):
        key=digest([p.get(k) for k in ("features","available","unavailable")])
        if key not in self.permits:
            eligible={}
            must=set(p.get("features",()))
            for sid,options in self.inst.by_section.items():
                usable=[x for x in options if x.seats>0 and allowed(p,x.events) and
                        (x.room is None or must<=set(self.inst.rooms[x.room]["features"]))]
                if usable:
                    eligible[sid]=sum(self.opened[x.key] for x in usable)
            self.permits[key]=eligible
        return self.permits[key]

    def _signature(self,x):
        if x.key not in self.fingerprints:
            self.fingerprints[x.key]=tuple(e[:4] for e in x.events)
        return self.fingerprints[x.key]

    def conflict(self,x,y):
        a,b=self._signature(x),self._signature(y)
        key=(a,b)
        if key not in self.clashes:
            self.clashes[key]=intersect(a,b,self.inst.travel)
        return self.clashes[key]

    def pair(self,first,second):
        a,b=sorted((first,second))
        if (a,b) in self.pairs:
            return self.pairs[a,b]
        self.inst.check_time()
        flag=None
        possible=False
        left=[x for x in self.inst.by_section[a] if x.seats>0]
        right=[x for x in self.inst.by_section[b] if x.seats>0]
        if len(left)>len(right):
            left,right=right,left
        for x in left:
            blocked=[self.opened[y.key] for y in right if self.conflict(x,y)]
            if len(blocked)<len(right):
                possible=True
            if not blocked:
                continue
            if flag is None:
                flag=self.model.new_bool_var("co-attendance")
            # A single right-hand section opens at most one option.
            self.model.add(self.opened[x.key]+sum(blocked)+flag<=2)
            self.constraints+=1
        self.pairs[a,b]=flag if possible else False
        return self.pairs[a,b]

    def routes(self,uid,*,person=None,**settings):
        # Shallow copy. Reuse the checked curriculum, links and credit rules.
        inst=copy(self.inst)
        if person is not None:
            inst.people={uid:person}
        p=inst.people[uid]
        keys=self.options(p)
        inst.units=defaultdict(list)
        for k,rows in self.catalog.items():
            inst.units[k]=[x for x in rows if x.sec in keys]
        for r in inst.routes(uid,**settings):
            if all(self.pair(x.sec,y.sec) is not False for x,y in combinations(r.choices,2)):
                yield r

    def bind(self,person,route,count,upper):
        permits=self.options(person)
        for x in route.choices:
            self.model.add(count<=upper*permits[x.sec])
        for x,y in combinations(route.choices,2):
            pair=self.pair(x.sec,y.sec)
            if pair is not None:
                self.model.add(count<=upper*pair)
