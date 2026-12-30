"""Recount the principal aggregates by field name and a weekday minute bit set."""

import csv
from collections import Counter, defaultdict
from io import StringIO

from ...policies.rice_data import meetings
from ..relocations.review import require


def clock_spans(records):
    """A separate construction from sorting and merging section intervals."""
    bits, unknown = defaultdict(int), set()
    for r in records:
        key = r["ref"]
        if r["clock_status"] != "fixed":
            unknown.add(key)
            continue
        a, b = (int(t[:2])*60+int(t[-2:]) for t in (r["start"], r["end"]))
        mask = (1 << (b-a))-1
        for d in r["days"]:
            bits[key] |= mask << (1440*"MTWRFSU".index(d)+a)
    return {k: v.bit_count() for k, v in bits.items() if k not in unknown}


def verify(body, results):
    """No section rows are retained or returned."""
    minutes = clock_spans(meetings())
    counts, timed, weights = Counter(), Counter(), Counter()
    labels = ("UG", "UP", "VU")
    members, expected = defaultdict(set), defaultdict(set)
    section_limits, shared, totals, unknown = Counter(), {}, {}, set()
    references = set()
    repeated = 0
    for r in csv.DictReader(StringIO(body.decode("utf-8-sig"), newline="")):
        ref = r["CRN"]
        require(ref not in references, "Repeated public section")
        references.add(ref)
        group = r["XLST GROUP"]
        key = group or ref
        totals[key] = int(r["TTL ENRL"])
        repeated += totals[key]
        if group:
            expected[group].update(r["XLST CRN"].split(", "))
            members[group].add(ref)
            if r["SECT MAX"].isdigit() and r["XLST MAX"].isdigit():
                section_limits[group] += int(r["SECT MAX"])
                shared[group] = int(r["XLST MAX"])
            else:
                unknown.add(group)
        if r["SECT ENRL"]:
            for label in labels:
                amount = int(r[label+" SECT ENRL"])
                counts[label] += amount
                if ref in minutes:
                    timed[label] += amount
                    weights[label] += amount*minutes[ref]
    cap = results["capacity"]
    require(sum(totals.values()) == cap["once_per_code"]
            and repeated == cap["repeated_total_sum"], "Repeated counts disagree")
    usable = {k for k, group in members.items() if group == expected[k]} - unknown
    lost = sum(max(section_limits[k]-shared[k], 0) for k in usable)
    reverse = sum(max(shared[k]-section_limits[k], 0) for k in usable)
    q = cap["numeric"]
    require((len(usable), lost, reverse) ==
            (q["groups"], q["excess_if_local_only"], q["excess_if_shared_only"]),
            "Group limit calculations disagree")
    require(len(minutes) == results["timed"]["rows"]
            and sum(minutes.values()) == results["historical_schedule"]["union_minutes"],
            "Independent weekly clocks disagree")
    for key in labels:
        require(counts[key] == results["totals"]["levels"][key]
                and timed[key] == results["timed"]["levels"][key]
                and weights[key] == results["nominal_minutes"][key], "Level totals disagree")
