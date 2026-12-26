"""Register changes to room choice separately from additional instructional seat permissions."""
from .grid import BASE,DESIGN,cases
from ..campus.runner import read
from ..campus.protocol import digest

SPEC=read(BASE/"rooms.json")


def steps(c):
    bg=DESIGN["background"][c["background"]]["ise382"]
    n=c["cohort"]
    return dict(original_capacity=0,threshold_budget=max(0,(95*n+99)//100+bg-40),
                complete_budget=max(0,n+bg-40))


def panels():
    for c in cases():
        bounds=steps(c)
        if list(bounds)!=SPEC["experiments"] or SPEC["source"]!=DESIGN["id"]:
            raise ValueError("Check the registration before changing the grid")
        for d in sorted(set(bounds.values())):
            yield dict(source=c,increment=d,policies=[k for k,x in bounds.items() if x==d],
                       scenario_id=c["scenario_id"]+f"-room-{d}")


def progress_rows():
    for row in panels():
        for method in SPEC["methods"]:
            what="no_extra_seats" if not row["increment"] else "hypothetical_enrollment_cap_increase"
            yield dict(school_id=DESIGN["school_id"],term=DESIGN["term"],scenario_id=row["scenario_id"],
                       run_id=SPEC["id"]+"-registered-"+method,evidence_type=SPEC["evidence"],
                       N=row["source"]["N"],coverage=dict(**row,study=digest(SPEC),method=method),
                       status="registered",blocker="unconfirmed_room_permission_"+what,
                       artifact_path="university/viterbi/rooms.json")
