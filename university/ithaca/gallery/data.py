"""Display only aggregate comparisons, with a separate margin check for every interactive view."""
from __future__ import annotations

from ..audit import ensure, fingerprint
from ..release import BANDS, LIMITS, OBSERVED, COMPARISON, SCOPES, index, load as initial
from ..second import limits, load as resolution, OBSERVED as UPDATED


def pack(old,new,diff):
    cells={}
    for label in ("any",*BANDS):
        left,right = [(r["totals"] if label=="any" else r["by_load"][label]) for r in (old,new)]
        cells[label] = dict(**diff[label], pairs=[left["weighted"],right["weighted"]])
        ensure(left["people"] == right["people"] == diff[label]["people"] and
               [left["affected"],right["affected"]] == [diff[label]["prior"],diff[label]["after"]],
               "No exact pairing")
    return cells


def build():
    first, comparisons = initial()
    second = resolution()
    by = index(first)
    charts = {}
    for scope in SCOPES:
        graph = first["graphs"][scope]["counts"]
        results = {}
        for n in LIMITS:
            item = comparisons["between_objectives"][f"{scope}/{n}"]
            src = [by[scope,"limited",k,n]["result"] for k in ("pairs","people")]
            results[str(n)] = pack(*src,item)
        probes = []
        for r in second["results"]:
            case = r["case"]
            if case["scope"] != scope or case["slots"] is None:
                continue
            ensure(not r["error"] and r["in_time"],"A result needs a separate timing label")
            details = r["result"]
            v = details["result"]
            baseline = details["initial"]
            improved = details["repaired"]
            probes.append(dict(slots=case["slots"],occupied=v["occupied"],people=v["totals"]["affected"],
                               clear=details["status"]=="clear", edges=v["edges"],before=baseline["affected"],
                               gained=v["totals"]["gained"],lost=v["totals"]["lost"],
                               initialEdges=baseline["edges"],stop=details["repair"]["stop"],
                               steps=details["repair"]["moves"],peak=v["peak"],unbalanced=improved["peak"],
                               peakFloor=details["arithmetic"]["peak"],even=details["dispersion_exact"],
                               registrations=v["occupancy"],classes=v["simultaneous"],
                               ms=round(r["elapsed_ns"]/1e6)))
        lo,hi = limits(second,scope)
        charts[scope]=dict(population=graph,paired=results,probes=probes,lower=lo,upper=hi)
    doc = dict(schema="enrollment-comparisons-1",evidence_type="public_simulation",N=None,K=None,
               hard_violations=None,pass_95=None, provenance=dict(first=OBSERVED,comparison=COMPARISON,
               second=UPDATED),budgets=list(LIMITS),groups=["any",*BANDS],graphs=charts,
               removal=comparisons["without_other_levels"])
    verify(doc)
    return doc


def check_flow(r):
    n,a,b,g,l = [r[k] for k in ("people","prior","after","gained","lost")]
    ensure(all(type(v) is int and v>=0 for v in (n,a,b,g,l)) and a-g == b-l >= 0 and a+l <= n,
           "Invalid comparison of the same people")
    return {"shared":a-g, "changed":g+l, "always_clear":n-a-l, "net":g-l}


def margins(groups):
    for r in groups.values():
        check_flow(r)
    for key in ("people","prior","after","gained","lost"):
        ensure(sum(groups[label][key] for label in BANDS)==groups["any"][key],
               "All and subgroup margins differ")


def verify(doc):
    ensure(doc["provenance"]==dict(first=OBSERVED,comparison=COMPARISON,second=UPDATED) and
           all(doc[k] is None for k in ("N","K","hard_violations","pass_95"))
           and doc["evidence_type"]=="public_simulation" and list(LIMITS)==doc["budgets"]
           and ["any", *BANDS]==doc["groups"] and set(doc["graphs"])==set(SCOPES),
           "Display must cite all three matching releases")
    for scope,source in doc["graphs"].items():
        pop = source["population"]
        ensure(set(source["paired"])=={str(n) for n in LIMITS} and source["lower"]<=source["upper"],
               "Missing budget")
        for n,cells in source["paired"].items():
            margins(cells)
            ensure(cells["any"]["people"]==pop["people"] and set(cells)==set(doc["groups"]),
                   "Missing participants")
            for r in cells.values():
                ensure(r["pairs"][0]>=r["prior"] and r["pairs"][1]>=r["after"],"Invalid weights")
            for i in (0,1):
                ensure(sum(cells[b]["pairs"][i] for b in BANDS)==cells["any"]["pairs"][i],
                       "Weights differ")
        ensure(len(source["probes"])==len({x["slots"] for x in source["probes"]})==13,
               "Missing second-stage search")
        for p in source["probes"]:
            ensure(p["clear"] == (p["people"]==0) == (p["edges"]==0)
                   and p["before"]-p["gained"]+p["lost"]==p["people"]
                   and p["slots"]==len(p["registrations"])==len(p["classes"])
                   and sum(p["registrations"])==pop["registrations"]
                   and sum(p["classes"])==pop["classes"]
                   and p["peak"]==max(p["registrations"])>=p["peakFloor"]
                   and p["unbalanced"]>=p["peak"]
                   and (not p["clear"] or p["occupied"]>=source["upper"]),
                   "Separation table drift")
    ensure(set(doc["removal"])=={f"{m}/{n}" for n in LIMITS for m in ("greedy","pairs","people")},
           "Missing group-only comparison")
    for name,cells in doc["removal"].items():
        margins(cells)
        method,n = name.split("/")
        if method in ("pairs","people"):
            side = "prior" if method=="pairs" else "after"
            for key,r in cells.items():
                sample = doc["graphs"]["bracket"]["paired"][n][key]
                ensure(sample[side]==r["after"] and sample["people"]==r["people"],
                       "Different people in the smaller comparison")
    return fingerprint(doc)
