"""Audit a sparse change against a fully reconstructed protected timetable, without a solver."""
from __future__ import annotations

from collections import Counter,defaultdict
from fractions import Fraction
from math import isfinite

from ..campus.protocol import digest
from .econ_check import eligible,inspect,resources
from .econ_grid import evidence,cohort
from .econ_run import decode
from .econ_follow import CANCEL as CFG


def percentile(hist,total,percent=95):
    need=(total*percent+99)//100
    if total<1 or sum(hist.values())!=total or any(v<0 for v in hist.values()):
        raise ValueError("Missing or negative load count")
    for cost in sorted(hist):
        need-=hist[cost]
        if need<=0:
            return cost


def group_name(x):
    return "+".join(x)


def criteria(score,elapsed):
    if type(elapsed) not in (float,int) or not isfinite(elapsed) or elapsed<0:
        raise ValueError("Incorrect timing")
    target=CFG["targets"]
    timely=elapsed<=target["policy_wall_seconds"]
    harmed=score["affected"]
    recovered=score["recovered"]
    recovery=(100*recovered>=target["recovery_pct"]*harmed) if harmed else None
    stable=(score["new_losses"]<=target["max_unrelated_lost"] and
            100*score["unrelated_moved"]<=target["max_unrelated_move_pct"]*score["unaffected"])
    overall=100*score["K"]>=target["overall_pct"]*score["N"]
    return dict(timely=timely,recovery_95=recovery,stable=stable,overall_95=overall,
                incident_target=(timely and stable and recovery) if harmed else None,
                combined_target=(timely and stable and recovery and overall) if harmed else None)


class Replay:
    def __init__(self,case,source):
        self.case=case
        self.plan=decode(source["plan"],case["N"])
        score,self.people,self.use=inspect(case,self.plan)
        if digest(score)!=digest(source["score"]):
            raise ValueError("Original timetable invalid")
        self.score=score
        self.caps=resources(case["policy"])[1]
        self.labels=evidence()[0]
        self.cohort=cohort(case["pair_share"])
        self.N=Counter(g for _,g,_ in self.cohort)
        self.K={tuple(r["courses"]):r["K"] for r in score["groups"]}
        self.affected=defaultdict(set)
        self.routes={g:eligible(g,case["gap"],case["policy"])[0] for g in self.N}
        self.peaks=Counter(x["peak"] for x in self.people.values())
        self.keys=tuple(sorted(next(iter(self.people.values()))))
        for i,label in enumerate(self.plan):
            if label:
                for k in label.split("+"):
                    if self.labels[k]["component"]=="DIS":
                        self.affected[k].add(i)
        if score["teaching"]["gaps"]["missing_credit_label"]!=sum(r["component"]=="DIS" for r in self.labels.values()):
            raise ValueError("Need a new staff check for this release")
        from ..policies import berkeley_staff
        if any(x["staff_keys"] for x in berkeley_staff.credits() if x["pool"]=="econ"
               and x["ccn"] in self.labels and self.labels[x["ccn"]]["component"]=="DIS"):
            raise ValueError("Recalculate affected staff if discussion tags become available")

    def materialize(self,patch):
        out=self.plan.copy()
        for i,route in patch.items():
            out[i]=route
        return out

    def inspect(self,ccn,policy,patch,*,details=False):
        if (policy not in CFG["methods"] or not self.labels.get(ccn,{}).get("component")=="DIS"
                or type(patch) is not dict):
            raise ValueError("Not a registered cancellation")
        hit=self.affected[ccn]
        if not set(patch).issuperset(hit) or (policy!="global" and set(patch)!=hit):
            raise ValueError("Wrong impacted group or movement outside permitted scope")
        if policy=="withdrawn" and any(patch.values()):
            raise ValueError("Withdrawal used a replacement")
        peaks=self.peaks.copy()
        use=self.use.copy()
        complete=self.K.copy()
        moved=newly_served=recovered=changed_components=0
        new_losses=0
        differences=defaultdict(list)
        for i,new in sorted(patch.items()):
            if (type(i) is not int or not 0<=i<len(self.plan) or type(new) is not str or new==self.plan[i]):
                raise ValueError("Invalid delta or redundant person")
            sid,g,_=self.cohort[i]
            prior=self.plan[i]
            if prior:
                old_keys,before=self.routes[g][prior]
                use.subtract(old_keys)
                peaks[before["peak"]]-=1
                complete[g]-=1
                if i not in hit:
                    new_losses+=int(not new)
                    moved+=int(bool(new))
            if not new:
                continue
            if new not in self.routes[g]:
                raise ValueError("Invalid entire course package for "+sid)
            keys,after=self.routes[g][new]
            if ccn in keys:
                raise ValueError("Canceled class reused by "+sid)
            use.update(keys)
            peaks[after["peak"]]+=1
            complete[g]+=1
            recovered+=int(i in hit)
            newly_served+=int(not prior)
            if prior:
                changed_components+=sum(a!=b for a,b in zip(prior.split("+"),new.split("+"),strict=True))
                for k in self.keys:
                    differences[k].append(after[k]-before[k])
        if (new_losses or use[ccn] or any(k not in self.caps or n<0 or n>self.caps[k] for k,n in use.items())):
            raise ValueError("Unrelated loss or seat count violation")
        total=sum(complete.values())
        if (total!=self.score["K"]-len(hit)+recovered+newly_served or total>self.score["K"] or
               any(not 0<=complete[g]<=n for g,n in self.N.items())):
            raise ValueError("Change contradicts the original seat proof")
        worst=min(sorted(self.N),key=lambda g:Fraction(complete[g],self.N[g]))
        # Everyone not in patch has exactly the original route and a paired delta of zero.
        common=self.score["K"]-len(hit)+recovered
        pairs={k:[sum(v<0 for v in differences[k]),sum(v>0 for v in differences[k]),sum(differences[k])]
               for k in self.keys}
        group_rows=[(group_name(g),n,complete[g],self.K[g]) for g,n in sorted(self.N.items())]
        summary=dict(N=self.case["N"],K=total,affected=len(hit),recovered=recovered,
                  unaffected=self.score["K"]-len(hit),unrelated_moved=moved,new_losses=new_losses,
                  new_complete=newly_served,remaining=len(hit)-recovered,modified_components=changed_components,
                  below=sum(100*complete[g]<95*n for g,n in self.N.items()),
                  worst=group_name(worst),worst_N=self.N[worst],worst_K=complete[worst],
                  common=common,paired=pairs,student_p95=percentile(peaks,total),
                  instructor_p95=self.score["teaching"]["workload"]["peak"]["p95"],hard_violations=0,
                  group_hash=digest(group_rows),assignment_hash=digest(self.materialize(patch)))
        if details:
            return summary,group_rows,use
        return summary
