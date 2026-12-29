"""Two independent views of eligibility. Missing evidence never becomes a new permission."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import replace

from ....policies import austin_bio_flex, austin_events, austin_finals, austin_exceptions, austin_ugs_dates
from ...neuro_audit import minute
from ..review import SERIES
from . import PENDING, require


def excluded():
    reasons = defaultdict(set)
    for row in austin_events.requirements():
        reasons[row["unique"]].add("p95_ticket")
    for row in austin_events.review():
        reasons[row["unique"]].add("p95_review")
    for uid in {*austin_ugs_dates.SEMINARS, austin_ugs_dates.attendance()["unique"]}:
        reasons[uid].add("p97_calendar")
    for changed in (austin_exceptions.exceptions, austin_exceptions.revised, austin_exceptions.omissions):
        for row in changed():
            reasons[row["unique"]].add("p98_change")
    for row in austin_finals.unresolved():
        for uid in row["numbers"]:
            reasons[uid].add("p92_unresolved")
    return reasons


def restricted(study):
    blocked = excluded()
    home_times = {k: (v["date"], v["start"], v["end"]) for v in austin_bio_flex.finals()
                  for k in v["numbers"]}
    options = {}
    removed = dict(study.exclusions)
    for u, original in study.options.items():
        if u in blocked:
            removed[u] = sorted(blocked[u])
            continue
        require(not (u in home_times and original.final), "Check duplicate BIO exam sources")
        options[u] = replace(original, final=home_times.get(u, original.final))
    layers = tuple(tuple(k for k in layer if k in options) for layer in study.domains)
    return replace(study, options=options, domains=layers, exclusions=removed)


def listed(review):
    return sorted([[review.index[uid], sorted(causes)] for uid, causes in excluded().items()])


def gate(audit, route):
    """Independent flags from requirement lists, known later finals and provisional intervals."""
    members = set(route)
    later = set()
    if any(members.intersection(group) for group, *_ in austin_events.RULES):
        later.add("p95_ticket")
    if any(members.intersection(group) for group, *_ in austin_events.REVIEW):
        later.add("p95_review")
    if members.intersection(austin_ugs_dates.SEMINARS) or any(
            row["unique"] in members for row in austin_ugs_dates.campus_events()):
        later.add("p97_calendar")
    for group in (austin_exceptions.OMISSIONS, austin_exceptions.REVISED):
        if any(members.intersection(row[0]) for row in group):
            later.add("p98_change")
    if any(x["unique"] in members for x in austin_exceptions.exceptions()):
        later.add("p98_change")
    if any(members.intersection(x["numbers"]) for x in austin_finals.unresolved()):
        later.add("p92_unresolved")
    for u in members.intersection(austin_bio_flex.HOME):
        day, x, y = austin_bio_flex.FINAL[austin_bio_flex.HOME[u]]
        for k in members.intersection(audit.final):
            other, p, q = audit.final[k]
            if day == other and p < minute(y) and q > minute(x):
                later.add("p99_clash")
    return sorted(later)


def assess(review, n, q, schedule):
    # Physical assignment and dated workload are recomputed off the original source expansion.
    for route in set(schedule):
        if route:
            require(not gate(review.audit, route), "Released an unresolved requirement")
    witness = review.witness(n, q, schedule)
    if witness["K"] == 0:
        # No enrolled person implies zero flags on selected routes. Ticket availability stays null.
        witness["p95"].update(dict.fromkeys(SERIES, 0))
    return witness


def origin(review, prior):
    """Restore every anonymous route in the previous study and check the dated source correspondence."""
    for index, row in enumerate(prior["cert"]["routes"]):
        course = tuple(review.names[j] for j in row["keys"])
        require(index == review.add(course), "Route correspondence failed")
    require(review.cert() == prior["cert"], "Prior case dictionary does not match projections")
    for cell in prior["cells"]:
        item = cell["policies"]["all"]["value"]
        assigned = review.decode(item["blocks"])
        require(review.witness(item["N"], item["q"], assigned, "all") == item, "Changed parent incumbent")
    require(set(excluded()).issubset(review.audit.raw), "Unresolved code outside the selected edition")


def impact(original, earlier):
    later = original["later"]
    signals = (later["required"], later["review"], later["p97_related"] or later["p97_extra"] or later["p97_lecture"],
               later["p98_omitted"] or later["p98_revised"] or later["p98_exception"], earlier,
               later["p99_final_clash"])
    return sorted(tag for tag, mark in zip(PENDING, signals, strict=True) if mark)
