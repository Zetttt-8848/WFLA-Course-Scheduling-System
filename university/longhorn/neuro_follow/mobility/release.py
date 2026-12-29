"""Read-only protected mobility records. All incident counts are inherited."""

from __future__ import annotations

import re

from ....campus.runner import read
from . import BASE, PLAN, digest, require
from .audit import validate
from .study import fingerprint, reference, replay

ARCHIVE = BASE / "results.json"
LINK = "university/longhorn/neuro_follow/mobility/results.json"


def load(path=ARCHIVE, raw=None):
    bundle = read(path)
    payload = bundle["payload"]
    require(bundle["sha256"] == digest(payload), "Changed mobility receipt")
    if path.resolve() == ARCHIVE.resolve():
        require(bundle["sha256"] == (BASE / "snapshot.sha256").read_text("ascii").strip(),
                "Study snapshot differs")
    require(payload["source"] == fingerprint() and payload["pass_95"] is None
            and payload["evidence_type"] == "public_simulation" and payload["study"] == PLAN["version"],
            "Study source changed")
    host = payload["host"]
    require(re.fullmatch("[0-9a-f]{40}", host["revision"]) and
            all(host[k] == PLAN[k] for k in ("workers", "attempts", "seed")), "Execution limits differ")
    panels = payload["panels"]
    for inputs, record in zip(reference(), panels, strict=True):
        validate(*inputs[1:], record)
        if raw is not None:
            replay(raw, *inputs, record)
            print("Replayed", record["key"], flush=True)
    return panels


def rows(panel):
    edition, rotation, margin = panel["key"]
    for receipt in panel["cells"]:
        data, audit = receipt["analysis"], receipt["audit"]
        n, k, q = data["N"], data["K"], receipt["q"]
        timely = (panel["preparation_s"] <= PLAN["preparation_s"] and panel["peak_mib"] <= PLAN["memory_mib"]
                  and receipt["elapsed"] <= PLAN["cohort_s"])
        gap = receipt["upper"] - data["extra"]
        coverage = dict(net_quota=q, previous_service=k-data["extra"], earlier_incident_totals=True,
                        headroom=receipt["headroom"], primary_upper=audit["coverage_upper"],
                        additional=data["extra"], upper_additional=receipt["upper"], gap=gap,
                        timely=timely, closed=bool(timely and gap == 0), threshold_met=bool(timely and 100*k >= 95*n),
                        retained=data["retained"], both=data["both"], old_first=data["old_first"],
                        newly_assigned_total=data["old_first"]+data["extra"], still_waiting=data["waiting"],
                        earlier_unresolved=data["unresolved"], moved_unaffected=data["moved_unaffected"],
                        moved_recovered=data["moved_recovered"], moved_first_service=data["moved_first_service"],
                        switched_numbers=data["switches"], changed_teaching_periods=audit["held"]["modified_periods"],
                        seats_verified=None, event_authorizations=None, cp=receipt["log"]["cp"], lp=receipt["log"]["lp"],
                        external_pairs=audit["held"]["external_component_pair_days"], preparation_s=panel["preparation_s"])
        yield dict(school_id=PLAN["school_id"], term=PLAN["term"], run_id=PLAN["version"],
                    scenario_id=f"neuro-mobility-{edition}-{rotation}-walk{margin:02}-n{n:03}-q{q:02}",
                    evidence_type="public_simulation", pass_95=None, N=n, K=k, affected=data["affected"],
                    recovered=data["recovered"], newly_unserved=data["newly_unserved"],
                    hard_violations=audit["hard_violations"], student_load_p95=270 if k else None,
                    instructor_load_p95=None, runtime_s=receipt["elapsed"], coverage=coverage,
                    status="simulation_checked" if timely else "simulation_over_budget",
                    blocker="conditional_quota_no_authorized_registration_or_event_seats", artifact_path=LINK)
