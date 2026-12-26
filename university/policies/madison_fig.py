"""Trace the 27 UW FIG components withheld in the frozen fall 2026 experiment.

No new SIS observations. Arithmetic and scenario results never grant access,
a lab, an instructor or asynchronous delivery. Work only on fresh copies.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from itertools import product
import json

from ..census.faculty_detail.extension import wisconsin_figs as fig
from ..madison.instance import structure
from ..madison.registration import inputs, DESIGN

LAYERS = ("direct", "same_day", "coattendance", "bounded")
VERSION = "uw-fig-clocks-v1-20261226"
SOURCES = {
    "clock": fig.URLS["detail"], "registration": fig.URLS["rules"],
    "meeting_fields": "https://kb.wisc.edu/registrar/118645",
    "exceptions": "https://policy.wisc.edu/library/UW-6057",
}


def alternatives(raw):
    """Return all positive, strictly same-day interpretations in local minutes."""
    match = fig.CLOCK.fullmatch(raw)
    if not match:
        raise ValueError("Expected one FIG clock")
    def values(hm, suffix):
        return [fig.minutes(hm, value) for value in ([suffix] if suffix else [" am", " pm"])]
    choices = product(values(match["start"], match["m1"]), values(match["end"], match["m2"]))
    return [(a, b) for a, b in choices if a < b]


def _index(groups):
    """Use the model's identities directly, including its shared lecture IDs."""
    records, _, _, registrations = structure(groups)
    indexed = {r["id"]: r for r in records}
    links = defaultdict(list)
    starts, durations = [], []
    slots = ((g, i, s) for g in groups for i, s in enumerate(g["slots"]))
    for (group, idx, slot), reg in zip(slots, registrations, strict=True):
        number = group["fig"]
        if (slot["course"], slot["class_number"], f"FIG-{number.zfill(2)}") != (
                reg["course"], reg["class_number"], reg["fig"]):
            raise ValueError("FIG registration order changed")
        if len(slot["alternatives"]) != 1:
            if slot["required"] or any(c["status"] != "timed" or c["kind"] == "LAB"
                    for a in slot["alternatives"] for c in a["components"]):
                raise ValueError("Review multi-section FIG language options")
            continue
        components = slot["alternatives"][0]["components"]
        labels = slot["meetings"].split(" + ")
        physical = iter(reg["alternatives"][0])
        for j, (c, raw) in enumerate(zip(components, labels, strict=True)):
            if c["status"] == "optional_discussion":
                continue
            sid = next(physical)
            if indexed[sid]["original"] != c:
                raise ValueError("FIG section link changed")
            links[sid].append(dict(fig=number, tag=reg["fig"], slot_index=idx,
                alternative_index=0, meeting_index=j, class_number=slot["class_number"],
                required=slot["required"], column=f"class{idx+1}_meeting", raw=raw))
            if c["status"] == "meridian_missing":
                match = fig.CLOCK.fullmatch(raw)
                if match and match["m1"]:
                    starts.append(fig.minutes(match["start"], match["m1"]))
        if next(physical, None) is not None:
            raise ValueError("Unmatched FIG section")
    # Window for sensitivity only. Include the elective language options.
    for rec in records:
        c = rec["original"]
        if c["status"] == "timed":
            starts.append(c["start"])
            durations.append(c["end"] - c["start"])
    return indexed, links, min(starts), max(durations)


def _audit(groups):
    indexed, links, lower, limit = _index(groups)
    out = []
    for sid, rec in indexed.items():
        c = rec["original"]
        lab = c["kind"] == "LAB"
        if not lab and c["status"] == "timed":
            continue
        raw, = {x["raw"] for x in links[sid]}
        choices = []
        if c["status"] == "meridian_missing":
            for start, end in alternatives(raw):
                conflicts = []
                for other, values in links.items():
                    known = indexed[other]["original"]
                    if (known["status"] != "timed" or known["start"] >= end or start >= known["end"]
                            or set(known["days"]).isdisjoint(c["days"])):
                        continue
                    for link in values:
                        if link["required"] and link["tag"] in rec["figs"]:
                            conflicts.append(dict(id=other, fig=link["fig"]))
                choices.append(dict(start=start, end=end, mandatory_overlaps=conflicts,
                    within_sample_bounds=start >= lower and end-start <= limit))
        out.append(dict(id=sid, course=rec["cid"], original=c, links=links[sid],
             specialized_room_unverified=lab, room=None, teacher=None, dated_schedule=None,
             asynchronous=None, direct_clock=c["status"] == "timed", choices=choices,
             source=SOURCES["clock"], table=76))
    if (len(indexed), len(out), lower, limit) != (248, 27, 465, 180):
        raise ValueError("Review new FIG inputs before using the frozen layers")
    return out


