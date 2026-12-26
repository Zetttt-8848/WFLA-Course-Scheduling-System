"""Exact comparison of the worst served demographic group, without rounded thresholds."""
from __future__ import annotations

from math import lcm

from .schema import Invalid


def resolution(sizes):
    """Strictly order every pair of distinct feasible integer ratios.

    A common multiple gives exact spacing. Otherwise different fractions with
    denominators <= n differ by at least 1/n², so their floors on that grid
    are distinct. The coverage check itself always compares integer products.
    """
    maximum=max(sizes)
    grid=1
    if maximum<=0:
        raise Invalid("Empty coverage group")
    for value in sorted(set(sizes)):
        if value<=0:
            raise Invalid("Empty coverage group")
        grid=lcm(grid,value)
        if grid>maximum*maximum:
            grid=maximum*maximum
            break
    if 2*grid*maximum>=(1<<62):
        raise Invalid("Exact worst-group ratio too large for the integer backend")
    return grid


def attach(model,groups):
    """Channel each group total once. Multiple majors never alter the global K."""
    sizes={name:sum(n for n,v in terms) for name,terms in groups.items()}
    scale=resolution(list(sizes.values()))
    worst=model.new_int_var(0,scale,"guaranteed share")
    for name,terms in groups.items():
        total=sizes[name]
        served=model.new_int_var(0,total,"group complete")
        model.add(served==sum(v for n,v in terms))
        model.add(scale*served>=total*worst)
    return worst,scale


def ensure_floor(value):
    if (not isinstance(value,dict) or set(value)!={"K","required_met"} or
            any(type(v) is not int or not 0<=v<(1<<50) for v in value.values())):
        raise Invalid("Supply integer lower bounds for complete students and mandatory units")
    return dict(value)
