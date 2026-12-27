"""Original contact-level comfort audit, fixed duties and lossless personal workloads."""
from __future__ import annotations

from collections import Counter, defaultdict
from itertools import groupby

from ..campus import metrics, rest
from ..campus.protocol import digest
from . import placement_ledger, welfare
from .allocation import memberships
from .oracle import require

ROLES = ("student", "instructor")


def profiles(people):
    """Index whole daily and term-level profiles in sorted raw-ID order."""
    ids = sorted(people)
    pool, by_hash, by_identity = [], {}, {}

    def index(row):
        # These objects are retained in the people map throughout the call.
        if id(row) not in by_identity:
            key = digest(row)
            if key not in by_hash:
                by_hash[key] = len(pool)
                pool.append(row)
            pos = by_hash[key]
            require(pool[pos] == row, "Unmatched personal profile")
            by_identity[id(row)] = pos
        return by_identity[id(row)]

    runs = [[sum(1 for _ in stream), number]
            for number, stream in groupby(index(people[uid]) for uid in ids)]
    body = dict(identities=digest(ids), pool=pool, runs=runs)
    return dict(count=len(ids), distinct=len(pool), digest=digest(body), proof=placement_ledger.pack(body))


def restore_profiles(packet, ids):
    ids = sorted(ids)
    record = placement_ledger.unpack(dict(proof=packet["proof"], result={}))
    del record["summary"]
    require(packet["digest"] == digest(record) and record["identities"] == digest(ids) and
            packet["count"] == len(ids) and packet["distinct"] == len(record["pool"]),
            "Different profile ledger")
    rows = {}
    offset = 0
    for size, pos in record["runs"]:
        require(type(size) is type(pos) is int and 0 < size <= len(ids) - offset and
                0 <= pos < len(record["pool"]), "Invalid profile index")
        for uid in ids[offset:offset + size]:
            rows[uid] = record["pool"][pos]
        offset += size
    require(offset == len(ids) == len(rows), "Missing or duplicate profile")
    return rows


def _groups(doc, reviewed, measured):
    by = defaultdict(list)
    for p in doc["students"]:
        for group in memberships(p, False):
            by[group].append(p["id"])
    records = measured["student"]["people"]
    score = []
    for key in sorted(by):
        ids = [uid for uid in by[key] if reviewed["outcomes"][uid]["complete"]]
        row = dict(group=list(key), N=len(by[key]), K=len(ids))
        for metric in ("peak", "adjacent_high", "early", "long_gaps"):
            row[metric] = metrics.distribution(records[u][metric] for u in ids)["p95"]
        score.append(row)
    require(len(score) == len(reviewed["groups"]) and
            {tuple(row["group"]): (row["K"], row["N"]) for row in score} ==
            {(r["axis"], *r["labels"]): (r["K"], r["N"]) for r in reviewed["groups"]},
            "Different overlap or group denominator")
    out = dict(groups=len(score), hash=digest(score), empty=sum(not x["K"] for x in score))
    for metric in ("peak", "adjacent_high", "early", "long_gaps"):
        highest = max((r[metric] for r in score if r["K"]), default=None)
        ties = [r for r in score if r["K"] and r[metric] == highest]
        out[metric] = dict(p95=highest, tied=len(ties), first=ties[0] if ties else None)
    return out


def protect(doc, source, plan, initial, checked):
    require(checked["valid"] and not checked["hard_violations"] and
            checked["K"] == checked["N"] == initial["N"], "Incomplete roster")
    require(source["assignments"] == plan["assignments"] and source["open"].keys() == plan["open"].keys(),
            "Enrollment or course changed")
    require(initial["taught"] == checked["taught"] and initial["occupancy"] == checked["occupancy"],
            "Instructor assignment, reserve or seat change")
    sections = {s["id"]: {x["id"]: x for x in s["options"]} for s in doc["sections"]}
    rooms, revised = set(), set()
    for sid, previous in source["open"].items():
        x, y = sections[sid][previous], sections[sid][plan["open"][sid]]
        require(x["capacity"] == y["capacity"] and sorted(x["teachers"]) == sorted(y["teachers"]),
                "Seat supply or staff changed")
        rooms.add(x["room"])
        revised.add(y["room"])
    require(revised <= rooms, "Extra room")
    for uid, row in initial["outcomes"].items():
        other = checked["outcomes"][uid]
        require(row["credits"] == other["credits"] and row["required_met"] == other["required_met"] and
                row["first_choices"] == other["first_choices"] and row["sections"] == other["sections"],
                "Incumbent choices were not retained")


