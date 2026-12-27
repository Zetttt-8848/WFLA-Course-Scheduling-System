"""Independent integer relaxation for the sealed recovery family.

This module never imports the planner. It counts subsets of complete cohorts
instead of assigning any room, time, student, or alternative instructor.
A ceiling is a result only if matched by an audited physical timetable.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from itertools import combinations

from ..campus.schema import check


@dataclass(frozen=True)
class Claim:
    intact: int
    injured: int
    cancelled: bool
    absent: bool
    halls: int
    labs: int
    flexible: int
    compulsory_edits: int


def claims(state):
    """Reconstruct losses and unavoidable changes directly from the original duties."""
    original, initial, event = state["original"], state["normal"], state["event"]
    rooms = {x["id"]:x for x in original["rooms"]}
    by_course = {}
    for row in original["sections"]:
        if row["id"] in initial["open"]:
            by_course.setdefault(row["course"], {})[row["component"]] = row
    roster = Counter()
    for person in original["students"]:
        entry, = initial["assignments"][person["id"]]["R1"]
        roster[entry["course"]] += 1
        check(set(entry["sections"]) == {v["id"] for v in by_course[entry["course"]].values()},
              "Unsupported request in structural bound")
    check(set(by_course)==roster.keys(), "Unaccounted cohort")
    unavailable = set(event["teachers"])
    shut = {room for room,r in rooms.items()
            if room in event["rooms"] or r["building"] in event["buildings"]}
    travel = 10 + event["minutes"] > 15
    seen = set()
    shift_rooms = {"LEC":"hall-spare", "LAB":"lab-spare"}
    for code, pair in sorted(by_course.items()):
        staff = set()
        forced = []
        cancelled = []
        for component in ("LEC","LAB"):
            section = pair[component]
            sid = section["id"]
            default = next(o for o in section["options"] if o["id"] == initial["open"][sid])
            person, = default["teachers"]
            staff.add(person)
            expected = "M1" if component == "LEC" else "late"
            check(default["pattern"] == expected and default["room"] == sid
                  and default["capacity"] == roster[code], "Change requires a new bound")
            for opt in section["options"]:
                permitted = (opt["room"] == sid and opt["pattern"] == expected or
                             opt["room"] == shift_rooms[component] and opt["pattern"] in {"T1","W1"})
                check(permitted and opt["teachers"] in ([person], ["reserve"]), "Unsupported shift")
            forced.append(int(sid in shut))
            cancelled.append(sid in event["sections"])
        tid, = staff
        check(tid not in seen and tid!="reserve", "Shared original assignment")
        seen.add(tid)
        h, l = pair["LEC"]["id"], pair["LAB"]["id"]
        start, end = rooms[h]["building"], rooms[l]["building"]
        check(original["travel"][start][end] == 10, "Different original transfer")
        absent = tid in unavailable
        # Deleting a canceled section or replacing an absent instructor is itself an edit.
        invalid = sum(absent or c or r for c,r in zip(cancelled,forced,strict=True))
        # Even when no students are served, one duty must change if the
        # original instructor cannot make the transfer in fifteen minutes.
        must = max(invalid, int(travel))
        injury = roster[code] if must else 0
        flexible = int(travel and sum(forced)==0)
        yield Claim(roster[code]-injury, injury, any(cancelled), absent,
                    forced[0], forced[1], flexible, must)


def _verify_scope(state):
    doc, event = state["original"], state["event"]
    check(event["cutoff"] == "2026-09-14" and doc["calendar"] == {
        "first":"2026-09-07","last":"2026-09-18","breaks":[],"overrides":[],"windows":[]},
        "Bound requires the original two-week calendar")
    for name,day,a,b in [("M1","M","09:00","10:00"),("M2","M","10:00","11:00"),
                         ("late","M","10:15","11:15"),("T1","T","09:00","10:00"),
                         ("W1","W","09:00","10:00")]:
        check(doc["patterns"][name] == [{"days":day,"start":a,"end":b}], "Different contact times")
    reserve, = [x for x in doc["teachers"] if x["id"]=="reserve"]
    check((reserve["max_sections"],reserve["max_minutes"]) == (3,240), "Staff limits changed")
    added = [r for r in doc["sections"] if r["id"] not in state["normal"]["open"]]
    for s in added:
        for o in s["options"]:
            base = {"LEC":"hall-spare","LAB":"lab-spare"}[s["component"]]
            periods = [(x["date"],x["start"],x["end"]) for x in doc["patterns"][o["pattern"]]]
            check(o["teachers"]==["reserve"] and o["capacity"]==state["arm"].capacity and
                  o["room"]==base and len(set(periods))==len(periods)==2 and set(periods) <= {
                      ("2026-09-14","09:00","10:00"),("2026-09-14","10:00","11:00"),
                      ("2026-09-15","09:00","10:00"),("2026-09-16","09:00","10:00")},
                  "Different extra teaching schedule")
    return len(added)==2 and {x["component"] for x in added} == {"LEC","LAB"}


def upper(state):
    additional_pair = _verify_scope(state)
    rows = tuple(claims(state))
    check(sum(t.injured for t in rows)==len(state["affected"]) and
          sum(t.intact for t in rows)==len(state["intact"]), "Injury reconstruction disagrees")
    event = state["event"]
    blocked = set(event["rooms"])
    blocked.update(r["id"] for r in state["original"]["rooms"] if r["building"] in event["buildings"])
    halls, labs = (0 if x in blocked else 2 for x in ("hall-spare","lab-spare"))
    reserve = 0 if "reserve" in event["teachers"] else 3
    floor = sum(g.compulsory_edits for g in rows)
    offer = min(len(state["entrants"]),state["arm"].capacity) if additional_pair else 0
    eligible = [i for i,g in enumerate(rows) if not g.cancelled]
    results = {}
    for count in range(len(eligible)+1):
        for selected in combinations(eligible,count):
            complete = [rows[i] for i in selected]
            saved = sum(c.injured for c in complete)
            intact = sum(c.intact for c in complete)
            forced_h = sum(c.halls for c in complete)
            forced_l = sum(c.labs for c in complete)
            spare = forced_h + forced_l + sum(c.flexible for c in complete)
            staff = 2 * sum(c.absent for c in complete)
            if forced_h>halls or forced_l>labs or spare>halls+labs or staff>reserve:
                continue
            # Only computed on the optimistic minimum edit face. Every unchanged,
            # empty duty among those cohorts must still be counted there.
            unused = sum(2-c.compulsory_edits for i,c in enumerate(rows) if i not in selected)
            for new in ([0,offer] if offer else [0]):
                # Four nonoverlapping reserve meetings require all four allowed
                # clocks. At least two occupy the Tuesday or Wednesday spares.
                if new and (staff or reserve < 2 or not min(halls,labs) or spare+2>halls+labs):
                    continue
                edits = floor + 2*int(bool(new))
                score = (intact,saved,intact+saved+new,-edits,-unused)
                entry = results.setdefault(edits,dict(accepted_subsets=0, best=None, total_ceiling=0))
                entry["accepted_subsets"] += 1
                if entry["best"] is None or entry["best"]<score:
                    entry["best"] = score
                entry["total_ceiling"] = max(entry["total_ceiling"], score[2])

    def bound(limit, require_new=False):
        possible = [s for e,s in results.items() if (limit is None or e<=limit)
                    and (not require_new or e==floor+2)]
        if not possible:
            return None
        return dict(score=list(max(s["best"] for s in possible)),
                    total=max(s["total_ceiling"] for s in possible))
    return dict(required_edits=floor, change_ceiling=state["ceiling"],
                canceled_groups=sum(g.cancelled for g in rows), staff_absence_groups=sum(g.absent for g in rows),
                spare_hall_slots=halls, spare_lab_slots=labs, reserve_sections=reserve,
                injured_people=sum(g.injured for g in rows),
                original_late_eligible=0, extra_seat_ceiling=offer,
                qualifying_subsets=sum(s["accepted_subsets"] for s in results.values()),
                unrestricted=bound(None), capped=bound(state["ceiling"]),
                require_entrants=bound(None,True), capped_entrants=bound(state["ceiling"],True))
