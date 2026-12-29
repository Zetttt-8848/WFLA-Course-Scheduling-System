"""Reconcile the protected clock archive without silently dropping a missing source."""
from __future__ import annotations

from . import protected_clocks_study as study
from .oracle import require

OBSERVED = "9cd8988d290f55cc3b9841d8eba6fcd5b382cecb15865a13a2565819021fff68"
BASE = "19f2aa8c44fdb48a84eab234ba692b808a10af7d"


def reconcile(packet):
    study.validate(packet)
    for key, value in packet["results"].items():
        x, timing = value["result"], value["timing"]
        require(value["host"]["commit"] == BASE and value["host"]["dirty"] is False
                and timing["total_s"] >= timing["source_audit_s"] > 0, "Different source or clock")
        v = x["revised"]
        if not v:
            require(x["failure"] and (x["source"]["K"] is not None or
                    (x["failure"] == "no_source_witness" and "proposal_s" not in timing)), "False baseline")
            continue
        before, after = x["previous"], v["verified"]
        comparison, proof = v["comparison"], x["diagnostic"]
        delta = {m: 0 for m in study.check.BURDENS}
        require(before["groups"]["groups"] == after["groups"]["groups"] and
                before["N"] == comparison["K_before"] == comparison["K_after"] == after["K"],
                "Lost cohort or award")
        for role in study.check.ROLES:
            control, candidate = (p["roles"][role] for p in (before, after))
            t = comparison[role]
            guard = t["daily_guard"]
            counts = list(guard["improved"].values())
            require(t["common"] == control["active"] == candidate["active"] and
                    max(counts, default=0) <= guard["improved_count"] <= min(t["common"], sum(counts))
                    and not guard["worse"], "Unmatched improvements")
            for metric in delta:
                pair = t["paired"][metric]
                change = candidate["all"][metric]["total"] - control["all"][metric]["total"]
                require(pair["before"] == control["active_metrics"][metric]
                        and pair["after"] == candidate["active_metrics"][metric]
                        and pair["difference"]["total"] == change <= 0
                        and pair["worse"] == 0 and pair["improved"] == guard["improved"].get(metric,0),
                        "Inconsistent participant burden totals")
                delta[metric] += change
            require(t["paired"]["peak"]["difference"]["min"] ==
                    t["paired"]["peak"]["difference"]["max"] == 0, "Peak changed")
        require(proof["delta"] == dict(delta, edits=len(proof["changes"])), "Clock edits differ")
    return packet


def load():
    packet = reconcile(study.read(study.ARCHIVE))
    require(study.digest(packet) == OBSERVED, "Changed clock archive")
    return packet


def progress_rows():
    packet = load()
    for key, row in packet["results"].items():
        trial = row["result"]
        src, out, steps = trial["source"], trial["revised"], trial["diagnostic"]
        checked = out["verified"] if out else {}
        meta = dict(method=src["method"], status=src["status"], original_K=src["K"],
                    full_reference_K=trial["reference"]["K"], input=src["input"],
                    original=src["proposal"], peak_mib=row["peak_mib"], timing=row["timing"],
                    failure=trial["failure"])
        if out:
            meta.update(delta=steps["delta"], components=steps["components"],
                        frozen_components=steps["frozen_components"], sections=steps["classes"],
                        primary=out["comparison"]["both_primary_improved"], candidate=out["timetable"],
                        group_count=checked["groups"]["groups"], comparisons={
                            role: dict(whole=checked["roles"][role]["n"],
                                       active=out["comparison"][role]["common"],
                                       **out["comparison"][role]["daily_guard"])
                            for role in study.check.ROLES})
        peaks = {r: checked["roles"][r]["all"]["peak"]["p95"] if out else None
                 for r in study.check.ROLES}
        yield dict(school_id="dated-enrollment.example", term="2026-fall",
                   run_id=packet["registration"]["id"], scenario_id="protected_clocks_"+key,
                   evidence_type="synthetic", N=src["N"], K=checked.get("K"), pass_95=None,
                   hard_violations=checked.get("hard_violations"), coverage=meta,
                   student_load_p95=peaks["student"], instructor_load_p95=peaks["instructor"],
                   runtime_s=row["timing"].get("proposal_s"), status=trial["failure"] or "verified_secondary",
                   blocker="only_clock_changes_on_synthetic_rosters",
                   artifact_path="university/coordination/protected-clocks-results.json")
