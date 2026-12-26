"""Sufficient seat cuts. Proof checking uses integer arithmetic on every eligible package."""
from __future__ import annotations

from collections import Counter,defaultdict
from pathlib import Path
import argparse

from ..campus.protocol import digest
from ..campus.runner import read,save
from .econ_check import eligible, resources
from .econ_grid import cohort, DESIGN, BASE
from .econ_run import ARCHIVE, validate as validated_plans

FILE=BASE/"econ_cuts.json"


def restrictions(case):
    cohort_sizes=Counter(g for _,g,_ in cohort(case["pair_share"]))
    capacities=resources(case["policy"])[1]
    costs={"reg:"+k:v for k,v in capacities.items()}
    rows={}
    for group,n in sorted(cohort_sizes.items()):
        label="group:"+"+".join(group)
        costs[label]=n
        routes,_=eligible(group,case["gap"],case["policy"])
        rows[label]=[tuple("reg:"+k for k in keys) for keys,_ in routes.values()]
    return costs, rows


def bound(costs,rows,proof):
    denominator=proof["scale"]
    weights=proof["weights"]
    if (type(denominator) is not int or denominator<=0 or type(weights) is not dict or
            not set(weights)<=set(costs) or any(type(v) is not int or v<=0 for v in weights.values())):
        raise ValueError("Invalid seat certificate")
    for group,routes in rows.items():
        for resource_set in routes:
            if weights.get(group,0)+sum(weights.get(k,0) for k in resource_set) < denominator:
                raise ValueError("Unpriced feasible choice for "+group)
    # Every completed person consumes at least one scaled unit in these rows.
    num=sum(costs[k]*v for k,v in weights.items())
    return num//denominator


def generate(costs,rows):
    from ortools.linear_solver import pywraplp
    mdl=pywraplp.Solver.CreateSolver("GLOP")
    price={k:mdl.NumVar(0,1,k) for k in costs}
    for group,routes in rows.items():
        for resources_used in routes:
            mdl.Add(price[group]+sum(price[k] for k in resources_used)>=1)
    mdl.Minimize(sum(price[k]*n for k,n in costs.items()))
    mdl.SetTimeLimit(30000)
    if mdl.Solve()!=mdl.OPTIMAL:
        raise ValueError("Seat certificate search did not finish")
    # Round upward where needed, then cover any numerical shortfall via its group.
    scale=1_000_000
    weights={k:max(0,round(x.solution_value()*scale)) for k,x in price.items()}
    for group,routes in rows.items():
        needed=max((scale-sum(weights[k] for k in keys) for keys in routes),default=0)
        weights[group]=max(weights[group],needed)
    return dict(scale=scale,weights={k:v for k,v in weights.items() if v})


def check(plans,archive=None):
    data=validated_plans(plans,full=False)
    out=[]
    for i,(case,item) in enumerate(zip(data["registration"]["inputs"]["grid"],data["cases"],strict=True)):
        costs,rows=restrictions(case)
        proof=generate(costs,rows) if archive is None else archive["cases"][i]["certificate"]
        upper=bound(costs,rows,proof)
        score=item["runs"][0]["score"]
        if score["K"]>upper:
            raise ValueError("Observed assignment exceeds certificate")
        out.append(dict(scenario_id=case["scenario_id"],N=case["N"],K=score["K"],upper=upper,
                     missing_min=case["N"]-upper,gap=upper-score["K"],certificate=proof))
    result=dict(archive=plans["hash"],cases=out)
    if archive is not None and digest(archive)!=digest(result):
        raise ValueError("Wrong certificate or assignment counts")
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("build","verify"))
    parser.add_argument("--plans",type=Path,default=ARCHIVE)
    parser.add_argument("--certificates",type=Path,default=FILE)
    args=parser.parse_args()
    plans=read(args.plans)
    if args.mode=="build":
        result=check(plans)
        save(args.certificates,result)
    result=check(plans,read(args.certificates))
    for c in result["cases"]:
        print(c["scenario_id"],c["N"],c["K"],c["upper"],"gap",c["gap"])


if __name__=="__main__":
    main()
