"""Checked rows for conditional post-repair service. Earlier incident totals are inherited."""

from __future__ import annotations

import re

from ....campus.runner import read
from . import BASE, PLAN, TIERS, digest, require
from .audit import validate
from .study import fingerprint, reference, replay

ARCHIVE = BASE / "results.json"
LINK = "university/longhorn/neuro_follow/residual/results.json"


def load(path=ARCHIVE, raw=None):
    receipt = read(path)
    result = receipt["payload"]
    require(digest(result) == receipt["sha256"], "Damaged archive")
    if path.resolve() == ARCHIVE.resolve():
        require((BASE / "snapshot.sha256").read_text("ascii").strip() == receipt["sha256"],
                "Released snapshot changed")
    require(result["source"] == fingerprint() and result["study"] == PLAN["version"]
            and result["evidence_type"] == "public_simulation" and result["pass_95"] is None,
            "Eligibility or source mismatch")
    host = result["host"]
    require(re.fullmatch("[0-9a-f]{40}", host["revision"])
            and all(host[k] == PLAN[k] for k in ("attempts", "workers", "seed")), "Worker budget changed")
    panels = result["panels"]
    for (original, before, parent), panel in zip(reference(), panels, strict=True):
        validate(parent, before, panel)
        if raw is not None:
            replay(raw, original, before, parent, panel)
            print("Replayed", panel["key"], flush=True)
    return panels


def timely(panel, cell):
    return (cell["elapsed"] <= PLAN["cohort_s"] and panel["preparation_s"] <= PLAN["preparation_s"]
            and panel["peak_mib"] <= PLAN["memory_mib"])


def rows(panel):
    edition, rotation, margin = panel["key"]
    for cell in panel["cells"]:
        n, q = cell["N"], cell["q"]
        valid = timely(panel, cell)
        for tier in TIERS:
            record = cell["trials"][tier]
            s, final = record["counts"], record["audit"]
            require(s["K"] == s["prior"] + s["additional"], "Changed first-service accounting")
            gap = record["upper"] - s["additional"]
            coverage = dict(method=tier, timely=valid, scenario_seats=q, hypothetical_limit=final["coverage_upper"],
                previous_K=s["prior"], headroom=cell["headroom"], upper_K=s["prior"]+record["upper"],
                upper_extra=record["upper"], additional=s["additional"], gap=gap, proven=valid and not gap,
                first_service=s["already_supplied"]+s["additional"], previous_first_service=s["already_supplied"],
                v1b_blank=s["previously_blank"], retained=s["retained"], earlier_unresolved=s["earlier_unresolved"],
                still_waiting=s["still_waiting"], both=s["both"], changed_people=s["changed"],
                changed_numbers=s["changed_registrations"], cp=record["log"]["cp"], lp=record["log"]["lp"],
                threshold_met=bool(valid and 100*s["K"] >= 95*n), earlier_incident_totals=True,
                seats_verified=None, event_authorizations=None, instructor_periods_changed=final["held"]["modified_periods"],
                external_pairs=final["held"]["external_component_pair_days"],
                preparation_s=panel["preparation_s"], cohort_s=cell["elapsed"])
            yield dict(school_id=PLAN["school_id"], term=PLAN["term"], evidence_type="public_simulation",
                        scenario_id=f"neuro-residual-{edition}-{rotation}-walk{margin:02}-n{n:03}-q{q:02}",
                        run_id=PLAN["version"]+"-"+tier, pass_95=None, N=n, K=s["K"], coverage=coverage,
                        affected=s["affected"], recovered=s["recovered"], newly_unserved=s["newly_unserved"],
                        hard_violations=final["hard_violations"], student_load_p95=270 if s["K"] else None,
                        instructor_load_p95=None, runtime_s=record["solve_s"]+record["audit_s"],
                        status="simulation_checked" if valid else "simulation_over_budget",
                        blocker="same_conditional_quota_no_authorized_seats_or_registration", artifact_path=LINK)
