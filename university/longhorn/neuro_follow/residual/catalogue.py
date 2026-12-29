"""Complete classroom and shared-seat alternatives only where the arithmetic bound leaves room."""

from __future__ import annotations

from collections import Counter, defaultdict
from time import monotonic

from ...neuro_data import simultaneous
from ...neuro_audit import minute
from ..events.rules import gate, restricted
from ..routes import Clocks
from . import KEYS, as_tuple, digest, require


def compile_menu(review, deadline):
    study = restricted(review.study)
    book = Clocks(study, review.floor, deadline)
    require(book.halt is None, "Incomplete primary clock set")
    heads = {k: sorted(review.index[v] for v in group) for k, group in book.choice.items()}
    rows = sorted([[[heads[h][0] for h in code], list(score)]
                   for bucket in book.buckets for score, code in bucket])
    active = {k for codes, _ in rows for k in codes}
    classes = sorted(v for v in heads.values() if v[0] in active)
    used = {k for group in classes for k in group}
    overlaps = {frozenset(review.index[v] for v in group if review.index[v] in used)
                for group in simultaneous(study)}
    maximal = []
    for key in sorted(overlaps, key=lambda s: (-len(s), sorted(s))):
        if len(key) > 1 and not any(key <= prev for prev in maximal):
            maximal.append(key)
    resources = sorted([sorted(v) for v in maximal] + [[k] for k in used])
    require(monotonic() <= deadline, "Preparation expired")
    return dict(classes=classes, profiles=rows, resources=resources)


def source_classes(review):
    """Independently sort concrete choices by actual date, clock, building, final and CS group."""
    from ....policies import austin_bio_flex

    audit = review.audit
    found = defaultdict(list)
    for uid, calendar in audit.time.items():
        if gate(audit, (uid,)):
            continue
        dates = tuple((d, s, t, building) for d, spans in sorted(calendar.items()) for s, t, building, _ in spans)
        final = audit.final.get(uid)
        if uid in austin_bio_flex.HOME:
            d, a, b = austin_bio_flex.FINAL[austin_bio_flex.HOME[uid]]
            final = d, minute(a), minute(b)
        found[audit.group[uid], dates, review.pools.get(uid), final].append(review.index[uid])
    return {min(group): sorted(group) for group in found.values()}


def resource_sweep(review, selected):
    """Sweep independent dated intervals, with all ends before starts at a boundary."""
    changes = defaultdict(lambda: defaultdict(lambda: [set(), set()]))
    for key in selected:
        uid = review.names[key]
        for day, items in review.audit.time[uid].items():
            for start, end, site, room in items:
                bucket = changes[day, site, room]
                bucket[start][1].add(key)
                bucket[end][0].add(key)
    collisions = set()
    for events in changes.values():
        active = set()
        for _, (ending, starting) in sorted(events.items()):
            require(ending <= active, "Missing room reservation")
            active -= ending
            require(not active & starting, "Duplicate live number in one room")
            active.update(starting)
            if starting and len(active) > 1:
                collisions.add(frozenset(active))
        require(not active, "Unbalanced physical clock")
    complete = [sorted(group) for group in collisions if not any(group < other for other in collisions)]
    return sorted(complete + [[key] for key in selected])


def check_source(review, parent, menu):
    """Independent lower and upper check via distinct valid classes and v1c enumerated cardinality."""
    index = source_classes(review)
    chosen = set()
    for bucket in menu["classes"]:
        require(index[bucket[0]] == bucket, "Missing or altered registration alternatives")
        chosen.update(bucket)
    require(resource_sweep(review, chosen) == menu["resources"], "Independent room claims differ")
    histogram = Counter()
    distinct = set()
    for keys, score in menu["profiles"]:
        path = tuple(review.names[k] for k in keys)
        require(tuple(keys) not in distinct and [review.audit.group[v] for v in path] == review.order,
                "Repeated or wrongly ordered clock set")
        require(not gate(review.audit, path), "A held course or final conflict entered")
        measured = as_tuple(review.audit.test_number_set(path))
        require(list(measured) == score and measured[-2:] == (review.floor, 0), "Primary profile changed")
        distinct.add(tuple(keys))
        histogram[review.pools[path[0]], measured] += 1
    evidence = parent["evidence"]
    require(len(distinct) == sum(evidence["restricted_profiles"])
            and digest(sorted(histogram.items())) == evidence["restricted_hash"], "Missing eligible clocks")
    return True


def check_portable(menu, parent):
    cert = parent["cert"]
    listed = dict(parent["evidence"]["listed"])
    numbers = {v: j for j, values in enumerate(cert["principal"]) for v in values}
    samples = menu["classes"]
    require(samples == sorted(samples) and all(group == sorted(set(group)) and group for group in samples),
            "Noncanonical clock class")
    tokens = [u for group in samples for u in group]
    require(len(tokens) == len(set(tokens)) and all(type(u) is int and 0 <= u < cert["number_count"]
            and u not in listed for u in tokens), "Duplicate, excluded or out-of-universe number")
    options = {group[0]: group for group in samples}
    sets = [tuple(c) for c in menu["resources"]]
    require(sets == sorted(set(sets)) and all(s and tuple(sorted(set(s))) == s for s in sets),
            "Noncanonical resource set")
    require(sorted(u for s in sets if len(s) == 1 for u in s) == sorted(tokens)
            and {u for s in sets for u in s} == set(tokens), "Missing seat claims")
    for principal in cert["principal"]:
        represented = set(principal).intersection(tokens)
        require(any(represented.issubset(s) for s in sets), "Missing common principal capacity")
    position = {}
    seen = set()
    histogram = Counter()
    for code, score in menu["profiles"]:
        require(len(code) == 6 and len(score) == len(KEYS) and score[-2:] == [270, 0]
                and all(type(x) is int and x >= 0 for x in score), "Bad clock record")
        require(tuple(code) not in seen and all(k in options for k in code), "Duplicated or unknown profile")
        seen.add(tuple(code))
        for j, key in enumerate(code):
            require(position.setdefault(key, j) == j and all((v in numbers) == (j == 0) for v in options[key]),
                    "Slot mismatch")
        require(len({numbers[v] for v in options[code[0]]}) == 1, "Principal pool mixed")
        histogram[numbers[code[0]], tuple(score)] += 1
    require(len(position) == len(options) and digest(sorted(histogram.items())) ==
            parent["evidence"]["restricted_hash"], "Public histogram changed")
    return True
