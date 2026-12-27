"""Keep public calendar observations separate from the hypothetical conflict cases."""

from __future__ import annotations

from datetime import date, datetime

from ..relocations.review import NONE, official
from .crosswalk import compare_sources, pair_counts
from .examples import DESIGN, build_examples, design
from .fetch import SYLLABI, documents
from .matrix import MATRIX, compare, load, reconstruct, require
from .policy import interval


def validate(d):
    for key in ("policy", "official_index", "reading_day", "exam_weeks"):
        require(official(d["school_id"], d[key]), "Unexpected source")
    for info in d["source_versions"].values():
        require(official(d["school_id"], info["url"]) and datetime.fromisoformat(info["checked"]) >
                datetime.fromisoformat(info["last_modified"]), "Invalid matrix date")
    older = reconstruct(d, "april")
    current = reconstruct(d, "september")
    require(d["selected"] == "september", "Review the linked current version")
    summary = compare(older, current)
    require(not summary["ambiguous_current"], "Unresolved duplicate matrix slot")
    slots = set(d["class_patterns"]) | set(d["common"].values())
    require(not slots.intersection(d["reading"] + d["conflict"]), "Exam allocated to protected window")
    for slot in slots | set(d["reading"]) | set(d["conflict"]):
        day, start, end = interval(slot)
        require(end - start == 170 and day != date(2026, 12, 9), "Review exam period")
    return summary


def observation():
    d = load()
    matrix = validate(d)
    comparison = compare_sources()
    return dict(schema="gt_math_calendar_evidence_v1", school_id=d["school_id"], term=d["term"],
                calendar=d, matrix=matrix, matrix_digest=MATRIX, syllabus_digest=SYLLABI,
                syllabi=documents(), **comparison, evidence_type="real_partial",
                status="reference_only", holdout_eligible=False, verified_finals=None, **NONE)


def build():
    raw = observation()
    items = raw["items"]
    design_data = design()
    synthetic = build_examples(items, raw["calendar"])
    return dict(evidence=raw, design=design_data, design_digest=DESIGN, pair_counts=pair_counts(items),
                examples=synthetic, holdout_eligible=False, status="reference_only", **NONE)


def progress_rows():
    x = observation()
    yield dict(school_id=x["school_id"], term=x["term"], scenario_id="public_assessment_calendar",
               run_id=x["schema"], coverage=dict(patterns=x["matrix"]["current_keys"],
                                                  earlier_ambiguities=len(x["matrix"]["ambiguous_earlier"]),
                                                  crns=x["coverage"]["total"],
                                                  clock_candidates=x["coverage"]["candidate_crns"],
                                                  on_same_published_dates=x["dates"]["same_published_dates"]),
               status=x["status"], evidence_type=x["evidence_type"], **NONE,
               blocker="public_matrix_does_not_verify_exam_obligations_or_authorized_rescheduling",
               artifact_path="university/provenance/atlanta_exams/README.md")
