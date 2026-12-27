"""Read-only physical, student and staff diagnostics for two independently checked awards."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass

from ..campus.protocol import digest
from .oracle import require

ID = "coordination-duty-and-roster-changes-1"
PHYSICAL = ("team", "room", "building", "campus", "clock", "capacity", "room_capacity", "allocatable")


@dataclass
class View:
    sections: dict
    classes: dict
    packages: dict
    taught: dict
    complete: set
    subject: str
    person_classes: dict


def build(doc, plan, checked):
    require(checked and checked["valid"] and checked["hard_violations"] == 0,
            "The diagnostic requires an independently valid schedule")
    sections = {s["id"]: s for s in doc["sections"]}
    rooms = {r["id"]: r for r in doc["rooms"]}
    require(plan["input_hash"] == digest(doc) and plan["assignments"].keys() == checked["outcomes"].keys() and
            plan["open"].keys() == checked["occupancy"].keys(), "Unmatched award ledger")
    positions = {}
    for sid, oid in plan["open"].items():
        s = sections[sid]
        item, = [o for o in s["options"] if o["id"] == oid]
        room = rooms[item["room"]]
        occupancy = checked["occupancy"][sid]
        require(occupancy["capacity"] == item["capacity"] and
                occupancy["external"] == s.get("occupied", 0), "Different external occupancy")
        clock = tuple(sorted((d, a, b) for d, a, b, *_ in checked["events"][sid]))
        positions[sid] = dict(option=oid, team=tuple(sorted(item["teachers"])), room=room["id"],
                              building=room["building"], campus=room["campus"], clock=clock,
                              capacity=item["capacity"], room_capacity=room["capacity"],
                              allocatable=item["capacity"] - occupancy["external"],
                              external=occupancy["external"], course=s["course"], component=s["component"])
    rosters = {s: set() for s in positions}
    bundles, people, index = {}, {}, {}
    complete = set()
    for uid, requests in plan["assignments"].items():
        entries = tuple(sorted((key, row["course"], tuple(sorted(row["sections"])))
                               for key, units in requests.items() for row in units))
        row = checked["outcomes"][uid]
        ids = tuple(sorted(s for _, _, group in entries for s in group))
        require(ids == tuple(sorted(row["sections"])), "Different section membership")
        entry = index.setdefault(entries, (entries, ids))
        bundles[uid] = entry[0]
        people[uid] = entry[1]
        for s in ids:
            rosters[s].add(uid)
        if row["complete"]:
            complete.add(uid)
    require(len(complete) == checked["K"] and len(people) == checked["N"] and
            all(len(group) == checked["occupancy"][s]["assigned"] for s, group in rosters.items()),
            "Enrollment totals are not conserved")
    teaching = {t["id"]: set(checked["taught"].get(t["id"], ())) for t in doc["teachers"]}
    require(all(positions[s]["team"] == tuple(sorted(t for t in positions[s]["team"] if s in teaching[t]))
                for s in positions) and sum(map(len, teaching.values())) == sum(len(v["team"]) for v in positions.values()),
            "Different teaching teams")
    return View(positions, rosters, bundles, teaching, complete, plan["input_hash"], people)


def _groups(changes):
    """Counts overlap by design. Hash both category memberships and the deduplicated union."""
    unique = set().union(*changes.values())
    counts = {k: len(v) for k, v in changes.items()}
    return dict(counts=counts, unique=len(unique), duplicated_memberships=sum(counts.values()) - len(unique),
                memberships=digest({k: sorted(v) for k, v in changes.items()}), union=digest(sorted(unique)))


def _positions(left, right):
    old, new = left.sections, right.sections
    common = old.keys() & new.keys()
    opened, closed = new.keys() - old.keys(), old.keys() - new.keys()
    physical = {key: {sid for sid in common if old[sid][key] != new[sid][key]} for key in PHYSICAL}
    affected = set().union(*physical.values())
    names = {s for s in common if old[s]["option"] != new[s]["option"]}
    require(affected <= names, "The same appointment ID has different physical delivery")
    attendance = {s for s in common if left.classes[s] != right.classes[s]}
    headcount = {s for s in attendance if len(left.classes[s]) != len(right.classes[s])}
    outside = {s for s in common if old[s]["external"] != new[s]["external"]}
    unchanged_positions = names - affected
    peers = set()
    for sid in attendance:
        peers.update(left.classes[sid] & right.classes[sid])
    admin_users = set()
    for sid in unchanged_positions:
        admin_users.update(left.classes[sid] | right.classes[sid])
    lost = sum(len(left.classes[s] - right.classes.get(s, set())) for s in old)
    added = sum(len(right.classes[s] - left.classes.get(s, set())) for s in new)
    require(sum(map(len, left.classes.values())) - lost + added == sum(map(len, right.classes.values())),
            "Assignment edge mismatch")
    return dict(opened=len(opened), closed=len(closed), common=len(common), different_ids=len(names),
                id_only=len(unchanged_positions), id_only_stable_class=len(unchanged_positions - attendance),
                physical=_groups(physical), external=len(outside), occupancy=len(headcount),
                roster=len(attendance), rebalanced=len(attendance - headcount), added=added, removed=lost,
                allocatable_delta=sum(x["allocatable"] for x in new.values()) -
                                  sum(x["allocatable"] for x in old.values()),
                seat_delta=sum(x["capacity"] for x in new.values()) - sum(x["capacity"] for x in old.values()),
                changed_positions=len(affected | opened | closed), roster_hash=digest(sorted(attendance))), peers, admin_users


def _student_key(view, ids):
    assign = [view.sections[s] for s in ids]
    values = {key: tuple(sorted((row["course"], row["component"], row[key]) for row in assign)) for key in PHYSICAL}
    values["calendar"] = tuple(sorted(event for row in assign for event in row["clock"]))
    return values


def _people(left, right, peers, admin):
    require(left.packages.keys() == right.packages.keys(), "Different student roster")
    gained, lost = right.complete - left.complete, left.complete - right.complete
    common = left.complete & right.complete
    population = left.packages.keys()
    changes = {k: set() for k in (*PHYSICAL, "calendar", "packages", "linked", "complete_status")}
    changes["complete_status"] = gained | lost
    added = removed = 0
    left_cache, right_cache = {}, {}
    for uid in population:
        a, b = left.packages[uid], right.packages[uid]
        if a != b:
            changes["packages"].add(uid)
            if tuple(r for r in a if len(r[2]) > 1) != tuple(r for r in b if len(r[2]) > 1):
                changes["linked"].add(uid)
        x, y = left.person_classes[uid], right.person_classes[uid]
        if x != y:
            added += len(set(y) - set(x))
            removed += len(set(x) - set(y))
        if x not in left_cache:
            left_cache[x] = _student_key(left, x)
        if y not in right_cache:
            right_cache[y] = _student_key(right, y)
        for k, value in left_cache[x].items():
            if value != right_cache[y][k]:
                changes[k].add(uid)
    directly = set().union(*changes.values())
    return dict(N=len(population), common_complete=len(common), complete_gain=len(gained), complete_loss=len(lost),
                all=_groups(changes), continuing=_groups({k: v & common for k, v in changes.items()}),
                same_class_new_peers=len(peers), peers_only=len(peers - directly),
                id_only_exposure=len(admin - directly), id_only_no_peer_change=len(admin - directly - peers),
                distinct_with_peers=len(directly | peers), added=added, removed=removed)


def _instructors(left, right):
    require(left.taught.keys() == right.taught.keys(), "Different instructor roster")
    groups = {k: set() for k in ("duties", "team", "room", "clock", "roster", "minutes")}
    higher = lower = before_total = after_total = 0

    def summarize(view, ids):
        times = tuple(sorted(event for s in ids for event in view.sections[s]["clock"]))
        return dict(duties=tuple(sorted(ids)), clock=times, minutes=sum(b - a for _, a, b in times),
                    room=tuple(sorted((s, view.sections[s]["room"]) for s in ids)),
                    team=tuple(sorted((s, view.sections[s]["team"]) for s in ids)))

    for tid, before in left.taught.items():
        after = right.taught[tid]
        a, b = summarize(left, before), summarize(right, after)
        for k in a:
            if a[k] != b[k]:
                groups[k].add(tid)
        if any((left.classes[s] if s in before else set()) != (right.classes[s] if s in after else set())
               for s in before | after):
            groups["roster"].add(tid)
        before_total += a["minutes"]
        after_total += b["minutes"]
        higher += b["minutes"] > a["minutes"]
        lower += b["minutes"] < a["minutes"]
    return dict(N=len(left.taught), changes=_groups(groups), higher=higher, lower=lower,
                before_minutes=before_total, after_minutes=after_total)


def compare(left, right):
    if left is None or right is None:
        return None
    require(left.subject == right.subject, "Original systems differ")
    positions, peers, administrative = _positions(left, right)
    students = _people(left, right, peers, administrative)
    faculty = _instructors(left, right)
    require(positions["added"] == students["added"] and positions["removed"] == students["removed"] and
            len(left.complete) + students["complete_gain"] - students["complete_loss"] == len(right.complete),
            "Status or membership conservation failed")
    return dict(sections=positions, students=students, faculty=faculty, pass_95=None)


def backward(report):
    if report is None:
        return None
    reverse = deepcopy(report)
    for scope, pairs in (("sections", (("opened", "closed"), ("added", "removed"))),
                         ("students", (("complete_gain", "complete_loss"), ("added", "removed"))),
                         ("faculty", (("higher", "lower"), ("before_minutes", "after_minutes")))):
        for x, y in pairs:
            row = reverse[scope]
            row[x], row[y] = row[y], row[x]
    reverse["sections"]["seat_delta"] *= -1
    reverse["sections"]["allocatable_delta"] *= -1
    return reverse


def paired(left, right):
    report = compare(left, right)
    require(compare(right, left) == backward(report), "Directional change counts did not reconcile")
    return report
