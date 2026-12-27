"""Exhaustive and adversarial checks for the third fixed-time room study."""
from copy import deepcopy
from itertools import combinations, product
from random import Random
from time import monotonic
from types import SimpleNamespace

import pytest

from .audit import Rejected
from .calendar import Bundle, minutes
from .dual import bound, DENOMINATOR
from .decompose import quality, prefix
from .move import cost, _edges
from .price_review import first_free, verify_case
from .price_search import solve
from .relax import contests
from .test_decompose import _brute


def sample(occurrences, options, ug=None, local=False):
    targets = {t for offers in options.values() for t in offers}
    rooms = {t:dict(capacity=10 + i*3, building="closed" if local and i == 1 else "dest")
             for i,t in enumerate(sorted(targets))}
    blocks = {}
    for k,bits in occurrences.items():
        rooms[k] = dict(capacity=10, building="closed")
        blocks[k] = Bundle(k,k,(k,),bits,bits if ug is None else ug[k])
    return SimpleNamespace(bundles=blocks, rooms=rooms)


def check(c, offers, result):
    price = {(k,t):cost(c,k,t) for k in offers for t in offers[k]}
    benefit = {k:(minutes(b.ug), minutes(b.bits)) for k,b in c.bundles.items()}
    def overlap(a,b):
        return c.bundles[a].bits & c.bundles[b].bits
    return verify_case(offers, price, benefit, overlap, result)


def test_augmenting_graph_and_cover_sweep():
    for adj in product(range(8),repeat=3):
        contenders = {t:{x for x in range(3) if (adj[i] >> x)&1} for i,t in enumerate("abc")}
        assert first_free("abc",contenders) == prefix("abc",contenders)
    menu = {k:tuple("ABC") for k in "pqr"}
    # Every pair intersects, although no single tick belongs to all three.
    c = sample(dict(p=3, q=6, r=5), menu)
    assert sorted(contests(_edges(c,menu))) == [(k, ["p","q","r"]) for k in "ABC"]
    r = solve(c,menu,monotonic()+5)
    assert check(c,menu,r)["all_exact"] and r["objectives"] == [30,30,3,9]
    phase = r["stages"][0]["movement"]
    assert phase["receipt"]["fees"] and phase["lower"] == phase["value"]
    for version in ("wrong_cost", "reused_room", "rate", "optimism", "domain"):
        edited = deepcopy(r)
        p = edited["stages"][0]["movement"]
        if version == "wrong_cost":
            p["value"] += 1
        elif version == "reused_room":
            edited["mapping"]["p"] = edited["mapping"]["r"]
        elif version == "rate":
            p["receipt"]["fees"][0][2] = -1
        elif version == "optimism":
            p["lower"] += 1
        else:
            edited["reduction"]["initial"] += 1
        with pytest.raises(Rejected):
            check(c,menu,edited)


def test_no_fractional_rescue_or_double_counting():
    menu = {k:["R"] for k in "ab"}
    costs = {("a","R"):-3, ("b","R"):-4}
    tax = dict(fees=[["R",["a","b"],3*DENOMINATOR-1]], price=0)
    assert bound(menu,costs,lambda *_:True,tax) == -4
    assert bound(menu,costs,lambda *_:True,dict(fees=[],price=0)) == -7
    with pytest.raises(Rejected, match="Nonexclusive"):
        bound(menu,costs,lambda *_:False,tax)
    for fee in (["R",["a","a"],1], ["R",["a","b"],True], ["Q",["a","b"],10]):
        with pytest.raises(Rejected):
            bound(menu,costs,lambda *_:True,dict(fees=[fee],price=0))


def test_partial_conflicts_and_all_four_priorities():
    rng = Random(270612)
    trials = short = 0
    for i in range(96):
        bits = {k:rng.randrange(1,32) for k in "abcde"}
        ug = {k:b & rng.randrange(32) for k,b in bits.items()}
        menu = {k:[t for t in "XYZ" if rng.randrange(5)] for k in bits}
        c = sample(bits, menu, ug, local=bool(i%2))
        expected = _brute(c, menu)
        outcome = solve(c,menu,monotonic()+5)
        assert quality(c,outcome["mapping"]) == expected
        assert outcome["status"] in ("DIRECT","OPTIMAL")
        verified = check(c,menu,outcome)
        assert verified["all_exact"] == outcome["certified"]
        short += len(outcome["mapping"]) < sum(bool(x) for x in menu.values())
        edges = list(_edges(c,menu))
        expected_pairs = {(t,*sorted((a,b))) for a,b,ts in edges for t in ts}
        actual_pairs = {(t,a,b) for t,row in contests(edges) for a,b in combinations(row,2)}
        assert expected_pairs == actual_pairs
        trials += 1
    assert trials == 96 and short > 0


def test_expired_search_cannot_invent_a_proof():
    menu = {k:["X"] for k in "pq"}
    c = sample(dict(p=3,q=1),menu)
    result = solve(c,menu,monotonic()-1)
    assert result["status"] == "INCUMBENT" and not result["certified"]
    assert not check(c,menu,result)["coverage_exact"]


def test_complete_interventions_on_a_small_development_calendar():
    from .calendar import Calendar
    from .audit import Independent
    from .test_calendar import toy
    from .move import events, fitting, MODES
    from .priced import intervention
    from .price_review import review

    inputs = toy()
    campus, checker = Calendar(inputs), Independent(inputs)
    options = fitting(campus)
    hits = set()
    for event, mode in product(events(campus), MODES):
        plan = intervention(campus, checker, options, event, mode)
        assert plan["bound_check"] == review(checker, event.name, mode, plan)
        assert plan["certified"] and plan["bound_check"]["all_exact"]
        hits.add((event.name, mode))
        changed = deepcopy(plan)
        changed["objectives"][0] += 1
        with pytest.raises(Rejected):
            checker.review(event.name, mode, changed)
    assert len(hits) == (len(campus.rooms)+len({r["building"] for r in campus.rooms.values()})+1)*3
