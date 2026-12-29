"""Validate all released margins without needing registrar downloads."""
from __future__ import annotations

from collections import Counter
import re

from ...campus.protocol import digest
from ..relocations.review import NONE, require
from ..request_supply import irvine
from . import reserves
from .source import CATALOGUE, CATALOGUE_SHA, INDEX, PAGES
from .stats import DIVISIONS, OPTIONAL, STATS, STATUS

ID = "uci-spring-2014-archive-v1"
OBSERVED = "2026-12-29"
HEX = re.compile(r"[a-f0-9]{64}")
SEGMENTS = ("all", "undergraduate", "mixed", "outside")


def number(v):
    return type(v) is int and v >= 0


def check_sum(row):
    require(set(row) == set(STATS) | OPTIONAL.keys() and all(number(row[k]) for k in STATS),
            "Invalid margin")
    n = row["ug"]
    require(row["codes"] == sum(row[k] for k in DIVISIONS)
            and row["lower"] + row["upper"] == n
            and n == sum(row[k] for k in STATUS.values())
            == row["below"] + row["equal"] + row["above"]
            == row["queue_visible"] + row["queue_off"] + row["queue_na"]
            == row["single_clock"] + row["other_clock"] + row["tba_clock"],
            "Counts do not partition codes")
    for field, measured in OPTIONAL.items():
        require((row[field] is None) if row[measured] == 0 else number(row[field]),
                "Missing observations must stay missing")
    require(all(row[k] <= n for k in set(STATS) - set(DIVISIONS)
                - {"codes", "requests", "own", "shortfall"})
            and all(row[k] == 0 for k in ("requests", "own", "shortfall") if not n)
            and row["queue_nonzero"] <= min(row["queue_visible"], row["wl_sum"] or 0)
            and row["nor_nonzero"] <= min(row["nor_visible"], row["nor_sum"] or 0)
            and row["zero_lab_or_disc"] <= min(row["lab_or_disc"], row["zero_units"])
            and row["below"] <= row["shortfall"] <= row["own"]
            and row["requests"] - row["own"] + row["shortfall"] >= row["above"]
            and max(row["tba_clock"], row["tba_place"]) <= row["tba_any"]
            <= row["tba_clock"] + row["tba_place"]
            and max(row["grades"], row["grad_rule"], row["major"]) <= row["standing_or_major"]
            <= row["marked"] and max(row["prerequisite"], row["permission"]) <= row["marked"]
            and row["own_above_max"] <= row["own"],
            "Inconsistent overlapping counts")


def grouped(total, children, ug_only=False):
    parts = list(children)
    require(parts, "Missing cells")
    for child in parts:
        check_sum(child)
        if ug_only:
            require(child["ug"] == child["codes"], "Outside scope leaked into the UG pivot")
    for k, v in total.items():
        if ug_only and k in {"codes", "other", "recreation"}:
            continue
        values = [a[k] for a in parts if a[k] is not None]
        require((sum(values) if values else None) == v, f"Cannot reproduce {k}")


def compare_aliases(assignments, total):
    require(set(assignments) == set(SEGMENTS), "Unknown link group")
    full = assignments["all"]
    for name, info in assignments.items():
        size, flags = info["size"], info["declared_flags"]
        require(all(number(n) for k, n in info.items()
                    if k not in {"size", "declared_flags", "authorized_free_seats"})
                and info["authorized_free_seats"] is None, "A display grants no seats")
        require(all(k.isdecimal() and 2 <= int(k) and number(n) for k, n in size.items())
                and all(number(n) and n <= info["components"] for n in flags.values()),
                "Unusable group counts")
        require(sum(size.values()) == info["closed"]
                and sum(int(k)*n for k, n in size.items()) == info["closed_codes"]
                and info["closed_codes"] <= info["printed_codes"]
                and info["undergraduate_codes"] <= info["printed_codes"]
                and info["ug_incoming_only"] <= info["printed_codes"] - info["closed_codes"]
                and info["aligned_max"] + flags.get("different_cap", 0) == info["closed"]
                and info["aligned_repeated_sum"] >= 2 * info["aligned_once_sum"]
                and info["closed"] <= info["components"] <= info["printed_codes"]
                and info["across_units"] <= info["across_entries"] <= info["closed"]
                and max(info["no_flag"], info["has_tba"]) <= info["closed"]
                and flags.get("absent", 0) <= info["missing_references"]
                and info["components"] - info["no_flag"] + info["multiple_flags"] <= sum(flags.values()),
                "Broken cross-list arithmetic")
        if name == "undergraduate":
            require(info["undergraduate_codes"] == info["printed_codes"], "Wrong alias scope")
        if name == "outside":
            require(not info["undergraduate_codes"], "UG code missing from link coverage")
    for key, value in full.items():
        if key == "authorized_free_seats":
            continue
        children = [assignments[t][key] for t in SEGMENTS[1:]]
        if type(value) is dict:
            rolled = Counter()
            for child in children:
                rolled.update(child)
            require(dict(rolled) == value, "Flag histogram failed")
        else:
            require(sum(children) == value, "Link group or margin lost")
    require(total["shared"] + full["ug_incoming_only"] == full["undergraduate_codes"],
            "Conflicting reported and incoming linked counts")


