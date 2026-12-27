"""Offline recomputation from grouped counts. No individual classes are distributed."""

from __future__ import annotations

from pathlib import Path

from ...campus.protocol import digest
from ..registry import _decoded
from .project import CAPTURE, COUNTS, FIRST, SPLITS, require, seconds

HERE = Path(__file__).resolve().parent
FROZEN = "7f4bb9f32927f8ea942ed709502e2c5f95d1bf03f94965856c57cb8aeaf55c15"


def load():
    obs = _decoded(HERE / "aggregate.json")
    if digest(obs) != FROZEN:
        raise ValueError("Grouped observation changed")
    return obs


def _combined(groups):
    for row in groups.values():
        require(set(row) == {"rows", *COUNTS}
                and all(type(v) is int and v >= 0 for v in row.values()), "Invalid grouped counts")
        require(row["limit"] - row["enrolled"] == row["open"], "Open seats do not reconcile")
    return {k: sum(s[k] for s in groups.values()) for k in ("rows", *COUNTS)}


def _assessment(tiers, balanced, outside, both):
    """Use the sum of threshold frequencies identity for nonnegative integer ceilings."""
    lect = tiers["all_lecture"]
    matched = tiers["matched_lecture"]
    linked = tiers["matched_lecture_and_discussion"]
    for freq in (lect, matched, linked):
        require(isinstance(freq, list) and all(type(z) is int and z > 0 for z in freq)
                and freq == sorted(freq, reverse=True), "Invalid threshold counts")
    require(len(lect) >= len(matched) >= len(linked), "Threshold axis mismatch")
    require((lect[0] if lect else 0) == both, "Inconsistent lecture set")
    for band, base in ((matched, balanced), (linked, balanced)):
        require(not band or band[0] <= base, "Too many comparable sections")
    leftover = []
    for j, value in enumerate(lect):
        before = matched[j] if j < len(matched) else 0
        after = linked[j] if j < len(linked) else 0
        require(0 <= after <= before <= value, "Threshold nesting changed")
        leftover.append(value - before)
    require(leftover == sorted(leftover, reverse=True) and (not leftover or leftover[0] <= outside),
            "Unmatched lecture count mismatch")
    return dict(lecture_ceiling=sum(lect), matched_lecture_ceiling=sum(matched),
                matched_linked_ceiling=sum(linked), other_lecture_ceiling=sum(leftover),
                mixed_ceiling=sum(linked) + sum(leftover), reduction=sum(matched) - sum(linked))


def build(data=None):
    obs = load() if data is None else data
    require(obs["school_id"] == "berkeley.edu" and obs["term"] == "2027-spring"
            and obs["phase"] == "development_observation" and obs["holdout_eligible"] is False
            and obs["effective_time"] is None and obs["capture_digest"] == CAPTURE
            and obs["initial"]["digest"] == FIRST, "Scope changed")
    require(set(obs["lectures"]) == set(SPLITS), "Incomplete lecture split")
    lecture, discussion = (_combined(obs[k]) for k in ("lectures", "discussions"))
    d, status = obs["department"], obs["status"]
    comp = d["components"]
    linked = status["equal_totals"] + status["different_totals"]
    slots = obs["lectures"]["queue_and_opening"]
    require(comp["Lecture"] == lecture["rows"] == sum(status.values())
            and comp["Discussion"] == obs["discussions"]["listed"]["rows"]
            and sum(comp.values()) <= d["all_rows"], "Catalog and section mismatch")
    require(len(d["urls"]) + lecture["rows"] + linked + obs["targeted_rechecks"] == obs["web_pages"],
            "Page reconciliation failed")
    require(obs["lectures"]["no_queue"]["waitlisted"] == obs["lectures"]["queue_no_opening"]["open"] == 0,
            "Invalid queue classification")
    cap = _assessment(obs["at_least"], status["equal_totals"],
                      status["different_totals"] + status["no_panel"], slots["rows"])
    require(cap["lecture_ceiling"] <= min(slots["waitlisted"], slots["open"]), "Impossible lecture capacity")
    require(obs["start_utc"] < obs["initial"]["end_utc"] < obs["end_utc"]
            and 0 < obs["max_pair_seconds"] <= seconds(obs["start_utc"], obs["end_utc"]), "Timing error")
    require(digest(obs) == FROZEN, "Unreviewed input")
    return dict(schema=obs["schema"], school_id=obs["school_id"], term=obs["term"],
                evidence_type="real_partial", phase=obs["phase"], holdout_eligible=False,
                status="reference_only", N=None, K=None, hard_violations=None, pass_95=None,
                checked=obs["checked"], capture_digest=CAPTURE, aggregate_digest=FROZEN,
                start_utc=obs["start_utc"], end_utc=obs["end_utc"], effective_time=None,
                undergraduate_catalog_rows=sum(comp.values()), panels=linked, equal_totals=status["equal_totals"],
                lecture=lecture, discussion=discussion, **cap,
                lecture_min_remaining=lecture["waitlisted"] - cap["lecture_ceiling"],
                mixed_min_remaining=lecture["waitlisted"] - cap["mixed_ceiling"])


def progress_rows():
    r = build()
    yield dict(school_id=r["school_id"], term=r["term"], scenario_id="economics_public_queue_audit",
               run_id=r["schema"], evidence_type="real_partial", status="reference_only",
               coverage={k: r[k] for k in ("phase", "holdout_eligible", "start_utc", "end_utc", "effective_time",
                                           "undergraduate_catalog_rows", "panels", "equal_totals", "lecture")},
               N=None, K=None, hard_violations=None, pass_95=None, affected=None, recovered=None,
               newly_unserved=None, student_load_p95=None, instructor_load_p95=None, runtime_s=None,
               blocker="unlinked_department_counts_development_only",
               artifact_path="university/provenance/berkeley_linkage/README.md")
