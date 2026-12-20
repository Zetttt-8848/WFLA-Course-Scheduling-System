"""Consolidate milestone records without interpreting missing observations as zero."""
import argparse
import json
from pathlib import Path
from .baseline.replay import population
from .policies import progress_rows as calendars
from .campus.protocol import scenarios, SPEC
from .inventory import progress_rows as populations
from .campus.proofs import progress_rows as counterexamples
from .campus.comparison import progress_rows as load_contrasts
from .campus.incidents import progress_rows as minority_test
from .pathways import progress_rows as study_plans
from .trials.registry import progress_rows as trial_registry
from .census.populations import progress_rows as campus_sources
from .observations.review import progress_rows as timed_evidence
from .policies.travel import progress_rows as travel_evidence

BASE = Path(__file__).resolve().parent
HEADERS = ("school_id term scenario_id run_id evidence_type coverage N K hard_violations pass_95 "
           "student_load_p95 instructor_load_p95 affected recovered newly_unserved runtime_s status "
           "blocker artifact_path").split()


def row(**values):
    return {**dict.fromkeys(HEADERS), **values}


def historic():
    for s in population():
        yield row(school_id=s["domain"],term="2026-fall",scenario_id="legacy_inventory",
                  run_id="2026-12-19",evidence_type="real_partial", coverage={
                      "paths":len(s["majors"]), "time_examples":len(s["blocks"])},
                  status="reference_only",blocker="no_university_demand",
                  artifact_path="university/baseline/schools.json")


def records():
    yield from historic()
    for raw in calendars():
        yield row(**{**raw, "run_id":raw["run_id"]+"-scheduling-2"})
    for raw in populations():
        yield row(**raw)
    for raw in study_plans():
        yield row(**raw)
    for raw in trial_registry():
        yield row(**raw)
    for raw in campus_sources():
        yield row(**raw)
    for raw in timed_evidence():
        yield row(**raw)
    for raw in travel_evidence():
        yield row(**raw)
    for raw in counterexamples():
        yield row(**raw)
    for raw in load_contrasts():
        yield row(**raw)
    for raw in minority_test():
        yield row(**raw)
    # The target population is a research question, never a synthetic denominator.
    for s in population():
        for scenario in scenarios():
            yield row(school_id=s["domain"], term=SPEC["term"], scenario_id=scenario,
                      run_id="evidence-gap-v1", evidence_type="real_full", status="unverified",
                      blocker="unsealed_term_no_complete_requests_staff_rooms_or_seats",
                      artifact_path="university/campus/PROTOCOL.md")
    folder = BASE / "records"
    for file in sorted(folder.glob("*.jsonl")):
        for value in file.read_text(encoding="utf8").splitlines():
            yield row(**json.loads(value))


def render():
    seen = set()
    lines = []
    for item in records():
        key = tuple(item[k] for k in HEADERS[:5])
        if key in seen or not all(key):
            raise ValueError(f"Incomplete or duplicate run {key}")
        seen.add(key)
        lines.append(json.dumps(item, ensure_ascii=False, separators=(",",":")))
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    path = BASE / "progress.jsonl"
    output = render()
    if parser.parse_args().check:
        if path.read_text("utf8") != output:
            parser.error("Run python -m university.progress to update the ledger")
    else:
        path.write_text(output, encoding="utf8", newline="\n")
    print(len(output.splitlines()), "rows")
