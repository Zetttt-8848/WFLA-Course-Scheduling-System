"""Rebuild each proposed assignment from source projections, independently of the clock search."""

from __future__ import annotations

from collections import Counter, defaultdict
from itertools import combinations

from ...berkeley.econ_check import compare
from ...campus.protocol import digest
from ...policies import austin_bio_flex as biology, austin_exceptions as changes, austin_ugs_dates as dates
from .. import neuro_data as data
from ..neuro_audit import Audit, minute
from ..neuro_fixed import Commitments, LaterEvents
from . import KEYS, PROTECT, as_tuple, require, v1


def later_sources(rows, docs):
    # Read additional evidence separately. Never modify admission, rooms or the v1 date holds.
    biology.verify(rows, docs)
    dates.verify(rows, docs)
    changes.overlay(rows, docs, clocks="syllabus")
    return {
        "p97_lecture": set(dates.SEMINARS) - {dates.RELATED},
        "p97_related": {dates.RELATED},
        "p97_extra": {dates.attendance()["unique"]},
        "p98_omitted": {v["unique"] for v in changes.omissions()},
        "p98_revised": {v["unique"] for v in changes.revised()},
        "p98_exception": {v["unique"] for v in changes.exceptions()},
        "p99_home": set(biology.HOME),
    }


def check_guards(prior, now, policy):
    require(set(prior) == set(now), "Service identity changed")
    for k in prior:
        a, b = prior[k], now[k]
        require(set(a) == set(b) == set(KEYS), "Unreviewed workload fields")
        require(all(b[KEYS[i]] <= a[KEYS[i]] for i in PROTECT[policy]), "Personal guard violated")


def renewed(path, watch, original_finals):
    used = set(path)
    result = {label: int(bool(used & numbers)) for label, numbers in watch.items()}
    result["p99_final_clash"] = 0
    for u in used.intersection(biology.HOME):
        day, a, b = biology.FINAL[biology.HOME[u]]
        require(u not in original_finals, "BIO final already part of parent edition")
        result["p99_final_clash"] = int(any(
            d == day and max(s, minute(a)) < min(t, minute(b))
            for k in used if k in original_finals for d, s, t in [original_finals[k]]))
    return result


def disjoint(rows, courses):
    """Check exact registration and room competition from the audit's raw dated intervals."""
    by_room = defaultdict(list)
    for i, path in enumerate(courses):
        for uid in path:
            for day, meetings in rows[uid].items():
                for start, end, site, room in meetings:
                    by_room[day, site, room].append((start, end, i))
    blocked = {(i, j) for (i, a), (j, b) in combinations(enumerate(courses), 2)
               if set(a).intersection(b)}
    for periods in by_room.values():
        for (a, b, i), (s, t, j) in combinations(periods, 2):
            if i != j and a < t and s < b:
                blocked.add((min(i, j), max(i, j)))
    return [list(p) for p in sorted(blocked)]


