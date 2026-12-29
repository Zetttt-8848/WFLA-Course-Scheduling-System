"""Filterable result records. Every trial remains a conditional public simulation."""

from __future__ import annotations

from collections import Counter
import re

from ...berkeley.econ_check import compare, distribution
from ...campus.protocol import digest
from ...campus.runner import read
from . import FOLLOW, HERE, KEYS, POLICIES, original, require
from .review import expand, metrics, validate_panel
from .study import inputs, replay

ARCHIVE = HERE / "results.json"
LINK = "university/longhorn/neuro_follow/results.json"


def load(path=ARCHIVE, raw=None):
    data = read(path)
    payload = data["payload"]
    require(digest(payload) == data["sha256"], "Changed archive")
    if path.resolve() == ARCHIVE.resolve():
        require(data["sha256"] == (HERE / "snapshot.sha256").read_text("ascii").strip(), "Review snapshot changed")
    require(payload["study"] == FOLLOW["version"] and payload["evidence_type"] == "public_simulation"
            and payload["pass_95"] is None and payload["fields"] == list(KEYS)
            and payload["fingerprint"] == inputs(), "Different evidence or implementation")
    host = payload["host"]
    require(re.fullmatch(r"[0-9a-f]{40}", host["revision"])
            and all(host[k] == FOLLOW[k] for k in ("workers", "seed", "attempts")), "Missing execution limits")
    panels = payload["panels"]
    for original_panel, panel in zip(original(), panels, strict=True):
        validate_panel(original_panel, panel)
        if raw is not None:
            replay(raw, original_panel, panel)
            print("Replayed", panel["key"], flush=True)
    return panels


def timely(panel, cohort):
    return (panel["timing"]["preparation_s"] <= FOLLOW["preparation_limit_s_per_panel"]
            and panel["peak_mib"] <= FOLLOW["memory_mib"] and cohort["elapsed"] <= FOLLOW["seconds_per_cohort"]
            and panel["search"]["status"] == "complete"
            and all(not part["log"]["expired"] for part in cohort.get("policies", {}).values()))


def rows(panel):
    cert = panel["cert"]
    for cohort, initial in zip(panel["cells"], cert["controls"], strict=True):
        for policy in POLICIES:
            rec = cohort["policies"][policy]
            yield cohort, policy, rec, initial
    for pair in panel["sensitivity"]:
        for label, rec in zip(("below", "edge"), pair["trials"], strict=True):
            yield pair, label, rec, None


def identified(panel, result):
    return expand(panel["cert"], result["blocks"], result["N"])


def flags(panel, ids):
    weights = Counter(j for j in ids if j is not None)
    records = panel["cert"]["routes"]
    return {f: sum(m * records[k]["later"][f] for k, m in weights.items()) for f in records[0]["later"]}


def paired(panel, base, result):
    cert = panel["cert"]
    current = metrics(cert, identified(panel, result))
    return {mode: compare(metrics(cert, expand(cert, blocks, result["N"])), current, guarded=True)
            for mode, blocks in base.items()}


def outcomes(panels):
    for panel in panels:
        edition, cycle, walk = panel["key"]
        cert = panel["cert"]
        for cohort, policy, trial, base in rows(panel):
            value = trial["value"]
            n, k, q = value["N"], value["K"], value["q"]
            ids = identified(panel, value)
            complete = metrics(cert, ids)
            timely_now = timely(panel, cohort)
            target = (95 * n + 99) // 100
            threshold = 100 * k >= 95 * n and timely_now
            required = target - k
            common = dict(method=policy, cs_pools=len(cert["principal"]), net_quota=q, needed=target,
                          coverage_upper=value["upper"], timely=timely_now, threshold_met=threshold,
                          shortfall=max(0, required), unserved=n-k, unknown_finals=value["missing_finals"],
                          external_pairs=value["held"]["external_component_pair_days"],
                          preparation_s=panel["timing"]["preparation_s"], cohort_s=cohort["elapsed"],
                          p99_final_clash=flags(panel, ids)["p99_final_clash"])
            if base is not None:
                before = metrics(cert, expand(cert, base["protected"], n))
                delta = [complete[i]["long_gaps"] - before[i]["long_gaps"] for i in complete]
                common.update(long_gaps_delta=sum(delta), fewer_gaps=sum(v < 0 for v in delta),
                              more_gaps=sum(v > 0 for v in delta))
            else:
                low, high = (r["value"] for r in cohort["trials"])
                proved = (timely_now and low["upper"] < target <= high["K"] and
                          low["q"] + 1 == high["q"] and high["hard"] == 0)
                common.update(uniform_minimum=high["q"] if proved else None)
            peaks = distribution(v["peak"] for v in complete.values())
            yield dict(school_id=FOLLOW["school_id"], term=FOLLOW["term"], evidence_type=FOLLOW["evidence_type"],
                       scenario_id=f"neuro-{edition}-{cycle}-walk{walk:02}-n{n:03}-q{q:02}",
                       run_id=FOLLOW["version"]+"-"+policy, N=n, K=k, pass_95=None,
                       hard_violations=value["hard"], coverage=common, student_load_p95=peaks and peaks["p95"],
                       instructor_load_p95=None, runtime_s=trial["solve_s"] + trial["audit_s"],
                       status="simulation_checked" if timely_now else "simulation_over_budget",
                       blocker="conditional_net_quota_no_registration_or_resource_authority",
                       artifact_path=LINK)
