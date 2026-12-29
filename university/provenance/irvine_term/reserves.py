"""An interval calculation on *printed* new-student reservations.

This sensitivity has no institutional permissions and emits no solver seats.
The observations and the conditional calculation stay separate.
"""
from collections import Counter

from ..relocations.review import require
from .source import POSITIONS


def conditional(cap, held, own, state):
    """Bounds for additional continuing students, under a reserved minimum.

    Every already enrolled person stays. In an OPEN section a currently
    enrolled new student may consume a protected place. In a NewOnly section
    the displayed restriction precludes all new continuing registrations.
    Unknown rules and impossible counts have no interval.
    """
    if any(type(n) is not int or n < 0 or n > cap for n in (cap, held, own)):
        return None
    if state == "NewOnly":
        return 0, 0
    if state != "OPEN":
        return None
    free = cap - own
    return max(0, free - held), min(free, cap - held)


def compare(window, week):
    """Inspect the entire set of printed positive Nor entries among UG codes."""
    selected = [t for t in window if t.undergraduate and t.reserved]
    current = {t.code: t for t in week}
    require(selected and len(current) == len(week), "No reserve example or duplicate codes")
    require({(r.page, r.token, r.kind, r.cap, r.reserved) for r in selected} == {
        (POSITIONS["Uni_Stu_08"], "7", "Sem", 20, 10)
    }, "Revisit the scope of positive printed reservations")
    require(all(t.code in current and current[t.code][:8] == t[:8] for t in selected),
            "Cannot pair the reservation observations")
    second = [current[t.code] for t in selected]
    require(all(not t.peers and t.combined is None for t in selected + second),
            "Cross-list group may share reservations")
    require(all(t.reserved is None for t in second),
            "New-student quantity now available in May")
    frequency = Counter((t.status, t.own) for t in selected)
    totals = [conditional(t.cap, t.reserved, t.own, t.status) for t in selected]
    require(None not in totals, "Unmodelled case in the sensitivity")

    def amounts(rows):
        return dict(codes=len(rows), max_sum=sum(t.cap for t in rows),
                    enrollments=sum(t.own for t in rows), requests=sum(t.requests for t in rows),
                    statuses=dict(sorted(Counter(t.status for t in rows).items())),
                    above_max=sum(t.own > t.cap for t in rows),
                    max_histogram=dict(sorted(Counter(str(t.cap) for t in rows).items())))

    return dict(page=POSITIONS["Uni_Stu_08"], course="7", component="Sem",
                february=dict(**amounts(selected), held_each=selected[0].reserved,
                              by_status_enrollment=[[s, k, n] for (s, k), n in sorted(frequency.items())]),
                may=dict(**amounts(second), held_each=None),
                model=dict(continuing_min=sum(pair[0] for pair in totals),
                           continuing_max=sum(pair[1] for pair in totals),
                           caveat="conditional_no_other_constraints"),
                authorized_capacity=None)


def verify(data):
    before = data["february"]
    after = data["may"]
    require(data["page"] == POSITIONS["Uni_Stu_08"] and data["course"] == "7"
            and before["codes"] == after["codes"] and after["held_each"] is None
            and data["authorized_capacity"] is None, "Invalid case scope")
    require(len(before["max_histogram"]) == 1 and before["held_each"] > 0,
            "No uniform maximum or reservation")
    cap = int(next(iter(before["max_histogram"])))
    hold = before["held_each"]
    freq = Counter()
    total, lower, upper = 0, 0, 0
    for state, n, count in before["by_status_enrollment"]:
        require(type(count) is int and 0 < count <= before["codes"]
                and type(n) is int and 0 <= n <= cap and cap <= 10000
                and state in {"OPEN", "NewOnly"}, "Unexpected enrollment histogram")
        freq[state] += count
        total += n * count
        # Independent finite reconstruction. Choose how many existing students
        # are new, then retain the unfilled part of the new-student quota.
        options = []
        for incumbent_new in range(n+1):
            remaining = max(hold-incumbent_new, 0)
            potential = max(0, cap-n-remaining)
            options.append(potential if state == "OPEN" else 0)
        lower += count*min(options)
        upper += count*max(options)
    require(dict(freq) == before["statuses"] and sum(freq.values()) == before["codes"]
            and total == before["enrollments"] and before["max_sum"] == cap*before["codes"]
            and data["model"] == dict(continuing_min=lower, continuing_max=upper,
                                     caveat="conditional_no_other_constraints"),
            "The conditional range does not replay")
    for phase in (before, after):
        require(sum(int(k)*v for k, v in phase["max_histogram"].items()) == phase["max_sum"]
                and sum(phase["statuses"].values()) == sum(phase["max_histogram"].values()) == phase["codes"]
                and 0 <= phase["above_max"] <= phase["codes"], "Bad reservation totals")
    return data
