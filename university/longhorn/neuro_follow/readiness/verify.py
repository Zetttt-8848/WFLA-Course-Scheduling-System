"""Recalculate by original ordinal and final-calendar membership instead of route multiplicities."""

from collections import Counter
from itertools import groupby

from ....policies import austin_events, austin_cs312
from ..assessments import audit as earlier
from ..exam_audit import audit as evidence
from ..events.release import load
from . import require


def marks(source):
    if source is None:
        return set()
    def minute(clock):
        h, m = clock.split(":")
        return int(h)*60 + int(m)
    return {(source["date"], t) for t in range(minute(source["start"]), minute(source["end"]))}


def independent(pairs):
    # Separate documentation map, deliberately independent of the grouping in the screen.
    explicit = {"17368180", "17372020"}
    dated = explicit | {"cgr7dn4uy"}
    optional, = [a for a in austin_cs312.exams(include_retakes=True) if a["date"] == "2026-12-14"]
    extra = marks(optional)
    require(all(e["start"] >= "17:00" and len(marks(e)) == 60 for e in austin_events.series()),
            "An added event could now be accommodated without increasing the evening minutes")
    available = earlier.index(earlier.load())
    _, docs = evidence.indices(evidence.load())
    appointments = {code: marks(value) for code, (_, value) in docs.items()}
    previous = [(p, c) for p in load() for c in p["cells"]]
    for (result, row), (panel, cell) in zip(pairs, previous, strict=True):
        n, q = cell["N"], cell["q"]
        selected = cell["stages"]["residual"]["witness"]
        k = selected["K"]
        require(result["N"] == n and result["K"] == k and result["q"] == q and
                result["earlier_unserved"] == n-k and result["key"] == panel["key"] ==
                [row["edition"], row["rotation"], row["extra_transfer_minutes"]] and
                result["pass_95"] is None and result["earlier_conditional_threshold"] == (k >= (19*n+19)//20),
                "Wrong prior condition or scope")
        visible = Counter()
        excluded = Counter()
        missing = Counter()
        roster = evidence.expand(selected["blocks"], n)
        for idx in roster:
            if idx is None:
                continue
            cs, chem, math, bio, lab, seminar = panel["cert"]["routes"][idx]["keys"]
            subject = available[seminar]
            a, b, c = (appointments.get(x, set()) for x in (cs, math, bio))
            require(a and not a.intersection(b | c) and not b.intersection(c), "Primary intersection")
            missing["complete" if b and c else "neither_clock" if not b and not c else
                    "biology_only_missing" if b else "calculus_only_missing"] += 1
            busy = a | b | c
            # Count gaps between actual occupied minutes on each date. No edge samples inferred.
            tight = False
            for _, ticks in groupby(sorted(busy), key=lambda event: event[0]):
                times = [m for _, m in ticks]
                if any(2 <= y-x <= 31 for x, y in zip(times, times[1:])):
                    tight = True
            # Touching intervals also have zero separation.
            if any((d, t+1) in targets or (d, t-1) in targets for source, targets in ((a, b | c), (b, c))
                   for d, t in source):
                tight = True
            overlap = bool(extra & busy)
            for label, reject in (("principal", False), ("retake", overlap), ("spacing", tight),
                                  ("combined", overlap or tight)):
                if reject:
                    excluded[label] += 1
                elif b and c:
                    visible[label] += 1
            excluded["in_person_explicit"] += int(subject in explicit)
            excluded["in_person_dated"] += int(subject in dated)
            excluded["in_person_all"] += 1
        require(sum(1 for key in roster if key is not None) == k and
                Counter(result["missing"]) == missing and missing["complete"] == row["clocks_3"]
                and missing["neither_clock"] == row["clocks_1"] and
                excluded["retake"] == row["retake_clash"] and excluded["spacing"] == row["same_day_bio_calc"],
                "Independent review disagrees with evidence")
        require(result["lab_no_link"] + result["lab_window"] == k and
                result["chemistry_contradiction"] + result["chemistry_replacement"] == k and
                sum(result["lecture"].values()) == k, "Secondary evidence partition changed")
        for key, bound in result["bounds"].items():
            require(bound == {"clear": visible[key], "pending": k-visible[key]-excluded[key],
                              "conflict": excluded[key], "upper": k-excluded[key]},
                    "Unexpected bounds on " + key)
