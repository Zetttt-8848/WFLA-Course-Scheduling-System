"""Toy independent enumeration and tamper tests. No local source projections needed."""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from itertools import product
from time import monotonic

import pytest

from ...berkeley.econ_check import compare
from ..neuro_audit import Audit, evaluate
from ..neuro_data import Meeting, Option, ORDER, Study, route_load
from . import KEYS, as_tuple, quotas, v1
from .evidence import Review, check_guards, disjoint
from .review import validate_panel, SERIES
from .routes import Clocks, daily, quota_plan, weighted
from .study import improve_case, new_supply


@pytest.fixture(autouse=True)
def synthetic_memory(monkeypatch):
    # Synthetic in-process examples must not inherit unrelated pytest high-water marks.
    from . import routes
    monkeypatch.setattr(routes, "peak_mib", lambda: 10.0)


@pytest.mark.parametrize("reported", [None, 921.61, 1025.0])
def test_memory_guard_rejects_unknown_or_high_usage(monkeypatch, reported):
    from . import routes
    monkeypatch.setattr(routes, "peak_mib", lambda: reported)
    assert routes.warning(monotonic()+10) == "memory_guard"


class DummyHolds:
    def check(self, names):
        return dict(numbers=len(set(names)), modified_periods=0, added_load=0, verified_staff=None,
                    external_component_pair_days=0, available_seats=None)


class DummyEvents:
    def evaluate(self, _):
        return {key: 0 for key in SERIES}

    def report(self, _):
        return dict(**self.evaluate(None), event_seats_verified=None, travel_verified=None)


def toy(mid=True):
    """Three rooms with matching clocks. Each group must retain the complete six-slot curriculum."""
    audit = Audit.__new__(Audit)
    audit.raw, audit.group, audit.time, audit.final, audit.labels, audit._loads = {}, {}, {}, {}, {}, {}
    audit.gap = 0
    options = {}
    domains = [list() for _ in range(6)]
    day = "2026-09-18"
    for i, courses in enumerate(v1.CFG["slots"]):
        for j in range(3):
            starts = [540 + 60*i] if i != 5 else ([1080, 840, 900] if mid else [1080, 840])
            for a, start in enumerate(starts):
                code = str(10000 + 100*i + 10*a + j)
                room = f"B{j}"
                credits = (3, 4, 3, 1, 3, 3)[i]
                rec = dict(candidate_dates=[day], building="X", room=room, start=f"{start//60:02}:00", teachers=[])
                audit.raw[code] = dict(course=courses[0], units=credits, meetings=[rec])
                audit.group[code] = i
                audit.time[code] = {day: [(start, start + 60, "X", room)]}
                audit.labels[code] = ()
                options[code] = Option(code, i, courses[0], credits, (Meeting(1, start, start+60, "X", room),))
                domains[i].append(code)
    review = Review.__new__(Review)
    review.audit = audit
    review.study = Study("print", "calendar_week", 0, (day,), options,
                         tuple(tuple(sorted(domains[i])) for i in ORDER), {}, "sample")
    review.held, review.events = DummyHolds(), DummyEvents()
    review.watch = {k: set() for k in ("p97_lecture", "p97_related", "p97_extra", "p98_omitted",
                                       "p98_revised", "p98_exception", "p99_home")}
    review.floor = audit.daily_certificate()["peak_lower"]
    review.names = tuple(sorted(options))
    review.index = {k: i for i, k in enumerate(review.names)}
    review.order = [ORDER[i] for i in (1, 0, 2, 3, 4, 5)]
    _, review.groups = audit.bound(1, 1)
    review.pools = {k: i for i, group in enumerate(review.groups) for k in group}
    review.routes, review.details, review.controls, review.protected = {}, [], {}, {}
    review.template = [tuple(str(10000 + i * 100 + j) for i in review.order) for j in range(3)]
    cases = []
    for n, q in v1.cohorts():
        plan = quota_plan(n, q, review.template)
        record, profiles = audit.verify(n, q, plan)
        control = dict(plan=v1.pack(plan), audit=record)
        cases.append(dict(N=n, q=q, first=control, protected=control, paired=compare(profiles, profiles)))
        review.controls[n, q] = {mode: review.encode(plan) for mode in v1.MODES}
        review.protected[n, q] = profiles
    parent = dict(key=["toy", "phase", 0], summary=dict(admitted=len(options), excluded=0), cases=cases)
    return review, parent


def synthetic():
    before = monotonic()
    review, parent = toy()
    search = Clocks(review.study, review.floor)
    setup = monotonic() - before
    cases = [improve_case(review, search, n, q) for n, q in v1.cohorts()]
    extra = [new_supply(review, n) for n in v1.CFG["cohort_sizes"]]
    cert = review.cert()
    panel = dict(key=parent["key"], started=datetime.now(timezone.utc).isoformat(),
                 timing={"preparation_s": setup, "audit_s": 0.0}, search=search.stats(), cells=cases,
                 sensitivity=extra, cert=cert, peak_mib=10, elapsed=monotonic()-before)
    return parent, panel


def test_every_single_clock_class_by_concrete_brute_force():
    reviewed, _ = toy()
    clocks = Clocks(reviewed.study, reviewed.floor)
    assert clocks.halt is None
    actual = {(p, score) for p, batch in enumerate(clocks.buckets) for score, heads in batch}
    expected = set()
    for route in product(*reviewed.study.domains):
        values = reviewed.audit.test_number_set(route)
        expected.add((reviewed.pools[route[1]], as_tuple(values)))
    assert actual == expected
    assert len(expected) == sum(len(b) for b in clocks.buckets) == 9


