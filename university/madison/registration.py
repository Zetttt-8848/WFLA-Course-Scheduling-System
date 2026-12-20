"""Freeze local development units before running any allocation."""
from pathlib import Path
from ..campus.protocol import digest, SPEC
from ..catalogs.model import read_json
from ..census.faculty_detail.extension.wisconsin_figs import templates
from ..policies import load_profiles
from ..policies.offerings import rooms

ROOT=Path(__file__).parent
DESIGN=read_json(ROOT/"design.json")
SCHOOL=DESIGN["school_id"]


def inputs():
    groups=list(templates())
    facility=list(rooms(SCHOOL))
    profile=load_profiles()[SCHOOL]
    data={"templates":groups,"rooms":facility,"profile":profile,"protocol":SPEC}
    if {k:digest(v) for k,v in data.items()}!=DESIGN["hashes"]:
        raise ValueError("Review timing, facilities or assessment policy before another experiment")
    return groups,facility,profile


def cases():
    return [dict(zip(DESIGN["dimensions"],v,strict=True)) for v in DESIGN["cases"]]


def arms(case):
    out=list(DESIGN["solvers"])
    extra=DESIGN["sensitivity"]
    if case["id"] in extra["cases"]:
        out.extend([extra["solver"],*ws] for ws in extra["weights"])
    return out


def progress_rows():
    groups,facility,_=inputs()
    n=len(groups)
    for case in cases():
        yield dict(school_id=SCHOOL,term=DESIGN["term"],scenario_id="fig-"+case["id"],
                   run_id=DESIGN["version"]+"-registered",evidence_type=DESIGN["evidence_type"],
                   coverage=dict(groups=n,requests=sum(1 for g in groups for s in g["slots"]
                            if s["required"] or case["optional"]=="all")*case["each"],conditions=case,
                            listed_rooms=len(facility),trial_arms=len(arms(case)),design_sha256=digest(DESIGN)),
                   N=n*case["each"],status="registered",
                   blocker="fig_subset_only_no_enrollment_or_staff_authority",
                   artifact_path="university/madison/design.json")