def snapshot(data, old):
    day = old["date"]
    require(data["date"] == day and data["directory"] == irvine.uri(day)
            and data["index_digest"] == old["index_digest"]
            and data["cse_replay"] == old["selected_digest"]
            and HEX.fullmatch(data["records_digest"]), "Wrong source, date or independent check")
    total = data["total"]
    by_page = data["by_page"]
    require(len(by_page) == len(PAGES) and
            digest([i["codes"] for i in by_page]) == old["index_digest"]
            and total["codes"] == old["printed_classes"], "Archive margin mismatch")
    check_sum(total)
    grouped(total, by_page)
    require({p.unit for p in PAGES} == set(data["by_unit"]), "Unknown unit or unit lost")
    grouped(total, data["by_unit"].values())
    for unit, cell in data["by_unit"].items():
        grouped(cell, (by_page[t.ordinal-1] for t in PAGES if t.unit == unit))
    require(set(data["by_division"]) == {"lower", "upper"}
            and all(data["by_division"][k][k] == total[k] for k in ("lower", "upper")),
            "Unknown division")
    grouped(total, data["by_division"].values(), True)
    grouped(total, data["by_type"].values(), True)
    require(sum(data["by_type"][k]["ug"] for k in ("Lab", "Dis")) == total["lab_or_disc"]
            and total["marked"] == total["ug"] - data["limits"].get("none", 0)
            and all(number(n) for n in data["limits"].values())
            and sum(data["limits"].values()) == total["ug"],
            "Type or restriction margin mismatch")
    require(total["nor_visible"] == (0 if day == irvine.DATES[-1] else total["ug"]),
            "Incorrect interpretation of the reservation column")
    compare_aliases(data["links"], total)


def check_transition(earlier, later, comparison):
    a, b = earlier["total"], later["total"]
    n = comparison["stable"]
    same_id = n + comparison["reassigned"]
    require(all(number(v) for k, v in comparison.items() if k != "state")
            and same_id + comparison["earlier_only"] == a["ug"] == comparison["earlier_codes"]
            and same_id + comparison["later_only"] == b["ug"] == comparison["later_codes"]
            and max(comparison["clock"], comparison["room"]) <= comparison["clock_or_room"]
            <= min(n, comparison["room"]+comparison["clock"])
            and max(comparison[k] for k in ("cap", "restrictions", "peers", "requests_down", "own_down")) <= n,
            "Flow counts out of range")
    for side, frame in (("before", a), ("after", b)):
        for measure in ("own", "requests"):
            require(comparison[f"{side}_{measure}"] <= frame[measure], "Paired counts exceed total")
    state = comparison["state"]
    require(sum(state.values()) == n and all(number(x) for x in state.values())
            and set(state) <= {x+" -> "+y for x in STATUS for y in STATUS}, "Invalid status change")
    for pos, frame in enumerate((a, b)):
        for tag, k in STATUS.items():
            require(sum(v for s, v in state.items() if s.split(" -> ")[pos] == tag) <= frame[k],
                    "Status flow exceeds its source or destination")


def metadata():
    return dict(id=ID, as_of=OBSERVED, term="2014-spring", school_id="uci.edu",
                evidence_type="real_partial", status="reference_only",
                sources=dict(directory=INDEX, calendar=irvine.CALENDAR,
                             numbering=CATALOGUE+"#page=14", numbering_sha256=CATALOGUE_SHA,
                             glossary=irvine.GLOSSARY, master=irvine.MASTER), **NONE)


def review(body):
    require(set(body) == set(metadata()) | {"archive", "changes", "reservations"}
            and all(body[k] == v for k, v in metadata().items()), "Historical references only")
    snapshots = body["archive"]
    for record, old in zip(snapshots, irvine.load()["observations"], strict=True):
        snapshot(record, old)
    for a, b, change in zip(snapshots[:-1], snapshots[1:], body["changes"], strict=True):
        check_transition(a, b, change)
    r = reserves.verify(body["reservations"])
    require(r["february"]["codes"] == snapshots[2]["total"]["nor_nonzero"]
            and r["february"]["codes"] * r["february"]["held_each"] == snapshots[2]["total"]["nor_sum"],
            "Reserve case fails population check")
    return body
