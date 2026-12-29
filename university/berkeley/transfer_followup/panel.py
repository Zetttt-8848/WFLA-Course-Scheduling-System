"""Frozen inputs and finite interventions for the 15-minute travel study."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from itertools import product
from pathlib import Path

from ...campus.protocol import digest
from ...campus.runner import read
from ..econ_grid import cohort
from ..retime_run import PARENT, baselines
from ..linked_followup import archive as parent, audit, report
from ..linked_followup.source import DISC, require

HERE = Path(__file__).resolve().parent
CFG = read(HERE / "design.json")
PROTOCOL = "9e95c67c4cfcf9bb162dace228fe37438c96e867c480b675f3e9583f25200e8e"
require(digest(CFG) == PROTOCOL, "Changed follow-up protocol")
A, M, X = (CFG[key] for key in ("target", "paired", "external"))
NAMES = ("ECON 100A", "ECON 140")
MEASURES = ("peak", "adjacent", "continuous", "outside_9_17", "long_gaps", "missed_lunch",
            "building_changes", "days", "distinct_daily_courses", "latest_finish")


@dataclass(frozen=True)
class Origin:
    case: str
    policy: str
    share: int
    mode: str
    pair: str
    clocks: tuple
    assignments: tuple
    index: int
    reopened: int | None

    @property
    def control(self):
        return {"MW1830": 1110, "MW2000": 1200}[self.pair.split("__")[1]]

    @property
    def roster(self):
        return cohort(self.share)

    @property
    def ceiling(self):
        return 2 if self.mode == "personal" else 4

    def metadata(self):
        return dict(case=self.case, pair=self.pair, mode=self.mode, source_row=self.index,
                    allocation=digest(self.assignments), roster=digest(self.roster),
                    N=len(self.roster), complete=sum(map(bool, self.assignments)),
                    source_veto=self.reopened)


@lru_cache(maxsize=1)
def origins():
    data = read(parent.RELEASE)
    require(data["hash"] == CFG["prior"], "Wrong v3b digest")
    rows = list(report.quick(data))
    bases = {case["scenario_id"]: (case, plan) for case, plan in baselines(read(PARENT), False)
             if case["gap"] == CFG["gap"]}
    require({(c["pair_share"], c["policy"]) for c, _ in bases.values()}
            == set(product(CFG["shares"], CFG["room_policies"])), "Incomplete base design")
    vetoes = {}
    admitted = []
    for idx, row in enumerate(rows, 1):
        key = row["identity"]
        if key["case"] not in bases:
            continue
        require(row["within_budget"] and key["fixed_conflicts"] == {X+">"+A: 13},
                "Unexpected origin or transfer")
        pair = key["pair"]
        candidate = row["attempt"]["candidate"]
        if candidate is None:
            require(row["attempt"]["log"]["status"] == "SCREENED" and pair.endswith("__MW1700")
                    and row["review"]["score"] is None, "Unexpected unsolved parent")
            vetoes[key["case"], key["policy"], pair.replace("1700", "1830")] = idx
            continue
        case, base = bases[key["case"]]
        roster = cohort(case["pair_share"])
        require(sum(len(g) for _, g, _ in roster) == 5431, "Changed lecture demand")
        restored = audit.restore(roster, base, candidate["changes"])
        score = row["review"]["score"]
        require(score["checked_K"] is None and score["conditional_K"] == sum(map(bool, restored))
                and score["allocation_hash"] == digest(restored)
                and all(not old or new for old, new in zip(base, restored, strict=True)),
                "Origin's recipients changed")
        admitted.append(Origin(key["case"], case["policy"], case["pair_share"], key["policy"],
                               pair, tuple((k, candidate["discussions"][k]) for k in DISC),
                               tuple(restored), idx, vetoes.get((key["case"], key["policy"], pair))))
    require(len(admitted) == CFG["origins"] and len(vetoes) == CFG["retained_vetoes"]
            and sorted(vetoes.values()) == sorted(o.reopened for o in admitted if o.reopened),
            "Lost an unresolved panel")
    return tuple(admitted)


@dataclass(frozen=True)
class Arm:
    days: str
    a: int
    m: int
    location: str = ""

    @property
    def code(self):
        return self.location or f"{self.days}-{self.a}-{self.m}"


def arms(origin):
    for days, a, m in product(CFG["patterns"], CFG["starts"], CFG["starts"]):
        if days == "W" and (a, m) == (1020, origin.control):
            continue
        yield Arm(days, a, m)
    for name in CFG["room_cases"]:
        yield Arm("MW", 1020, origin.control, name)


def role(origin, variant):
    """Classify requested rights. A hypothetical assignment may itself need new time."""
    if variant.location:
        return variant.location
    a, b, p = variant.a, variant.m, origin.control
    if a == b:
        return "double_booking"
    if a == 1020 and p == b:
        return "unchanged"
    if (a, b) == (p, 1020):
        if variant.days == "W":
            return "split_exchange"
        return "posted_exchange" if p == 1110 else "conditional_exchange"
    return "move_100a" if b == p else "move_140" if a == 1020 else "joint_time_request"


def entries():
    for origin in origins():
        for arm in arms(origin):
            yield origin, arm


def metadata(origin, arm):
    previous = origin.reopened if role(origin, arm) == "posted_exchange" else None
    return dict(parent=origin.index, proposal=arm.code, treatment=role(origin, arm),
                former_veto=previous, permissions=None, K=None, pass_95=None)
