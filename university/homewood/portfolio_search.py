"""Find multi-tier reserve inequalities. LP output is always repriced with integer arithmetic."""
from __future__ import annotations

from collections import defaultdict
from time import monotonic

from ortools.linear_solver import pywraplp

from ..campus.runner import read
from .observation import BASE
from .portfolio_check import capacity

CFG=read(BASE/"portfolio.json")


def separate(graph,groups,actual,options,fleet):
    t=monotonic()
    m=pywraplp.Solver.CreateSolver("GLOP")
    m.SetTimeLimit(CFG["seconds_lp"]*1000)
    charges={i:m.NumVar(0,1,"") for i in options}
    real=defaultdict(list)
    additional=defaultdict(list)
    price=[]
    details=[]
    indexed=set()
    for group in graph.cliques:
        ids=tuple(sorted(i for i in group if i in options))
        if not ids or ids in indexed:
            continue
        indexed.add(ids)
        day,minute,_=groups[tuple(group)]["first"]
        rooms=sorted({k for i in ids for k in options[i]})
        by_room={k:m.NumVar(0,1,"") for k in rooms}
        price.extend(by_room.values())
        levels=sorted({actual[i]["amount"] for i in ids})
        tiers={q:m.NumVar(0,1,"") for q in levels}
        price.extend(capacity(fleet,q)*x for q,x in tiers.items())
        for i in ids:
            for k in sorted(options[i]):
                real[i,k].append(by_room[k])
            additional[i].extend(x for q,x in tiers.items() if q<=actual[i]["amount"])
        details.append((day,minute,by_room,tiers))
    for i,h in charges.items():
        for k in sorted(options[i]):
            m.Add(sum(real[i,k])>=h)
        m.Add(sum(additional[i])>=h)
    m.Maximize(sum(charges.values())-sum(price))
    code=m.Solve()
    status={m.OPTIMAL:"OPTIMAL",m.FEASIBLE:"FEASIBLE",m.NOT_SOLVED:"NOT_SOLVED"}.get(code,"NO_CERTIFICATE")
    ok=code in (m.OPTIMAL,m.FEASIBLE)
    witness=[]
    if ok:
        def pack(values):
            entries=[[k,round(x.solution_value()*CFG["precision"])] for k,x in values.items()]
            return [[k,v] for k,v in entries if v>0]
        for day,minute,local,extra in details:
            x,y=pack(local),pack(extra)
            if x or y:
                witness.append([day,minute,x,y])
    return witness,dict(status=status,lp_missing=m.Objective().Value() if ok else None,
                         variables=m.NumVariables(),constraints=m.NumConstraints(),wall_s=monotonic()-t)
