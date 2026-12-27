"""Reconcile event counts. Never infer student-level demand from transaction totals."""

from __future__ import annotations

from pathlib import Path
import re

from ...campus.protocol import digest
from ..relocations.review import NONE, official, read, require

HERE = Path(__file__).resolve().parent
FROZEN = "25759382ecd0202073a1b553d32c2a909de08f4ed5996b3f1b4451daaf617142"
REVISION = "6d4ac0bda7dd1bf4f98ef28fecfdd1be5f87edd7"


def load():
    d = read(HERE / "sources.json")
    require(digest(d) == FROZEN, "Event evidence drift")
    for name, r in d["sources"].items():
        if name in {"trends", "basket", "extensions"}:
            require(official("github.com", r["url"]) and
                    f"/CAHLR/enrollment-procrastination-edm/blob/{REVISION}/" in r["url"]
                    and re.fullmatch("[0-9a-f]{40}", r["blob"]), "Check notebook revision")
        else:
            domain = "berkeley.edu" if name == "institutional" else "educationaldatamining.org"
            require(official(domain, r["url"]), "Check primary study source")
    return d


def integer(n):
    return type(n) is int and n >= 0


def marginal_table(d):
    """Exact inclusion-exclusion on two flag tests over the same source rows."""
    t, f, s, b = (d[k] for k in ("total", "flag", "student", "both"))
    require(all(map(integer, [t, f, s, b])) and t > 0, "Invalid row count")
    cells = [[b, s - b], [f - b, t - s - f + b]]
    require(all(v >= 0 for row in cells for v in row), "Impossible joint counts")
    require(sum(map(sum, cells)) == t and sum(cells[0]) == s and
            sum(row[0] for row in cells) == f, "Transaction totals disagree")
    return cells


def conditional_differences(rows):
    """The three outcome filters are nested and use one outcome token per row."""
    a, b, e, ed, edw = (rows[k] for k in ("all", "student_and_flag", "E", "ED", "EDW"))
    for r in (a, b, e, ed, edw):
        require(len(r) == 2 and all(map(integer, r)) and r[0] >= r[1], "Invalid table entry")
    for i in (0, 1):
        require(a[i] >= b[i] >= edw[i] >= ed[i] >= e[i], "Non-nested filters")
    # Unique courses are unions. The D-only and W-only event differences have
    # no analogous interpretation as total distinct courses with those actions.
    for left, right in ((a, b), (b, edw), (edw, ed), (ed, e)):
        require(left[1] - right[1] <= left[0] - right[0], "More new courses than new rows")
    return dict(E=e[0], D=ed[0] - e[0], W=edw[0] - ed[0], residual=b[0] - edw[0],
                courses_outside_EDW=b[1] - edw[1], removed=a[0] - b[0])


def course_intervals(rows):
    """Attainable bounds for support sizes when only cumulative course unions are known."""
    diff = conditional_differences(rows)
    out = {}
    for token, prefix, after in (("D", "E", "ED"), ("W", "ED", "EDW")):
        before, union = rows[prefix][1], rows[after][1]
        # The increment must contain the new courses. Any surplus events can
        # repeat in this increment or be assigned across previously seen courses.
        n = diff[token]
        out[token] = [max(union - before, int(n > 0)), min(union, n)]
    return out


def scaled_half_up(n, d, factor):
    """Round the nonnegative exact ratio times factor to an integer."""
    require(integer(n) and integer(d) and d and integer(factor) and factor, "Bad ratio")
    return (2 * n * factor + d) // (2 * d)


def total_interval(mean_hundredths, denominator):
    """Inclusive range of nonnegative integer totals under half-up rounding."""
    require(integer(mean_hundredths) and integer(denominator) and denominator, "Bad mean")
    lo = max(0, ((2 * mean_hundredths - 1) * denominator + 199) // 200)
    hi = ((2 * mean_hundredths + 1) * denominator - 1) // 200
    require(hi >= lo, "No compatible integer aggregate")
    return [lo, hi]


def audit(d):
    a, b, c = d["edm23"], d["edm24"], d["jedm25"]
    require({k: v for k, v in b.items() if k != "semesters"} == c, "Recheck the two later tables")
    require(b["students"] <= b["student_terms"] <= b["students"] * b["semesters"], "Student-term count")
    split = a["stem_split_percent"]
    require(all(len(v) == 2 and all(integer(i) and i <= 100 for i in v) for v in split.values()),
            "Bad group percentage")
    stem_sum = {k: sum(r) for k, r in split.items()}
    rows = a["rows_and_distinct_courses"]
    diffs = conditional_differences(rows)
    intervals = {k: total_interval(m, b["student_terms"]) for k, m in b["mean_hundredths"].items()}
    percentages = {k: scaled_half_up(b[k], b["total"], 1000) for k in b["percent_tenths"]}
    ref = d["sources"]
    return {
        "edm23_differences_conditional": diffs,
        "edm23_distinct_course_intervals": course_intervals(rows),
        "edm23_percentage_removed_hundredths": scaled_half_up(diffs["removed"], rows["all"][0], 10000),
        "edm23_stem_sum_percent": stem_sum,
        "edm24_student_by_status_flag": marginal_table(b),
        "edm24_percent_tenths": percentages,
        "edm24_percentage_disagreement": [k for k, v in percentages.items() if v != b["percent_tenths"][k]],
        "edm24_conditional_totals": intervals,
        "edm24_add_drop_upper": intervals["add"][1] + intervals["drop"][1],
        "edm24_minimum_difference_if_exhaustive":
            max(0, b["both"] - intervals["add"][1] - intervals["drop"][1]),
        "matching_margins": rows["all"][0] == b["total"] and rows["student_and_flag"][0] == b["both"],
        "different_last_term": ref["edm23"]["term"][1] != ref["edm24"]["term"][1],
        "pooled": False,
        "residual_reason": None,
        "distinct_applicants": None,
        "distinct_rejected": None,
        "waitlist_conversions": None,
        "university_wide_rate": None,
        "requires_clarification": True,
    }


def build():
    d = load()
    return dict(schema=d["schema"], school_id=d["school_id"], checked=d["checked"], source_digest=FROZEN,
                status="reference_only", evidence_type="real_partial", holdout_eligible=False,
                sources=d["sources"], reported={k: d[k] for k in ("edm23", "edm24", "jedm25")},
                derived=audit(d), **NONE)


def progress_rows():
    x = build()
    # A paper pair summarizing the same totals contributes one evidence record.
    for key, label in (("edm23", "token_subsets"), ("edm24", "interaction_flags")):
        start, end = x["sources"][key]["term"]
        if key == "edm23":
            coverage = {"unit": "transaction_rows", "raw": x["reported"][key]["rows_and_distinct_courses"]["all"][0],
                        "unexplained_difference": x["derived"]["edm23_differences_conditional"]["residual"]}
        else:
            coverage = {"unit": "transaction_rows", "raw": x["reported"][key]["total"],
                        "joint_table": x["derived"]["edm24_student_by_status_flag"]}
        yield dict(school_id=x["school_id"], term=start + "_to_" + end,
                   scenario_id="berkeley_event_review_" + label, run_id=x["schema"],
                   coverage=coverage, evidence_type=x["evidence_type"], status=x["status"],
                   blocker="private_logs_and_unreconciled_event_filters", **NONE,
                   artifact_path="university/provenance/berkeley_events/README.md")