def _harm(before, after):
    loss = list(rest.losses(before, after))
    return {role: dict(unique=len({uid for who, uid, _ in loss if who == role}),
                       metrics=dict(Counter(metric for who, _, metric in loss if who == role)),
                       hash=digest(sorted((uid, metric) for who, uid, metric in loss if who == role)))
            for role in ROLES}


def _summaries(current):
    out = {}
    for role in ROLES:
        data = current[role]
        people = data["people"]
        out[role] = dict(total=len(people), active=len(data["active_ids"]),
                         active_ids=digest(data["active_ids"]), all=data["all"],
                         active_metrics=data["active"], profiles=profiles(people))
        for key in ("homework_minutes", "prep_minutes", "grading_minutes", "prep_window_min", "preference_rate"):
            require(not data["all"][key]["n"], "Unexpected workload or preference metadata")
    return out


def _attained(name, target, scores):
    active = {role: scores[role]["active"] for role in ROLES}
    if name == "protected":
        for role in ROLES:
            bound = target["role"][role]
            require(bound["active"] == active[role] == bound["exact_adjacent_floor_people"] and
                    bound["peak_invariant"] and bound["adjacent_original"] == bound["adjacent_floor"] ==
                    scores[role]["active_metrics"]["adjacent_high"]["total"], "Unconfirmed lower bound")
    if name in welfare.WEIGHTS:
        burden = {}
        for role in ROLES:
            data = scores[role]["active_metrics"]
            burden[role] = (5 * data["adjacent_high"]["total"] + 3 * data["early"]["total"] +
                            4 * data["long_gaps"]["total"])
        w = welfare.WEIGHTS[name]
        observed = (w[0] * active["instructor"] * burden["student"] +
                    w[1] * active["student"] * burden["instructor"])
        require(list(w) == target["weights"] and observed == target["lower_numerator"] and
                target["denominator"] == active["student"] * active["instructor"],
                "Physical timetable does not attain the relaxed minimum")


def compare(doc, source, initial, before, name, plan, verified, target=None):
    require(verified and verified["valid"], "Cannot measure an invalid timetable")
    current = metrics.measure(doc, verified, daily=True)
    relative = metrics.comparison(initial, verified, before, current)
    for role in ROLES:
        deltas = relative[role].pop("deltas")
        relative[role]["delta_hash"] = digest(deltas)
        del relative[role]["all_before"], relative[role]["all_after"]
    harm = _harm(before, current)
    scores = _summaries(current)
    if name != "coverage":
        protect(doc, source, plan, initial, verified)
        for role in ROLES:
            require(all(x["peak"] == current[role]["people"][uid]["peak"]
                        for uid, x in before[role]["people"].items()), "Individual peak changed")
        _attained(name, target, scores)
    if name in ("protected", "reference", "cycle"):
        require(not any(v["unique"] for v in harm.values()), "A protected alternative caused harm")
    if name == "cycle":
        require(all(before[k]["people"] == current[k]["people"] for k in ROLES),
                "Exchange changed a daily profile")
        require(target["cycles"] * 4 == target["individually_blocked"] ==
                sum(source["open"][s] != k for s, k in plan["open"].items()), "Not a full hall cycle")
    enrollment_edits = sum(source["assignments"][uid] != assigned
                           for uid, assigned in plan["assignments"].items())
    placement_edits = sum(source["open"].get(sid) != plan["open"].get(sid)
                          for sid in plan["open"].keys() | source["open"].keys())
    return dict(name=name, K=verified["K"], N=verified["N"], hard_violations=verified["hard_violations"],
                first_choices=verified["first_choices"], required_met=verified["required_met"],
                source_effort=current["intensity_sources"], room_clock_edits=placement_edits,
                assignments_changed=enrollment_edits, groups=_groups(doc, verified, current), harm=harm,
                people=scores, paired=relative, attendance=digest(verified["outcomes"]),
                faculty=digest(verified["taught"]), full_audit=digest(verified),
                positions=digest(plan["open"]), certificate=target, pass_95=None)
