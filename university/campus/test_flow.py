"""Compare path multiplicities, service priorities and independently audited witnesses."""
from collections import Counter, defaultdict
from random import Random
import pytest
from ortools.sat.python import cp_model

from .audit import audit
from .choices import Instance
from .fixtures import (joint_demo,capacity_demo,cross_listed,concentration,registration_demo,
                       registration_budget,system,course,building,staff,section,option,person)
from .flow import Compiler
from .protocol import digest
from .solver import solve


def compare_paths(inst,uid,**options):
    expected=Counter((digest(r.allocation),r.complete,r.required,r.preferred)
                     for r in inst.routes(uid,**options))
    model=cp_model.CpModel()
    allowed={k:model.new_bool_var("offered") for k in inst.placements}
    network=Compiler(inst,model,allowed,defaultdict(list),50000).compile([uid],**options)
    assert network.paths==sum(expected.values())
    measured=Counter()
    scores=[{x.index for x in seq} for seq in (network.complete,network.required,network.preferred)]

    def walk(k,node,allocation,total):
        if k==len(network.layers):
            if network.layers or network.paths:
                measured[digest(allocation),*total]+=1
            return
        for x,i,j,key,selection in network.layers[k]:
            if i==node:
                new=allocation
                if selection:
                    new={**allocation,key:[*allocation.get(key,[]),selection]}
                walk(k+1,j,new,[v+(x.index in group) for v,group in zip(total,scores)])
    walk(0,0,{},[0,0,0])
    assert measured==expected


def compare_solvers(d,**kwargs):
    values=[]
    for strategy in ("flow","coverage","physical"):
        run=solve(d,mode=strategy,retain=True,**kwargs)
        assert run["status"] in ("OPTIMAL","INFEASIBLE")
        if run["plan"] is not None:
            checked=audit(d,run["plan"])
            assert checked["valid"]
            # If no student can possibly earn a unit, a strategy may omit a zero stage.
            values.append((checked["K"],{s["name"]:s["value"] for s in run["stages"] if s["value"]}))
        else:
            values.append(None)
    assert values[0]==values[1]==values[2]


@pytest.mark.parametrize("create",[capacity_demo,joint_demo,cross_listed,concentration,registration_demo,
    lambda:registration_budget(2),lambda:registration_budget(redistribute=True)])
def test_constructive_and_lexicographic_equivalence(create):
    d=create()
    compare_solvers(d)
    inst=Instance(d)
    for members in inst.groups():
        compare_paths(inst,members[0])
        compare_paths(inst,members[0],partial=False)


def random_instance(seed):
    rng=Random(seed)
    d=system("diagram",3)
    ids=list("ABCDE")
    for s in ids:
        alt=[k for k in ids if k!=s]
        extra={}
        if s=="A":
            extra.update(aliases=["X"])
        if rng.random()<.65:
            extra["corequisite_groups"]=[dict(courses=rng.sample(alt,2),count=rng.choice([1,2]))]
        if rng.random()<.3:
            extra["corequisites"]=[rng.choice(alt)]
        if rng.random()<.35:
            extra["excludes"]=[rng.choice(alt)]
        d["courses"].append(course(s,credits=rng.choice([1,2,3]),**extra))
        d["rooms"].append(building(s,3,building="West" if s in "AC" else "East"))
        d["teachers"].append(staff(s,[s]))
        for j,t in enumerate(rng.sample(sorted(d["patterns"]),2)):
            d["sections"].append(section(s+str(j),s,[option("slot",t,s,s,rng.choice([1,2]))]))
    d["travel"]={"West":{"East":15},"East":{"West":0}}
    for i in range(3):
        p=person("P"+str(i),[],min_credits=rng.randrange(2,6),max_credits=8)
        for j in range(3):
            names=rng.sample(ids+["X"],rng.choice([1,2,3]))
            p["requests"].append(dict(id=str(j),courses=names,count=rng.randint(1,min(2,len(names))),
                                      primary=names[-1:],mandatory=bool(j%2)))
        if i==0:
            p["atomic_requests"]=[dict(id=str(j),requests=[str(j),"1"],source="frozen") for j in (0,2)]
        if i==1 and seed%3==0:
            p["locked_sections"]=["B1"]
        if i==2:
            p["graduating"]=True
        d["students"].append(p)
    return d


def test_cumulative_rules_against_enumeration():
    for seed in range(40):
        d=random_instance(seed)
        inst=Instance(d)
        for uid in inst.people:
            compare_paths(inst,uid,partial=seed%3!=1,must_complete=seed%7==4)
        if seed<13:
            compare_solvers(d)


def test_locked_assignments_minimums_and_incident_matching():
    d=registration_budget(redistribute=True)
    before=solve(d,mode="published")["plan"]
    inst=Instance(d,before=before,locked_people=set(before["assignments"]))
    for members in inst.groups():
        compare_paths(inst,members[0])
    compare_solvers(d,before=before,match_before=True,affected=set(before["assignments"]),change_ceiling=2)
    compare_solvers(d,before=before,match_before=True,carry_mandatory=True)
    fixed=solve(d,mode="flow",before=before,locked_people=set(before["assignments"]))
    assert fixed["plan"]["assignments"]==before["assignments"]


def test_absent_requirements_and_budget_exhaustion():
    d=concentration(2)
    d["students"][0]["incomplete"]=True
    run=solve(d,mode="flow",max_routes=1)
    assert run["plan"] is None and run["status"]=="UNKNOWN" and "budget" in run["limit_reason"]
    compare_solvers(d)
    inst=Instance(d)
    for uid in inst.people:
        compare_paths(inst,uid)
    d["students"][0]["protected"]=True
    assert solve(d,mode="flow")["status"]=="INFEASIBLE"
