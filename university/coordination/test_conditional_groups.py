"""Exhaust tiny legal schedules before trusting the synthetic roster bounds."""
from __future__ import annotations

from copy import deepcopy
from itertools import combinations, product

import pytest

from ..campus.audit import audit
from ..campus.fixtures import person, staff, building, course, option, section, system, joint_demo, capacity_demo
from ..campus.metrics import measure
from ..campus.protocol import digest
from . import conditional_rights as rights, conditional_rights_check as back
from . import conditional_seek as seek, conditional_support as support
from .conditional_support_check import verify_grid


def _choices(doc, p, grid):
    """Direct subsets for the one-course-per-request miniature oracle."""
    codes = {name: c["id"] for c in doc["courses"] for name in [c["id"], *c.get("aliases", [])]}
    lists = []
    for req in p["requests"]:
        items = [None]
        for raw in req["courses"]:
            keys = [s["id"] for s in doc["sections"] if s["course"] == codes[raw] and s["id"] in grid]
            for k in range(1, len(keys)+1):
                for group in combinations(keys, k):
                    items.append(dict(course=raw, sections=list(group)))
        lists.append(items)
    for picks in product(*lists):
        yield {r["id"]: [chosen] for r, chosen in zip(p["requests"], picks, strict=True) if chosen}


def brute(doc, fixed=None):
    tables = [[None, *(x["id"] for x in s["options"])] for s in doc["sections"]]
    for row in product(*tables):
        grid = {s["id"]: v for s, v in zip(doc["sections"], row, strict=True) if v}
        if fixed is not None and fixed != grid:
            continue
        for entries in product(*(_choices(doc, p, grid) for p in doc["students"])):
            assignments = {p["id"]: e for p, e in zip(doc["students"], entries, strict=True)}
            plan = dict(input_hash=digest(doc), open=grid, assignments=assignments)
            check = audit(doc, plan)
            if check["valid"]:
                yield plan, check


def check_bounds(doc, groups, floors):
    proof = support.covers(doc, groups, floors)
    assert verify_grid(doc, groups, floors, proof)
    checked = [r for _, r in brute(doc)]
    for row in proof["floors"]:
        compatible = [r for r in checked if r["K"] >= row["minimum"]]
        for ids, limit in zip(groups, row["upper"], strict=True):
            counts = [sum(rec["complete"] for uid, rec in r["outcomes"].items() if uid in ids)
                      for r in compatible]
            assert not counts or (limit is not None and max(counts) <= limit <= len(ids))
    return proof


def contrary():
    # In the first position A clashes with Y. In the second it clashes with X.
    d = system("conditional", 3)
    d.update(courses=[course("A", aliases=["Alias"]), course("X"), course("Y")],
             rooms=[building(x, 3) for x in "AXY"], teachers=[staff(x, [x]) for x in "AXY"],
             sections=[section("a", "A", [option("y", "M1", "A", "A", 2),
                                          option("x", "M2", "A", "A", 2)], required=True),
                       section("x", "X", [option("only", "M2", "X", "X", 1)], required=True),
                       section("y", "Y", [option("only", "M1", "Y", "Y", 2)], required=True)],
             students=[person("i", ["Alias", "X"], majors=["M", "Both"]),
                       person("j", ["A", "Y"], majors=["Both", "Other"]),
                       person("k", ["A", "Y"], majors=["Other"])])
    return d


def test_same_grid_excludes_a_locally_possible_group_and_overlapping_counts():
    d = contrary()
    groups = [set("ijk"), {"i"}, {"i", "j"}, {"j", "k"}]
    p = check_bounds(d, groups, (0, 1, 2, 3))
    assert [v["upper"] for v in p["floors"]] == [
        [2, 1, 1, 2], [2, 1, 1, 2], [2, 0, 1, 2], [None]*4]
    assert p["floors"][2]["possible_grids"] == 1
    for k, optimum in ((1, 1), (2, 0)):
        receipt, result = seek.solve(d, k, seconds=4, seed=260901, members={"i"})
        assert receipt["value"] == optimum and result is not None
        a = audit(d, result)
        assert a["valid"] and a["K"] >= k and a["outcomes"]["i"]["complete"] == bool(optimum)


def test_only_one_qualified_slot_and_unavailable_staff():
    d = joint_demo(n=1)
    d["sections"][1]["options"].append(option("unqualified", "M2", "L", "Q", 1))
    d["teachers"].append(staff("Q", ["A"]))
    p = check_bounds(d, [{"S00000"}], (0, 1))
    assert p["failures"]["unavailable"] and p["failures"]["room"] and p["failures"]["teacher"]
    assert p["compatible"] == 1
    d["teachers"][1]["available"] = []
    p = check_bounds(d, [{"S00000"}], (0, 1))
    assert p["compatible"] == 0 and not list(brute(d))


def test_overlapping_seat_use_alias_and_other_grids_do_not_create_extra_people():
    d = capacity_demo(1, 2)
    d["courses"][0]["aliases"] = ["B"]
    d["students"][1]["requests"][0]["courses"] = ["B"]
    d["sections"][0]["options"].append(option("other", "M2", "R", "T", 1))
    d["sections"][0]["required"] = False
    before = digest(d)
    groups = [{"S00000", "S00001"}, {"S00001"}]
    p = check_bounds(d, groups, [0, 1, 2])
    assert p["dominated_grids"] == 1 and p["floors"][1]["upper"] == [1, 1]
    assert p["floors"][2]["possible_grids"] == 0 and digest(d) == before
    for key in ("grids", "first_rank", "covered_by", "upper"):
        q = deepcopy(p)
        q["supports"][0][key] = -1
        with pytest.raises(ValueError):
            verify_grid(d, groups, [0, 1, 2], q)


