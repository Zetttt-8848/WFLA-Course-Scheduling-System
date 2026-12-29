"""Can a fractional coloring certificate raise the slot requirement?"""
from __future__ import annotations

from math import comb
import sys
from time import monotonic_ns, monotonic
from . import projection, weights as w, weight_check as independent
from .audit import ensure, fingerprint
from .study import HERE, SCOPES, read

SPEC=read(HERE/"fractional.json")
ARCHIVE=HERE/"weight-results.json"
FILES=("fractional.json","weights.py","weight_check.py","weight_study.py")
SECONDS=90
SEED=260904
SIZES=(48,72,96,144)


def cases():
    for scope in SCOPES:
        for rule in ("anchored","core"):
            for k in SIZES:
                yield dict(scope=scope,rule=rule,count=k)


def interval(scope):
    return SPEC["basis"]["intervals"][SCOPES.index(scope)]


def execute(g,ref,basis,case, *, start=None,record=None):
    def cutoff(seconds):
        if record is not None or start is None:
            return None
        return monotonic()+seconds-(monotonic_ns()-start)/1e9

    def cap(key):
        if record and record["proof"][key]["stop"]=="wall":
            return record["proof"][key]["nodes"]
        return w.FINAL_LIMIT

    def match_stop(res,key):
        if record and record["proof"][key]["stop"]=="wall":
            ensure(res["stop"]=="nodes" and res["nodes"]==cap(key),"Missed deterministic stop")
            res["stop"]="wall"

    low,high=interval(case["scope"])
    ensure(len(basis)==low,"Wrong starting lower bound")
    ids=w.choose(g,basis,case["rule"],case["count"])
    matrix=w.masks(g,ids)
    prices,master=w.restricted(matrix,deadline=cutoff(48),replay=record["master"] if record else None)
    starter=max(w.greedy_sets(matrix,prices),key=lambda group:(sum(prices[i] for i in w.members(group)),-group))
    found,one=w.price(matrix,prices,cap("pricing"),initial=starter,deadline=cutoff(64))
    match_stop(one,"pricing")
    proof=independent.certify(ref,ids,prices,case["rule"],basis,tuple(w.members(found)),one,
                              cap("verifier"),deadline=cutoff(86),upper_limit=high)
    match_stop(proof["verifier"],"verifier")
    ensure(proof["edges"]*2==sum(x.bit_count() for x in matrix),"Different induced graph")
    return dict(master=master,proof=proof,interval=[max(low,proof["ceiling"]),high])


def check(result,case):
    m,p=result["master"],result["proof"]
    n=case["count"]
    low,high=interval(case["scope"])
    ensure(n in SIZES and case["rule"] in ("anchored","core"),"Unexpected grid")
    a,b=p["pricing"],p["verifier"]
    for v in (p["support"],p["weights"],m["trace"]):
        ensure(len(v)==64 and all(ch in "0123456789abcdef" for ch in v),"Invalid fingerprint")
    ensure(1<=m["rounds"]<=w.MASTER_STEPS and n<=m["initial_rows"]<=m["final_rows"]
           and 0<=m["last_nodes"]<=m["max_visit"]<=w.PER_PRICE
           and m["max_visit"]<=m["nodes"]<=w.PRICE_LIMIT
           and m["stop"] in ("pricing_nodes","pricing_wall","nodes","wall","master_unresolved",
                              "rounds","no_found_violation","stalled"),"Master limits")
    ensure(p["prior"]==low and all(type(p[k]) is int for k in
           ("prior","W","B","attained","ceiling","positive","edges","improvement"))
           and 1<=p["positive"]<=n and 0<p["W"]<=p["positive"]*w.SCALE
           and 0<=p["edges"]<=comb(n,2),"Inconsistent support")
    for v in (a,b):
        ensure(all(type(v[k]) is int for k in ("lower","upper","nodes"))
               and 0<=v["nodes"]<=w.FINAL_LIMIT and 0<=v["lower"]<=v["upper"]<=p["W"]
               and v["exact"] is (v["lower"]==v["upper"]) and v["stop"] in (None,"nodes","wall")
               and (v["stop"] or v["exact"]),"Invalid pricing record")
    ensure(m["nodes"]+a["nodes"]+b["nodes"]<=10_000_000 and
           0<p["attained"]==max(a["lower"],b["lower"])<=min(a["upper"],b["upper"]) and
           p["B"]==max(a["upper"],b["upper"]) and p["exact"] is (p["attained"]==p["B"])
           and (p["ceiling"]-1)*p["B"]<p["W"]<=p["ceiling"]*p["B"]
           and p["ceiling"]<=high and p["improvement"]==max(0,p["ceiling"]-low)
           and result["interval"]==[low+p["improvement"],high],"Weight proof disagrees")


def summary(result):
    p=result["proof"]
    return dict(bound=p["ceiling"],exact=p["exact"],rounds=result["master"]["rounds"])


if __name__=="__main__":
    projection.main(sys.modules[__name__])
