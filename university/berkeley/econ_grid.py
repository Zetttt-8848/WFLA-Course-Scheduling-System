"""Frozen synthetic demand. All observed enrollment counts remain intact, including excesses."""
from __future__ import annotations
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import product
from pathlib import Path

from ..campus.protocol import digest
from ..campus.runner import read
from ..census.faculty_detail.extension import berkeley_econ_current as ec

BASE = Path(__file__).parent
DESIGN = read(BASE / "econ.json")


@lru_cache(maxsize=1)
def evidence():
    classes = {x["ccn"]:x for x in ec.class_rows()}
    courses = {x["course"]:x for x in ec.course_rows()}
    counts = Counter(x["component"] for x in classes.values())
    if (len(courses) != DESIGN["lecture_count"] or counts != {
            "LEC": DESIGN["lecture_count"], "DIS": DESIGN["discussion_count"]} or
        sum(x["enrolled"] for x in courses.values()) != DESIGN["expected_registrations"] or
        sum(x["enrolled"]*x["units"] for x in courses.values()) != DESIGN["expected_credit_units"] or
        sum(not x["discussion_ccns"] for x in courses.values()) != DESIGN["lecture_only"] or
        sum(x["displayed"]["enrolled"] for x in classes.values() if x["component"] == "DIS")
            != DESIGN["expected_child_enrollments"]):
        raise ValueError("Different economics release")
    for label, course in courses.items():
        keys = course["discussion_ccns"] or [course["lecture_ccn"]]
        if (sum(classes[k]["displayed"]["enrolled"] for k in keys) != course["enrolled"] or
            any(classes[k]["parent"] != course["lecture_ccn"] or classes[k]["course"] != label for k in keys)):
            raise ValueError("Linked enrollment totals differ")
    return classes, courses


def split(total, labels, counts):
    mass = sum(counts[k] for k in labels)
    if not 0 <= total <= mass or not mass:
        raise ValueError("Unattainable apportionment")
    parts = {k: (total*counts[k])//mass for k in labels}
    remainder = total - sum(parts.values())
    for k in sorted(labels, key=lambda k: -(total*counts[k] % mass))[:remainder]:
        parts[k] += 1
    return parts


@lru_cache(maxsize=3)
def cohort(share):
    if share not in DESIGN["pair_shares"]:
        raise ValueError("Unregistered coupling")
    classes, courses = evidence()
    counts = {k: x["enrolled"] for k, x in courses.items()}
    theory, metrics = DESIGN["theory"], DESIGN["metrics"]
    wanted = sum(counts[k] for k in metrics)*share//100
    row_totals = split(wanted, metrics, counts)
    tokens = defaultdict(list)
    for label, info in courses.items():
        for k in info["discussion_ccns"] or [info["lecture_ccn"]]:
            for j in range(classes[k]["displayed"]["enrolled"]):
                tokens[label].append((digest([DESIGN["seed"], k, j]), k))
        tokens[label].sort(reverse=True)
    people = []

    def add(labels):
        identity = f"sim-{share:03}-{len(people)+1:05}"
        people.append((identity, tuple(labels), tuple(tokens[k].pop()[1] for k in labels)))
    for e, amount in row_totals.items():
        for t, size in split(amount, theory, counts).items():
            for _ in range(size):
                add([t, e])
    for label in sorted(courses):
        while tokens[label]:
            add([label])
    if (len(people) + wanted != DESIGN["expected_registrations"] or
            Counter(code for _, group, _ in people for code in group) != counts):
        raise ValueError("Source registration missing")
    return tuple(people)


def cases():
    for share, gap, policy in product(DESIGN["pair_shares"], DESIGN["travel_minutes"], DESIGN["room_policy"]):
        people = cohort(share)
        yield dict(scenario_id=f"econ-{share:03}-walk{gap:02}-{policy}", pair_share=share, gap=gap,
                   policy=policy, N=len(people), paired=sum(len(x[1])==2 for x in people),
                   roster_hash=digest(people))


def progress_rows():
    source = digest(evidence())
    protocol = digest(DESIGN)
    for case in cases():
        for policy in DESIGN["normal_policies"]:
            yield dict(school_id=DESIGN["school_id"], term=DESIGN["term"], scenario_id=case["scenario_id"],
                       run_id=DESIGN["version"]+"-"+policy+"-registered", evidence_type=DESIGN["evidence_type"],
                       N=case["N"], coverage={**case, "policy_stage":policy, "input":source, "protocol":protocol},
                       status="registered", blocker="public_lecture_margins_not_undergraduate_student_requests",
                       artifact_path="university/berkeley/econ.json")