class Review:
    def __init__(self, raw, parent):
        settings = parent["key"]
        edition, rotation, gap = settings
        self.study = data.prepare(*raw, *settings)
        self.audit = Audit(*raw, *settings)
        self.held = Commitments(data.edition_rows(*raw, edition), rotation)
        self.events = LaterEvents(self.audit.raw)
        self.watch = later_sources(*raw)
        checked = self.audit.crosscheck(self.study)
        proof = self.audit.daily_certificate()
        summary = dict(source=self.study.source, admitted=len(self.audit.time), excluded=len(self.study.exclusions),
                       excluded_reasons=dict(Counter(r for rs in self.study.exclusions.values() for r in rs)),
                       exclusion_digest=digest(self.study.exclusions), domain_sizes=list(map(len, self.study.domains)),
                       complete=checked, fixed=self.held.baseline, personal_bound=proof)
        require(summary == parent["summary"], "Source coverage, exclusions or fixed commitments changed")
        self.floor = proof["peak_lower"]
        self.index = {k: i for i, k in enumerate(sorted(self.audit.raw))}
        self.names = tuple(sorted(self.audit.raw))
        _, self.groups = self.audit.bound(1, 1)
        self.pools = {code: i for i, group in enumerate(self.groups) for code in group}
        require(len(self.pools) == sum(map(len, self.groups)), "Overlapping CS groups")
        require(set(self.pools) == {k for k, slot in self.audit.group.items() if slot == 0},
                "Missing principal registration")
        self.order = [data.ORDER[i] for i in (1, 0, 2, 3, 4, 5)]
        self.routes = {}
        self.details = []
        self.controls = {}
        self.protected = {}
        for case in parent["cases"]:
            n, q = case["N"], case["q"]
            plans = {}
            loads = []
            for mode in v1.MODES:
                original = case[mode]
                plan = v1.restore(original["plan"], n)
                record, profile = v1.recount(self.audit, self.held, self.events, n, q, plan,
                                             loads[0] if loads else None)
                require(all(original[k] == v for k, v in record.items()), "Parent physical replay changed")
                plans[mode] = self.encode(plan)
                loads.append(profile)
            require(case["paired"] == compare(*loads, guarded=True), "Parent profiles differ")
            require(all(v["peak"] == self.floor and v["adjacent"] == 0 for v in loads[1].values()),
                    "Original routes lack the shared primary bound")
            self.controls[n, q] = plans
            self.protected[n, q] = loads[1]
        # A single simultaneous q=1 record, in registration order, supplies the construction.
        # Do not collect individually successful routes from different quotas, people or panels.
        first_n = min(v1.CFG["cohort_sizes"])
        base = self.decode(self.controls[first_n, 1]["protected"])
        self.template = [path for path in base if path]
        require(len(self.template) == len(self.groups) and not disjoint(self.audit.time, self.template),
                "Missing simultaneous unit witness")

    def add(self, path):
        if not path:
            return None
        if path not in self.routes:
            self.routes[path] = len(self.routes)
            require([self.audit.group[u] for u in path] == self.order, "Unexpected course order")
            measured = self.audit.test_number_set(path)
            require(measured == data.route_load(self.study, path), "Workload disagreement")
            p95 = self.events.evaluate(path)
            later = renewed(path, self.watch, self.audit.final)
            values = dict(keys=[self.index[u] for u in path], pool=self.pools[path[0]],
                          metrics=list(as_tuple(measured)), parent_finals=sum(k in self.audit.final for k in path),
                          route_hash=digest(path), later={**p95, **later})
            self.details.append(values)
        return self.routes[path]

    def encode(self, plan):
        return [[quantity, self.add(tuple(path))] for quantity, path in v1.pack(plan)]

    def decode(self, blocks):
        return [tuple(self.names[j] for j in self.details[key]["keys"]) if key is not None else ()
                for count, key in blocks for _ in range(count)]

    def blocks(self, n, q):
        active = []
        ended = False
        for size, key in self.controls[n, q]["protected"]:
            if key is None:
                ended = True
                continue
            require(not ended, "Unexpected interleaved service in parent cohort")
            path = tuple(self.names[i] for i in self.details[key]["keys"])
            active.append((size, path, tuple(self.details[key]["metrics"])))
        return active

    def witness(self, n, q, plan, policy=None):
        old = self.protected[n, q] if policy else None
        evaluated, actual = v1.recount(self.audit, self.held, self.events, n, q, plan, old)
        audit = evaluated["audit"]
        require(audit["room_cut"] == self.groups and not audit["hard_violations"], "Incorrect capacity cut")
        if policy:
            check_guards(old, actual, policy)
        encoded = self.encode(plan)
        require(self.decode(encoded) == plan, "Ordinal round trip failed")
        # Use a second room test to enforce freezing a whole chosen route after each block.
        require(not disjoint(self.audit.time, list(dict.fromkeys(v for v in plan if v))),
                "Locked number or dated room used by a later block")
        return dict(blocks=encoded, assignment_hash=audit["assignment_hash"], calendar_hash=audit["timetable_hash"],
                    maximum_use=audit["max_pool_use"], known_finals=audit["known_finals"],
                    missing_finals=audit["missing_finals"], unique_numbers=audit["distinct_numbers"],
                    missing_labels=audit["numbers_missing_some_staff"], held=evaluated["held"],
                    p95=evaluated["later_events"], hard=audit["hard_violations"], N=n, K=audit["K"],
                    q=q, upper=audit["coverage_upper"], credits=audit["credit_total"])

    def cert(self):
        return dict(routes=self.details, conflicts=disjoint(self.audit.time, list(self.routes)),
                    number_count=len(self.index), principal=[[self.index[u] for u in g] for g in self.groups],
                    controls=[self.controls[k] for k in v1.cohorts()])
