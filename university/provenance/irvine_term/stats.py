"""Aggregate a quarterly snapshot and reconcile its margins with CSE."""
from __future__ import annotations

from collections import Counter
import re

from ...campus.protocol import digest
from ..relocations.review import require
from ..request_supply import irvine
from .aliases import census
from .source import CLOCK, PAGES, POSITIONS

STATS = (
    "codes lower upper other recreation ug zero_units lab_or_disc zero_lab_or_disc "
    "open full waiting new_only own requests below equal above shortfall own_above_max "
    "max_zero max_999 marked standing_or_major grades grad_rule major permission prerequisite "
    "queue_visible queue_nonzero queue_off queue_na nor_visible nor_nonzero "
    "tba_clock tba_place online_place single_clock other_clock tba_any shared"
).split()
OPTIONAL = {"wl_sum": "queue_visible", "nor_sum": "nor_visible"}
DIVISIONS = ("lower", "upper", "other", "recreation")
STATUS = {"OPEN": "open", "FULL": "full", "Waitl": "waiting", "NewOnly": "new_only"}
# Rstr indicators overlap and are not an eligibility evaluation.
RULE = {"grades": "EFGHIJ", "grad_rule": "K", "major": "LMNO",
        "permission": "BX", "prerequisite": "A"}


def totals(records):
    """The first five fields describe the index. Other fields use UG-coded rows only."""
    n = dict.fromkeys([*STATS, *OPTIONAL], 0)
    for r in records:
        n["codes"] += 1
        division = r.division
        n[division] += 1
        if division not in ("lower", "upper"):
            continue
        n["ug"] += 1
        n["zero_units"] += r.units == "0"
        n["lab_or_disc"] += r.kind in {"Lab", "Dis"}
        n["zero_lab_or_disc"] += r.units == "0" and r.kind in {"Lab", "Dis"}
        n[STATUS[r.status]] += 1
        n["own"] += r.own
        n["requests"] += r.requests
        n["below" if r.requests < r.own else "equal" if r.requests == r.own else "above"] += 1
        n["shortfall"] += max(0, r.own - r.requests)
        n["own_above_max"] += r.own > r.cap
        n["max_zero"] += r.cap == 0
        n["max_999"] += r.cap == 999
        letters = set(re.findall("[A-Z]", r.limit))
        n["marked"] += bool(letters)
        n["standing_or_major"] += bool(letters.intersection("EFGHIJKLMNO"))
        for tag, group in RULE.items():
            n[tag] += bool(letters.intersection(group))
        n["queue_off"] += r.switched_off is not None
        n["queue_na"] += r.queue is None and r.switched_off is None
        if r.queue is not None:
            n["queue_visible"] += 1
            n["queue_nonzero"] += r.queue > 0
            n["wl_sum"] += r.queue
        if r.reserved is not None:
            n["nor_visible"] += 1
            n["nor_nonzero"] += r.reserved > 0
            n["nor_sum"] += r.reserved
        time_unknown, room_unknown = "TBA" in r.clock, "TBA" in r.place
        n["tba_clock"] += time_unknown
        n["tba_place"] += room_unknown
        n["tba_any"] += time_unknown or room_unknown
        n["online_place"] += "ON LINE" in r.place
        single = bool(CLOCK.fullmatch(r.clock))
        n["single_clock"] += single
        n["other_clock"] += not time_unknown and not single
        n["shared"] += bool(r.peers)
    for label, dependent in OPTIONAL.items():
        if not n[dependent]:
            n[label] = None
    return n


def cse_check(counts, rows, day):
    """Independently locate the published CSE subgraph in the complete scan."""
    cse_pages = {POSITIONS[k] for k in irvine.CSE}
    ids = {v.code for v in rows if v.page in cse_pages}
    linked = [v for v in rows if v.code in ids or not ids.isdisjoint(v.peers)]
    require(all(v.undergraduate and v.switched_off is None for v in linked),
            "Historical CSE reporting boundary changed")
    tables = {}
    for stem, offset in irvine.OFFSETS.items():
        require(POSITIONS[stem] == offset + 1, "CSE directory changed")
        selected = []
        for item in linked:
            if item.page == offset + 1:
                selected.append([int(item.code), item.token if item.page in cse_pages else None,
                                 item.kind, item.cap, item.own, item.combined, item.queue,
                                 item.requests, [int(k) for k in item.peers], item.status])
        tables[stem] = dict(rows=sorted(selected), advertised=counts[offset], scanned=counts[offset])
    review = irvine.snapshot(dict(directory=irvine.uri(day), index=counts, pages=tables), day)
    expected = irvine.load()["observations"][irvine.DATES.index(day)]
    require(review == expected, "The complete scan disagrees with the earlier CSE review")
    return review["selected_digest"]


def summarize(counts, records, day):
    by_page = {p.ordinal: [] for p in PAGES}
    for row in records:
        by_page[row.page].append(row)
    require(counts == [len(g) for g in by_page.values()], "Index, page totals differ")
    ug = [r for r in records if r.undergraduate]
    units = {page.ordinal: page.unit for page in PAGES}
    out = dict(date=day, directory=irvine.uri(day), index_digest=digest(counts),
               cse_replay=cse_check(counts, records, day),
               records_digest=digest(sorted(records, key=lambda r: r.code)),
               total=totals(records), by_page=[totals(g) for g in by_page.values()],
               by_unit={u: totals(v for v in records if units[v.page] == u)
                        for u in dict.fromkeys(units.values())},
               by_type={c: totals(v for v in ug if v.kind == c) for c in sorted({r.kind for r in ug})},
               by_division={d: totals(v for v in ug if v.division == d) for d in DIVISIONS[:2]},
               limits=dict(sorted(Counter(r.limit or "none" for r in ug).items())),
               links=census(records, PAGES))
    return out


def transition(earlier, later):
    """Compare printed identities only. No linkage across students is possible."""
    first, second = ({x.code: x for x in data} for data in (earlier, later))
    before = {k for k, v in first.items() if v.undergraduate}
    after = {k for k, v in second.items() if v.undergraduate}
    common = before & after
    same = {k for k in common if first[k][:6] == second[k][:6]}
    a, b = [first[k] for k in sorted(same)], [second[k] for k in sorted(same)]
    require(len(a) == len(b), "Comparison identity changed")

    def changed(fields):
        return sum(any(getattr(x, f) != getattr(y, f) for f in fields)
                   for x, y in zip(a, b, strict=True))

    return dict(earlier_codes=len(before), later_codes=len(after), stable=len(same),
                earlier_only=len(before - after), later_only=len(after - before),
                reassigned=len(common - same), clock=changed(["clock"]), room=changed(["place"]),
                clock_or_room=changed(["clock", "place"]), cap=changed(["cap"]),
                restrictions=changed(["limit"]), peers=changed(["peers"]),
                own_down=sum(x.own > y.own for x, y in zip(a, b, strict=True)),
                requests_down=sum(x.requests > y.requests for x, y in zip(a, b, strict=True)),
                before_own=sum(t.own for t in a), after_own=sum(t.own for t in b),
                before_requests=sum(t.requests for t in a), after_requests=sum(t.requests for t in b),
                state=dict(sorted(Counter(x.status+" -> "+y.status
                                          for x, y in zip(a, b, strict=True)).items())))