def audit():
    """One row per excluded component. Link indices into the original FIG templates are zero-based."""
    return _audit(inputs()[0])


def _changes(rows, layer):
    if layer not in LAYERS:
        raise ValueError(f"Expected one of {LAYERS}")
    changes = {}
    if layer == "direct":
        return changes
    for row in rows:
        choices = row["choices"]
        if layer in ("coattendance", "bounded"):
            choices = [v for v in choices if not v["mandatory_overlaps"]]
        if layer == "bounded":
            choices = [v for v in choices if v["within_sample_bounds"]]
        if len(choices) == 1:
            picked = choices[0]
            changes[row["id"]] = dict(row["original"], start=picked["start"], end=picked["end"],
                                       status="timed")
    return changes


def recoveries(layer="direct"):
    """Only newly derived clocks, keyed by Fnnn. Keep the layer with any downstream result."""
    return _changes(audit(), layer)


def updated_groups(layer="direct"):
    """Overlay the selected layer on fresh templates. The raw meetings string never changes."""
    groups = inputs()[0]
    rows = _audit(groups)
    changes = _changes(rows, layer)
    by_number = {g["fig"]: g for g in groups}
    for row in rows:
        if row["id"] not in changes:
            continue
        for link in row["links"]:
            g = by_number[link["fig"]]
            slot = g["slots"][link["slot_index"]]
            components = slot["alternatives"][link["alternative_index"]]["components"]
            components[link["meeting_index"]] = changes[row["id"]].copy()
            g.setdefault("scenario_clocks", {})[row["id"]] = layer
    for group in groups:
        if "scenario_clocks" not in group:
            continue
        meeting_rows = [(i, j, c) for i, s in enumerate(group["slots"], 1) if s["required"]
                        for a in s["alternatives"] for j, c in enumerate(a["components"], 1)
                        if c["status"] != "optional_discussion"]
        timed = [item for item in meeting_rows if item[2]["status"] == "timed"]
        group["complete_required_clock"] = len(timed) == len(meeting_rows)
        group["overlaps_in_known_clocks"] = fig.overlap(timed)
    structure(groups)  # Recheck common lectures and credit alignment after replacement.
    return groups


def summary():
    rows = audit()
    layers = {}
    for layer in LAYERS:
        changed = _changes(rows, layer)
        blocked = [r for r in rows if r["specialized_room_unverified"] or r["id"] not in changed]
        labels = {x["tag"] for r in blocked for x in r["links"] if x["required"]}
        layers[layer] = dict(new_clock_keys=sorted(changed), residual_components=len(blocked),
            groups_with_required_gaps=len(labels), additional_clock_only_candidates=len(rows)-len(blocked))
    return dict(edition=VERSION, checked="2026-12-26", template_sha256=DESIGN["hashes"]["templates"],
                excluded_components=len(rows), links=sum(len(r["links"]) for r in rows),
                labs=sum(r["specialized_room_unverified"] for r in rows),
                statuses=dict(Counter(r["original"]["status"] for r in rows)),
                additional_direct_observations=0, room_assignments=None, layers=layers, sources=SOURCES)


def progress_rows():
    yield dict(school_id="wisc.edu",term="2026-fall",scenario_id="madison_fig_ambiguous_clocks",
               run_id=VERSION,evidence_type="real_partial",status="reference_only",
               blocker="no_new_sis_observations_conditional_clock_readings_only",
               artifact_path="university/policies/MADISON_FIG.md",coverage=summary())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--links", action="store_true")
    args = parser.parse_args()
    print(json.dumps(audit() if args.links else summary(), indent=2))
