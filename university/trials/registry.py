"""School split and experiment registry that do not depend on solver outcomes."""
from pathlib import Path
import json
from ..baseline.replay import population
from ..campus.protocol import SPEC,scenarios,digest

ROOT=Path(__file__).parent
DESIGN=json.loads((ROOT/"registry.json").read_text("utf8"))
assert DESIGN["protocol"]==SPEC["protocol"]


def variant(domain):
    return "development" if sum(map(ord,domain))%5 else "transfer"


def schools(split=None):
    return [s["domain"] for s in population() if split is None or variant(s["domain"])==split]


def progress_rows():
    for key in schools():
        yield dict(school_id=key,term=SPEC["term"],scenario_id="profile_experiment",
                   evidence_type="synthetic",run_id=DESIGN["id"]+"-registered",
                   coverage=dict(split=variant(key),config_hash=digest(DESIGN),required=len(list(scenarios()))),
                   status="registered",blocker="not_an_acceptance_dataset",
                   artifact_path="university/trials/registry.json")
    for key,n,mode,k,status,routes,elapsed,hard in json.loads((ROOT/"pilots.json").read_text("utf8"))["tests"]:
        yield dict(school_id=key,term=SPEC["term"],scenario_id="normal",run_id="pilot-"+mode,
                   evidence_type="synthetic",coverage=dict(solver=status,routes=routes),
                   N=n,K=k,hard_violations=hard,runtime_s=elapsed,status="unauditable_pilot",
                   blocker="initial_console_log_no_archived_assignment",
                   artifact_path="university/trials/pilots.json")
