"""Integer sensitivity analysis of a published zero-choice count reduction."""

from __future__ import annotations

from itertools import combinations
from math import comb
from pathlib import Path

from ..relocations.review import NONE, require

HERE = Path(__file__).resolve().parent
ARTICLE = "https://web.cs.dartmouth.edu/news/2025/03/choosing-classes-gets-boost-students-honors-thesis"
BULLETIN = "https://registrar.dartmouth.edu/sites/registrar/files/2026-03/25s_on_course.pdf#page=2"
PRIORITY = "https://registrar.dartmouth.edu/students/registration/priorities-limited-enrollment-courses"
THESIS = "https://digitalcommons.dartmouth.edu/cs_senior_theses/30/"
CHECKED = "2026-12-29"


def candidates(rounded):
    """Pairs (comparison count, later count) conditional on a relative change."""
    require(type(rounded) is bool, "Specify whether rounding is assumed")
    possible = []
    for later in range(10):
        # Half-up rounding of the percent drop requires 29*b < 200*a <= 31*b.
        # Hence b is strictly below 200*a/29. This also covers the exact case.
        for baseline in range(1, (200 * later - 1) // 29 + 1):
            if rounded:
                match = 29 * baseline < 200 * later <= 31 * baseline
            else:
                match = 20 * later == 3 * baseline
            if match:
                possible.append((baseline, later))
    return possible


def priority_example():
    """Enumerate the registrar's illustrative tied priority group only."""
    cap, groups = 35, (10,) * 6
    left = cap
    placement = []
    for demand in groups:
        placed = min(left, demand)
        placement.append(placed)
        left -= placed
    tied = groups[3]
    selected = placement[3]
    sets = list(combinations(range(tied), selected))
    require(len(sets) == comb(tied, selected) and sum(placement) == cap, "Example mismatch")
    return placement, len(sets), [sum(i in s for s in sets) for i in range(tied)]


def progress_rows():
    yield dict(school_id="dartmouth.edu", term="2025-spring", scenario_id="election_zero_choices",
               run_id="dartmouth-election-report-v1", evidence_type="real_partial", status="reference_only",
               coverage=dict(checked=CHECKED, election_stage_only=True, reported_zero_choice_drop_pct=85,
                             zero_choice_count_strictly_below=10, original_requesters_verified=False),
               blocker="no_exact_comparison_base_or_complete_request_resource_join",
               artifact_path="university/provenance/request_supply/DARTMOUTH.md", **NONE)


def report():
    exact, rounded = candidates(False), candidates(True)
    seats, ways, inclusion = priority_example()
    groups = sorted({a for _, a in rounded})
    rows = []
    for a in groups:
        matches = lambda pairs: ", ".join(str(b) for b, k in pairs if a == k) or "—"
        rows.append(f"| {a} | {matches(exact)} | {matches(rounded)} |")
    return "\n".join([
        "# Dartmouth · Who got none of their choices?", "",
        f"The [March 31, 2025 campus report]({ARTICLE}) describes a trade-off in undergraduate course "
        "election. According to the registrar, the number of students who obtained none of their selected "
        "courses fell by **85% to fewer than ten** for spring. The report also describes a slight decrease "
        "in the group receiving all their choices and fewer students getting just one.", "",
        f"The registrar's [Spring 2025 bulletin, p. 2]({BULLETIN}) confirms deployment in spring course "
        "election. It directs readers to the campus story. It supplies no independent replication of "
        f"the percentage. The [2024 thesis abstract]({THESIS}) describes the undergraduate assignment "
        "problem and distinguishes section scheduling. We reviewed the text of the bulletin and the "
        "abstract. A repeat PDF fetch and access to the thesis body were unavailable. The aggregate "
        f"review was conducted on {CHECKED}.", "",
        "The result concerns the count receiving zero selected courses at election time. Students with "
        "one course may still have unresolved requirements. A count of those getting all selections "
        "would still need a consistent definition of required courses and acceptable substitutes. "
        "Neither the comparison design, the exact starting count nor a full person-level denominator "
        "is established here. A 95% decision cannot be calculated.", "",
        "## Which counts are compatible with the report?", "",
        "The following is conditional arithmetic. Let b be the positive comparison count and a the later "
        "count, both integers. Assume the percentage describes 100 × (b − a) / b. If exactly 85, "
        "20a = 3b. If rounded to the nearest percentage point with halves rounded up, the reduction "
        "falls in [84.5, 85.5), so 29b < 200a ≤ 31b. Since a ≤ 9, b ≤ 62 in either case. "
        f"Exhaustive enumeration finds {len(exact)} exact pairs and {len(rounded)} under rounding. "
        "The report does not identify a rounding convention. An approximate narrative percentage "
        "or a modelled comparison can fall outside this analysis.", "",
        "| Hypothetical later count | Comparison counts if exact | Comparison counts if rounded |",
        "| ---: | --- | --- |", *rows, "",
        "These possibilities describe a published aggregate. No pair is entered into the dataset as "
        "the observed counts. They do not measure changes in the number with a complete timetable.", "",
        "## A separate teaching example", "",
        f"The [registrar's priority example]({PRIORITY}) uses 35 seats and six groups of ten. "
        "Filling in the given order allocates " + ", ".join(map(str, seats)) + " seats to the six "
        f"groups. There are {ways} possible five-person subsets of the fourth group. Each person "
        f"appears in {inclusion[0]} subsets. Uniform sampling over subsets would give each person a 50% chance. "
        "This illustration supplies neither real spring requests nor draw results. The campus report "
        "does not specify which swaps the production algorithm permitted within these priority rules.", "",
        "For this project's objective, preserve the best achievable number of complete schedules when "
        "testing an optional reduction in students with no courses. Report both counts at each stage "
        "and keep the same applicants, acceptable options and resource limits. A gain on one criterion "
        "does not establish a gain on the other.", "",
        "~~~sh", "python -m university.provenance.request_supply.dartmouth",
        "python -m pytest -q university/provenance/request_supply/test_dartmouth.py", "~~~", "",
    ])


if __name__ == "__main__":
    require(report() == (HERE / "DARTMOUTH.md").read_text("utf8"), "Report changed")
    print(len(candidates(False)), len(candidates(True)), "conditional pairs")