def test_independent_qualification_and_protected_individuals_block_a_false_witness():
    d = capacity_demo(1, 2)
    d["students"][0]["protected"] = True
    d["students"][1]["tags"] = []
    d["students"][0]["tags"] = ["auth"]
    d["courses"][0]["requires_tags"] = ["auth"]
    p = check_bounds(d, [{"S00000", "S00001"}, {"S00001"}], [1])
    assert p["floors"][0]["upper"] == [1, 1]  # explicitly optimistic on personal qualification
    receipt, result = seek.solve(d, 1, seconds=4, seed=260901, members={"S00001"})
    assert receipt["value"] == 0 and audit(d, result)["outcomes"]["S00000"]["complete"]
    short, missing = seek.solve(d, 1, seconds=0, seed=260901, members={"S00001"})
    assert not short["eligible"] and missing is None and short["status"] == "UNKNOWN"


def _checked_menus(d, p, *, signed=()):
    original = audit(d, p)
    loads = measure(d, original, daily=True)
    kwargs = dict(signed=signed, no_new=True)
    capacities, domains = rights.menus(d, p, original, loads, **kwargs)
    independent = back.rebuild(d, p, original, loads, **kwargs)
    assert independent == (capacities, domains)
    proofs = {}
    for role, menu in domains.items():
        proof = proofs[role] = rights.price_certificate(menu, capacities)
        assert back.verify_prices(menu, capacities, proof)
        reference = {k: [] for k in rights.CRITERIA}
        for alt, report in brute(d, p["open"]):
            if all(rights.items(a) in {item.signed for item in menu[u]} for u, a in alt["assignments"].items()):
                for k, v in rights.sums(report).items():
                    reference[k].append(v)
        assert all(max(reference[k]) == rec["upper"] for k, rec in proof["certificates"].items())
    return domains, proofs


def blocked():
    d = system("partial", 1)
    d.update(courses=[course(x) for x in "ABC"], rooms=[building(x, 1) for x in "ABC"],
             teachers=[staff(x, [x]) for x in "ABC"],
             sections=[section("a", "A", [option("only", "M1", "A", "A", 1)]),
                       section("b", "A", [option("only", "M2", "A", "A", 1)]),
                       section("c", "B", [option("only", "M1", "B", "B", 1)])],
             students=[person("s", ["A", "B", "C"])])
    plan = dict(input_hash=digest(d), open=dict.fromkeys("abc", "only"),
                assignments={"s": {"R1": [dict(course="A", sections=["a"])]}})
    return d, plan


def test_only_a_counterfactual_unsigned_switch_enables_more_partial_service():
    d, old = blocked()
    _, assays = _checked_menus(d, old)
    key = "request_units"
    assert [r["certificates"][key]["upper"] for r in assays.values()] == [1, 2, 1, 1]
    _, issued = _checked_menus(d, old, signed=[("s", "R1")])
    assert all(r["certificates"][key]["upper"] == 1 for r in issued.values())
    d["students"][0]["locked_sections"] = ["a"]
    old["input_hash"] = digest(d)
    _, frozen = _checked_menus(d, old)
    assert all(r["certificates"][key]["upper"] == 1 for r in frozen.values())


def test_exact_prices_sharpen_the_individual_count_and_certify_one_real_seat():
    d = capacity_demo(1, 2)
    d["courses"].append(course("B"))
    d["students"] = [person(k, ["A", "B"]) for k in "ij"]
    initial = dict(input_hash=digest(d), open=d["published"], assignments={"i": {}, "j": {}})
    domains, checks = _checked_menus(d, initial)
    record = checks["P"]["certificates"]["credits"]
    assert record["individual"] == 6 and record["upper"] == 3 and record["prices"]["A1"] > 0
    for key, wrong in (("scale", 0), ("prices", {"A1": -1}), ("prices", {"absent": 1}), ("upper", 2)):
        changed = deepcopy(checks["P"])
        changed["certificates"]["credits"][key] = wrong
        with pytest.raises(ValueError):
            back.verify_prices(domains["P"], {"A1": 1}, changed)
    receipt, plan = seek.solve(d, 0, criterion="credits", seconds=4, seed=260901,
                               grid=initial["open"], domain=domains["P"])
    result = audit(d, plan)
    assert receipt["value"] == 3 and result["valid"] and result["K"] == 0
    assert rights.sums(result)["components"] == 1
    assert checks["P+"]["certificates"]["credits"]["upper"] == 0


def test_term_guard_keeps_missing_workload_distinct_from_zero():
    d, plan = blocked()
    d["sections"][0]["homework_minutes"] = 0
    d["sections"][0]["workload_source"] = "hypothetical"
    plan["input_hash"] = digest(d)
    domains, _ = _checked_menus(d, plan)
    assert len(domains["Q"]["s"]) > 1 and len(domains["Q+"]["s"]) == 1
