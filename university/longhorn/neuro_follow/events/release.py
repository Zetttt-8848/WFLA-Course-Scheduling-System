"""Portable replay for screened service, recovery and conditional cut evidence."""

from __future__ import annotations

import re

from ....berkeley.econ_check import distribution
from ....campus.runner import read
from ..review import expand, metrics
from . import BASE, PLAN, STAGES, digest, require
from .review import validate
from .study import fingerprint, reference, replay

ARCHIVE = BASE / "results.json"
LINK = "university/longhorn/neuro_follow/events/results.json"


def load(path=ARCHIVE, raw=None):
    bundle = read(path)
    record = bundle["payload"]
    require(bundle["sha256"] == digest(record), "Changed results")
    if path.resolve() == ARCHIVE.resolve():
        require(bundle["sha256"] == (BASE / "snapshot.sha256").read_text("ascii").strip(),
                "Review snapshot changed")
    require(record["study"] == PLAN["version"] and record["evidence_type"] == "public_simulation"
            and record["pass_95"] is None and record["source"] == fingerprint(), "Unregistered comparison")
    host = record["host"]
    require(re.fullmatch("[0-9a-f]{40}", host["revision"])
            and all(host[k] == PLAN[k] for k in ("workers", "attempts", "seed")),
            "Missing execution limits")
    panels = record["panels"]
    for (parent, prior), panel in zip(reference(), panels, strict=True):
        validate(parent, prior, panel)
        if raw is not None:
            replay(raw, parent, prior, panel)
            print("Replayed dated service and both clock sets", panel["key"], flush=True)
    return panels


def timely(panel, cell):
    return (panel["preparation_s"] <= PLAN["preparation_s"] and cell["elapsed"] <= PLAN["cohort_s"]
            and panel["peak_mib"] <= PLAN["memory_mib"]
            and all(not r["log"]["expired"] for r in cell["stages"].values()))


def rows(panel):
    edition, rotation, extra = panel["key"]
    cert = panel["cert"]
    for cell in panel["cells"]:
        n, q = cell["N"], cell["q"]
        valid = timely(panel, cell)
        threshold = (95 * n + 99) // 100
        scope = cell["ceilings"]
        diagnostic = cell["ticket"]
        for mode in STAGES:
            trial = cell["stages"][mode]
            result, placement = trial["result"], trial["witness"]
            k = placement["K"]
            ids = expand(cert, placement["blocks"], n)
            peak = distribution(v["peak"] for v in metrics(cert, ids).values())
            added = sum(cert["routes"][j]["later"]["p99_home"] for j in ids if j is not None)
            coverage = dict(
                method=mode, net_quota=q, coverage_upper=placement["upper"], unserved=n-k,
                prior_K=n-result["historically_unserved"], unresolved=result["unresolved"],
                unaffected=result["unaffected"], unrelated_changed=result["unrelated_changed"],
                historically_unserved=result["historically_unserved"], first_service=result["first_service"],
                switched_registrations=result["switched_registrations"], held_over=result["held_over"],
                recovery_upper=scope["restricted_retained"]["upper"] - result["unaffected"],
                both=result["both"], affected_both=result["affected_both"],
                both_upper=scope["restricted_both"]["upper"],
                earlier_clock_both_upper=scope["relaxed_both"]["upper"],
                pending_ticket_requests=diagnostic["requested"], unverified_event_allocation=None,
                event_admissions_granted_in_model=0, unconfirmed_finals=placement["missing_finals"]-added,
                added_home_finals=added, external_pairs=placement["held"]["external_component_pair_days"],
                changed_teaching_periods=placement["held"]["modified_periods"],
                timely=valid, threshold_met=bool(valid and k >= threshold), needed=threshold,
                preparation_s=panel["preparation_s"], cohort_s=cell["elapsed"], oracle_s=panel["oracle_s"])
            yield dict(school_id=PLAN["school_id"], term=PLAN["term"], evidence_type=PLAN["evidence_type"],
                       scenario_id=f"neuro-events-{edition}-{rotation}-walk{extra:02}-n{n:03}-q{q:02}",
                       run_id=PLAN["version"]+"-"+mode, N=n, K=k, pass_95=None,
                       affected=result["affected"], recovered=result["recovered"],
                       newly_unserved=result["newly_unserved"], hard_violations=placement["hard"],
                       coverage=coverage, student_load_p95=peak and peak["p95"], instructor_load_p95=None,
                       runtime_s=trial["solve_s"] + trial["audit_s"],
                       status="simulation_checked" if valid else "simulation_over_budget",
                       blocker="conditional_net_quota_no_registration_seat_or_event_authority",
                       artifact_path=LINK)
