"""Independent integer bounds for a room assignment with optional omissions.

For each contest C at one room, at most one move can be selected. Adding a
nonnegative tax times (occupancy(C) - 1) can only lower a minimization cost.
If the accepted utility must equal U, add a free multiplier times (U - utility).
The relaxed minimum then separates by teaching block. Arbitrarily imprecise
LP multipliers are safe after checking the contests and using integer arithmetic.
"""
from __future__ import annotations

from itertools import combinations

from .audit import require

DENOMINATOR = 10**12


def coefficients(offers, benefit, cost):
    """Encode the two priority pairs separately, bounding each subordinate total."""
    room_time = sum(benefit[k][1] for k in offers)
    gain = {k:benefit[k][0] * (room_time + 1) + benefit[k][1] for k in offers}
    extra = sum(max(cost[k,t][1] for t in targets) for k,targets in offers.items())
    loss = {(k,t):cost[k,t][0]*(extra+1) + cost[k,t][1] for k in offers for t in offers[k]}
    require(all(0 < x < 2**52 for x in gain.values()) and
            all(0 <= x < 2**52 for x in loss.values()) and
            sum(gain.values()) < 2**52 and sum(loss.values()) < 2**52,
            "Use separate stages for a larger objective")
    return gain, loss


def bound(offers, objective, simultaneous, receipt, *, all_required=False, fixed=None):
    """A lower bound in integer objective units, using no LP solver or floats."""
    require(set(receipt) == {"fees", "price"} and isinstance(receipt["fees"], list), "Bad dual data")
    price = receipt["price"]
    require(type(price) is int and (fixed is not None or price == 0), "Price without an equality")
    amounts = {edge: DENOMINATOR * value for edge, value in objective.items()}
    require(set(amounts) == {(k,t) for k in offers for t in offers[k]} and
            all(type(x) is int for x in amounts.values()), "Incomplete cost domain")
    total = 0
    if fixed is not None:
        gains, target = fixed
        require(type(target) is int and gains.keys() == offers.keys() and
                all(type(x) is int for x in gains.values()), "Wrong coverage equality")
        total = price * target
        for k, t in amounts:
            amounts[k,t] -= price * gains[k]
    for t, members, fee in receipt["fees"]:
        require(type(fee) is int and fee > 0 and isinstance(members, list) and
                len(set(members)) == len(members) >= 2, "Invalid price or repeated block")
        require(all((k,t) in amounts for k in members), "Priced assignment outside the model")
        require(all(simultaneous(a,b) for a,b in combinations(members, 2)), "Nonexclusive assignments")
        for k in members:
            amounts[k,t] += fee
        total -= fee
    for k, targets in offers.items():
        best = min(amounts[k,t] for t in targets)
        total += best if all_required else min(0, best)
    return -((-total) // DENOMINATOR)
