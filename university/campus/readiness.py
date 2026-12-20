"""Verify hypothetical marginal seats separately from enrollment and achieved coverage."""
from __future__ import annotations
from copy import deepcopy
from .audit import audit
from .protocol import cohort,digest
from .schema import Invalid


def check_packages(d,plan,spare,*,preserve=()):
    """Never interpret a spare package as an additional student served in the study."""
    if d["evidence_type"] not in ("synthetic","public_simulation"):
        raise Invalid("A hypothetical marginal cohort must not be added to observed enrollment")
    original=audit(d,plan)
    if not original["valid"]:
        raise Invalid("An independently valid allocation is required before any probes")
    people=cohort(d)[0]
    if not set(spare)<=people.keys():
        raise Invalid("Missing representative")
    groups=set()
    ledger=deepcopy(d)
    result=deepcopy(plan)
    for i,sid in enumerate(sorted(spare)):
        new="test-extra-"+str(i)
        if new in people:
            raise Invalid("Not a fresh identifier")
        rec={k:v for k,v in people[sid].items() if k!="id"}
        key=digest([rec,sid in preserve])
        if key in groups:
            raise Invalid("Repeated marginal group")
        groups.add(key)
        ledger["students"].append(dict(rec,id=new))
        result["assignments"][new]=spare[sid]
    if ledger["population"].get("enrolled_count") is not None:
        ledger["population"]["enrolled_count"]+=len(spare)
    result["input_hash"]=digest(ledger)
    expanded=audit(ledger,result)
    if (not expanded["valid"] or expanded["N"]!=original["N"]+len(spare) or
            expanded["K"]!=original["K"]+len(spare) or any(
                expanded["outcomes"][k]!=v for k,v in original["outcomes"].items())):
        raise Invalid("Extra packages collide, are incomplete, or displace an existing allocation")
    return dict(simultaneous_probes=len(spare),baseline_N=original["N"],baseline_K=original["K"],
                audit_hash=digest(expanded),probe_hash=digest(spare))
