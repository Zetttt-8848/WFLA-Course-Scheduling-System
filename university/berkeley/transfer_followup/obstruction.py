"""Post-run explanation, independent of the flow engine. No search or new proposals."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date

from ...campus.runner import read
from ..linked_followup import calendar_check as cc
from ..linked_followup.source import require, sources
from .archive import RELEASE, quick
from .panel import A, M


def adjacency(calendar, path):
    daily = defaultdict(list)
    for k in (A, M, *path.split("+")):
        for d, a, b, *_ in calendar[k]:
            daily[d].append((a, b))
    count = 0
    for periods in daily.values():
        periods.sort()
        for (x, y), (u, v) in zip(periods, periods[1:]):
            require(u >= y, "Prior class overlap")
            count += int(min(y-x, v-u) >= 75 and u-y < 20)
    return count


def explain(bundle):
    successful, seen = set(), {}
    tests = defaultdict(list)
    for origin, arm, row in quick(bundle):
        require(row["in_budget"], "Budget-limited record")
        seen[origin.index] = origin
        if row["result"]["conditional_K"] is not None:
            successful.add(origin.index)
        if row["identity"]["treatment"] == "move_100a":
            tests[origin.index].append((arm, row["result"]))
    cases = Counter()
    for index in sorted(set(seen)-successful):
        origin = seen[index]
        require(origin.control == 1200 and origin.share in (50, 100), "Different obstruction")
        actual = cc.rebuild(origin.pair, dict(origin.clocks))
        paths = Counter(prior for (_, group, _), prior in zip(origin.roster, origin.assignments, strict=True)
                        if group == ("ECON 100A", "ECON 140") and prior)
        require(paths and all(adjacency(actual, path) == 0 for path in paths), "Earlier long adjacency")
        # Independent of membership, the new 10-minute gap cannot fit a required discussion.
        durations = [end-start for k, rec in sources()[0].items()
                     if rec["parent"] in (A, M) and rec["component"] == "DIS"
                     for _, start, end, *_ in actual[k]]
        require(min(durations) > 10, "A discussion might fit between the lectures")
        n = sum(paths.values())
        require(len(tests[index]) == 2, "Missing one- or two-day comparison")
        for arm, result in tests[index]:
            require((arm.a, arm.m) == (1110, 1200) and result["deficit"] == result["no_option"] == n
                    and result["fixed_guard"] == n and not result["fixed_attendance"], "Different deficit")
            changed = 0
            for event, other in zip(actual[A], actual[M], strict=True):
                d, start, end, *_ = event
                require(other[0] == d and end-start == other[2]-other[1] == 80
                        and other[1]-end == 100 and other[1]-(arm.a+90) == 10, "Timing drift")
                if arm.days == "MW" or date.fromisoformat(d).weekday() == 2:
                    changed += 1
            require(changed == (13 if arm.days == "W" else 26), "Contact count")
        cases[origin.share, n] += 1
    return [dict(pairing_percent=g, protected_pair=n, origins=count,
                 old_adjacency=0, forced_at_least_w=13, forced_at_least_mw=26)
            for (g, n), count in sorted(cases.items())]


if __name__ == "__main__":
    print(explain(read(RELEASE)))
