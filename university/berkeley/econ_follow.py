"""Freeze each post-v1 comparison before execution. A cancellation manifest covers every CCN."""
from ..campus.protocol import digest
from ..campus.runner import read
from .econ_grid import BASE,evidence
from .econ_run import ARCHIVE,validate,decode

PROTECTION=read(BASE/"protection.json")
CANCEL=read(BASE/"cancel.json")


def discussions():
    return sorted(k for k,x in evidence()[0].items() if x["component"]=="DIS")


def grid(archive):
    if archive["hash"]!=PROTECTION["prior"] or archive["hash"]!=CANCEL["prior"]:
        raise ValueError("Unexpected experiment baseline")
    payload=validate(archive,full=False)
    for case,item in zip(payload["registration"]["inputs"]["grid"],payload["cases"],strict=True):
        runs={r["method"]:r for r in item["runs"]}
        for key in ("balance","protected"):
            plan=decode(runs[key]["plan"],case["N"])
            if digest(plan)!=runs[key]["score"]["assignment_hash"]:
                raise ValueError("Changed start")
        yield case,runs


def progress_rows():
    keys=discussions()
    for case,runs in grid(read(ARCHIVE)):
        for spec,prior,filename in [(PROTECTION,"balance","protection.json"),(CANCEL,"protected","cancel.json")]:
            plan=decode(runs[prior]["plan"],case["N"])
            data=dict(start=digest(plan),prior_method=prior,protocol=digest(spec),roster=case["roster_hash"])
            if prior=="balance":
                data.update(guard_objectives=spec["tests"])
            else:
                counts={k:0 for k in keys}
                for row in plan:
                    for k in row.split("+"):
                        if k in counts:
                            counts[k]+=1
                data.update(closures=keys,counts=counts,methods=spec["methods"])
            yield dict(school_id=spec["school_id"],term=spec["term"],scenario_id=case["scenario_id"],
                      run_id=spec["version"]+"-registered",evidence_type=spec["evidence_type"],
                      N=case["N"],coverage=data,status="registered",blocker="public_data_generated_identity",
                      artifact_path="university/berkeley/"+filename)
