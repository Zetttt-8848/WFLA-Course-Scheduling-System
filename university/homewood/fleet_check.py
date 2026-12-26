"""Independently replay a graded inventory in the full calendar. No solver import."""
from __future__ import annotations

from ..campus.protocol import digest
from .reserve_check import independent
from .verify_restore import occupancy


def fits(amounts, capacities):
    return len(amounts) <= len(capacities) and all(a<=b for a,b in zip(amounts,capacities))


def confirmed(actual, rooms, prior, observed, fleet, plan, *, prepared=None):
    base, options = prepared if prepared is not None else independent(actual,rooms,prior)
    if (len(plan) != len(actual) or len(prior) != len(actual) or len(options) != observed["affected"]
            or any(plan[i] != value for i,value in enumerate(prior) if i not in options)):
        raise ValueError("Different denominator or displaced unrelated course")
    if not fleet or sorted(fleet,reverse=True) != fleet or any(
            type(c) is not int or not 0 < c <= 460 for c in fleet):
        raise ValueError("Invalid reserve specifications")
    spare = {f"hypothetical-reserve-{j:03d}":c for j,c in enumerate(fleet,1)}
    peaks = [0]*len(fleet)
    held = {k:i for i,k in enumerate(spare)}
    reserved = 0
    for i, available in options.items():
        room = plan[i]
        if room in spare:
            peaks[held[room]] = max(peaks[held[room]],actual[i]["amount"])
            reserved += 1
        elif room is not None and room not in available:
            raise ValueError("Unusable local room")
    if peaks != sorted(peaks,reverse=True):
        raise ValueError("Inconsistent extra room indexing")
    active = [c for c in peaks if c]
    if len(active) < observed["lower"] or not fits(active,fleet):
        raise ValueError("Contradicts the size or the number of rooms")
    limits = rooms + [dict(room_id=k,capacity=c) for k,c in spare.items()]
    checked = occupancy(actual,limits,plan)
    rescued = sum(plan[i] is not None for i in options)
    required = (observed["target"]*len(options)+99)//100
    if (required != observed["required"] or rescued < required
            or checked["missing"] != base["missing"] - rescued
            or checked["missing"] != observed["previous_missing"]+len(options)-rescued
            or checked["assignment_hash"] != digest(plan)):
        raise ValueError("Wrong numerator, loss budget or placement hash")
    return dict(**checked, recovered=rescued, reserved_periods=reserved, sizes=active)


def envelope(solutions, dimension):
    return [max((r["sizes"][j] if j<len(r["sizes"]) else 0) for r in solutions) for j in range(dimension)]