def test_three_toy_rooms_allocated_to_distinct_blocks():
    reviewed, _ = toy()
    clocks = Clocks(reviewed.study, reviewed.floor)
    plan, log = clocks.improve(reviewed.blocks(48, 8), "all", monotonic() + 5)
    assert log["orders"] == log["expected"] == 36 and log["feasible"] == 36
    assert log["chosen_cost"] < log["start_cost"] and log["chosen_cost"][0] == 0 and len(plan) == 24
    status, actual = reviewed.audit.verify(48, 8, plan + [()] * 24)
    assert status["max_pool_use"] == 8 and len(actual) == 24
    assert len({path[-1] for path in plan}) == 3
    assert not disjoint(reviewed.audit.time, list(dict.fromkeys(plan)))
    assert all(as_tuple(row) == as_tuple(route_load(reviewed.study, plan[i])) for i, row in actual.items())


def test_protection_and_expiry_retain_incumbents():
    review, _ = toy(mid=False)
    clocks = Clocks(review.study, review.floor)
    before = review.blocks(48, 8)
    changed, a = clocks.improve(before, "gaps", monotonic()+5)
    same, b = clocks.improve(before, "all", monotonic()+5)
    assert a["chosen_cost"][0] < b["chosen_cost"][0] and a["chosen_cost"][2] > b["chosen_cost"][2]
    assert same == [r for r in review.template for _ in range(8)]
    with pytest.raises(ValueError, match="Personal guard"):
        review.witness(48, 8, changed + [()] * 24, "all")
    timed, record = clocks.improve(before, "gaps", monotonic()-1)
    assert record["expired"] and record["orders"] == 0 and timed == same
    assert Clocks(review.study, review.floor, monotonic()-1).halt == "time_limit"


def test_events_order_lunch_and_exact_gap_cutoffs():
    days = [((500, 600, "X"), (690, 750, "Y"), (839, 900, "Z")),
            ((690, 750, "X"), (760, 840, "Y"), (1020, 1080, "Z")),
            ((690, 750, "X"), (780, 840, "Y"))]
    for spans in days:
        original = evaluate({"Mon": [(*s, "1") for s in spans]}, 0)
        assert weighted([(1, spans)]) == as_tuple(original)
    assert daily(days[0])[0] == 1 and daily(days[1])[1] == 1
    assert daily(days[1])[2] == 150 and daily(days[2])[1] == 0


def test_unserved_people_cannot_be_swapped():
    a = dict.fromkeys(KEYS, 0)
    with pytest.raises(ValueError, match="identity"):
        check_guards({0: a, 2: a}, {0: a, 1: a}, "all")
    with pytest.raises(ValueError, match="guard"):
        check_guards({0: a}, {0: {**a, "long_gaps": 1}}, "gaps")


def test_cut_bound_including_exact_boundary_and_predecessor():
    for n in range(1, 301):
        for c in range(1, 17):
            need, low, high = quotas(n, c)
            assert need == next(k for k in range(n + 1) if k * 100 >= 95 * n)
            assert high == low + 1 and c*low < need <= c*high
    for n in (None, 0, True, -1, 12.0):
        with pytest.raises(ValueError):
            quotas(n, 3)
    assert quotas(120, 3) == (114, 37, 38)


def test_all_aliased_capacities_are_checked():
    review, _ = toy()
    a, b = review.template[:2]
    altered = deepcopy(review.audit.time)
    altered[b[-1]] = deepcopy(altered[a[-1]])
    assert disjoint(altered, [a, b]) == [[0, 1]]
    review.audit.time = altered
    with pytest.raises(ValueError, match="Simultaneous room"):
        review.audit.verify(2, 1, [a, b])


def test_offline_consistency_and_tampering():
    parent, panel = synthetic()
    assert validate_panel(parent, panel)

    def modify(k):
        x = deepcopy(panel)
        v = x["cells"][0]["policies"]["all"]["value"]
        options = [v, v["p95"], v["held"], x["sensitivity"][0], x["search"], x["cert"]]
        op, field, replacement = k
        options[op][field] = replacement
        return x

    for mistake in [(0, "N", 3), (0, "K", 4), (0, "maximum_use", 2), (0, "hard", 1),
                    (0, "blocks", [[1, 0], [1, 0], [10, None]]), (1, "required", 29),
                    (1, "event_seats_verified", 1), (2, "modified_periods", 1), (2, "available_seats", 0),
                    (3, "required", 11), (4, "status", "OPTIMAL"), (5, "conflicts", [])]:
        with pytest.raises(ValueError):
            validate_panel(parent, modify(mistake))


def test_ordinal_keys_no_acceptance_and_threshold_quota():
    from .release import outcomes
    from .study import inputs

    parent, panel = synthetic()
    assert inputs()["registered"] == "ea9dd48e477e88f9ffc5f9e9c1a5b456e844a02e41931d45d45fa665be356594"
    assert validate_panel(parent, panel)
    rows = list(outcomes([panel]))
    assert len(rows) == len({(r["scenario_id"], r["run_id"]) for r in rows}) == 24
    assert all(r["evidence_type"] == "public_simulation" and r["pass_95"] is None for r in rows)
    boundary = [r for r in rows if r["coverage"]["method"] == "edge"]
    assert [(r["N"], r["coverage"]["uniform_minimum"], r["K"]) for r in boundary] == [
        (12, 4, 12), (48, 16, 48), (120, 38, 114)]
    assert all(r["coverage"]["threshold_met"] for r in boundary)
    panel["timing"]["preparation_s"] = 181
    for r in outcomes([panel]):
        assert not r["coverage"]["threshold_met"]
        assert r["coverage"].get("uniform_minimum") is None
