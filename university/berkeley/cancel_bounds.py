"""Integer upper certificates on direct restoration when no previously successful bystander is dropped."""
from __future__ import annotations

from collections import Counter
from functools import lru_cache
from pathlib import Path
import argparse

from ..campus.protocol import digest
from ..campus.runner import read,save
from .cancel_run import FOLDER,PRIOR,grid,registration,verify_case
from .econ_check import eligible,resources
from .econ_grid import evidence,cohort,BASE
from .econ_run import decode

FILE=BASE/"cancellation_limits.json"
SCALE=1_000_000


def source(folder=FOLDER,*,full=False):
    header=read(folder/"manifest.json")
    checks=read(folder/"checks.json")
    if (header["inputs"]!=registration() or checks["seal"]!=digest([checks["files"],header])
           or len(checks["files"])!=len(list(grid(read(PRIOR))))):
        raise ValueError("Different incident census")
    for case,rows in grid(read(PRIOR)):
        tag=case["scenario_id"]
        item=read(folder/(tag+".json"))
        if checks["files"][tag]!=item["hash"] or digest(item["payload"])!=item["hash"]:
            raise ValueError("Case seal or payload changed")
        verify_case(case,rows["protected"],header,item["payload"],full=full)
        yield case,rows["protected"],item["payload"]


class Costs:
    def __init__(self,case,baseline):
        self.case=case
        self.prior=decode(baseline["plan"],case["N"])
        self.labels,self.courses=evidence()
        self.caps=resources(case["policy"])[1]
        self.by_ccn={}
        self.count=Counter()
        for i,(_,g,_) in enumerate(cohort(case["pair_share"])):
            if not self.prior[i]:
                continue
            self.count[g]+=1
            for ccn in self.prior[i].split("+"):
                self.by_ccn.setdefault(ccn,Counter())[g]+=1
        self.routes={g:[k for k,m in eligible(g,case["gap"],case["policy"])[0].values()] for g in self.count}
        self.used_by_any={k for routes in self.routes.values() for keys in routes for k in keys}

    def cheap(self,ccn):
        course=self.labels[ccn]["course"]
        affected=sum(self.by_ccn.get(ccn,{}).values())
        group=sum(n for g,n in self.count.items() if course in g)
        keep=group-affected
        siblings=[k for k in self.courses[course]["discussion_ccns"] if k!=ccn]
        raw=sum(self.caps[k] for k in siblings)
        route=sum(self.caps[k] for k in siblings if k in self.used_by_any)
        if raw<route or route<keep:
            raise ValueError("Contradiction in protected resource sets")
        return dict(A=affected,keep=keep,supply=raw,eligible_supply=route,
                    seat_bound=min(affected,raw-keep),route_bound=min(affected,route-keep))

    def graph(self,ccn):
        # Restrict only the bound to courses sharing some request with an affected course.
        # Every unrelated complete person remains on the actual reported timetable.
        active={self.labels[ccn]["course"]}
        while True:
            union=active|{k for g in self.count if active.intersection(g) for k in g}
            if active==union:
                break
            active=union
        affected=self.by_ccn.get(ccn,Counter())
        return [(self.count[g]-affected[g],self.count[g],[r for r in self.routes[g] if ccn not in r])
                for g in sorted(self.count) if g[0] in active]

    def search(self,ccn):
        from ortools.linear_solver import pywraplp
        graph=self.graph(ccn)
        m=pywraplp.Solver.CreateSolver("GLOP")
        m.SetTimeLimit(5000)
        p={k:m.NumVar(0,m.infinity(),k) for k in sorted({j for _,_,routes in graph for r in routes for j in r})}
        terms=[p[k]*self.caps[k] for k in p]
        for safe,maximum,routes in graph:
            upper=m.NumVar(0,m.infinity(),"")
            lower=m.NumVar(0,m.infinity(),"")
            for keys in routes:
                m.Add(upper-lower+sum(p[k] for k in keys)>=1)
            terms.append(upper*maximum-lower*safe)
        m.Minimize(sum(terms))
        if m.Solve()!=m.OPTIMAL:
            return {}
        return {k:round(v.solution_value()*SCALE) for k,v in p.items() if round(v.solution_value()*SCALE)>0}

    def bound(self,ccn,prices):
        if any(k not in self.caps or k==ccn or type(q) is not int or q<=0 for k,q in prices.items()):
            raise ValueError("Invalid cut price")
        cost=sum(self.caps[k]*q for k,q in prices.items())
        for safe,total,routes in self.graph(ccn):
            if safe and not routes:
                raise ValueError("Contradicts undamaged timetable")
            # One unit is charged for each member in this subset of a solution.
            # A negative residual must use the LOWER attendance count.
            gap=SCALE-min((sum(prices.get(k,0) for k in keys) for keys in routes),default=SCALE)
            cost+=gap*(total if gap>=0 else safe)-SCALE*safe
        return cost//SCALE


def coverage(folder=FOLDER,stored=None):
    cells=[]
    for case,prior,panel in source(folder):
        costs=Costs(case,prior)
        records=[]
        for ccn,methods in panel["runs"]:
            info=costs.cheap(ccn)
            upper=info["route_bound"]
            actual=methods[-1][1][2]
            prices={}
            if upper!=actual:
                prices=(costs.search(ccn) if stored is None else
                         stored["cells"][len(cells)]["records"][len(records)]["prices"])
                upper=min(upper,costs.bound(ccn,prices))
            if not 0<=actual<=upper<=info["seat_bound"]<=info["A"] or info["A"]!=methods[-1][1][1]:
                raise ValueError("Recovered count exceeds upper certificate")
            records.append(dict(ccn=ccn,**info,prices=prices,upper=upper,recovered=actual))
        cells.append(dict(scenario_id=case["scenario_id"],records=records))
    result=dict(closure_seal=read(folder/"checks.json")["seal"],cells=cells)
    if stored is not None and digest(result)!=digest(stored):
        raise ValueError("Invalid restoration bounds")
    return result


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("build","verify"))
    cli.add_argument("--folder",type=Path,default=FOLDER)
    cli.add_argument("--file",type=Path,default=FILE)
    args=cli.parse_args()
    if args.action=="build":
        save(args.file,coverage(args.folder))
    result=coverage(args.folder,read(args.file))
    all_rows=[r for case in result["cells"] for r in case["records"]]
    for field in ("seat_bound","route_bound","upper"):
        print(field,"tight",sum(r[field]==r["recovered"] for r in all_rows),
              "prove failure",sum(100*r[field]<95*r["A"] for r in all_rows))
