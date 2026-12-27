"""A necessary changeover condition. Never certifies an actual timetable."""
from __future__ import annotations

from itertools import product

from ....verify import require

TRANSFERS = (0, 5, 10, 15, 20)
OVERRUNS = ((0,0), (1,0), (0,1), (1,1), (5,0), (0,5), (5,5))


def changeover(gaps, travel, overrun=(0,0)):
    """Travel and additional lateness are directional integer minutes.

    Keep days, durations and each day's order fixed. For the isolated pair, let
    delta be the uniform shift of the second course on day one minus that of
    the first, with positive values meaning later. On day two the order is
    reversed. The test adds delta to one interval and subtracts it from the
    other. No actual meeting is moved by this function.
    """
    for pair in (gaps, travel, overrun):
        require(type(pair) in (tuple,list) and len(pair) == 2 and all(type(x) is int and x >= 0 for x in pair),
                "expected two nonnegative minute counts")
    margin = [g-t-d for g,t,d in zip(gaps,travel,overrun,strict=True)]
    low, high = -margin[0], margin[1]
    return dict(tue_minutes=travel[0], thu_minutes=travel[1], tue_overrun=overrun[0], thu_overrun=overrun[1],
                tue_margin=margin[0], thu_margin=margin[1], necessary_delta_min=low, necessary_delta_max=high,
                combined_deficit=max(0,low-high), current_windows_sufficient=min(margin) >= 0,
                rigid_order_impossible=low>high, minimum_relative_shift_bound=max(0,low,-high) if low<=high else None,
                confirmed_transfer=None, approved_move=None, recovery=None, pass_95=None)


def cases(observations):
    require(len(observations) == 2 and observations[0]["first"] == observations[1]["second"] and
            observations[1]["first"] == observations[0]["second"] and
            [r["day"] for r in observations] == ["Tue","Thu"], "not a two-day reversal")
    gaps = tuple(row["gap"] for row in observations)
    return [changeover(gaps,pair,d) for pair in product(TRANSFERS,repeat=2) for d in OVERRUNS]
