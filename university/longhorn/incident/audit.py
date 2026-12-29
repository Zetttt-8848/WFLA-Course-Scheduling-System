"""Minute-level replay from printed projections. No solver, model or optimizer imports."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import groupby
from time import monotonic

from ..verify_holds import positions, primary, span
from .source import CFG

LOSS = ("no_reallocation", "unresolved_source", "closed_or_policy", "no_equivalent",
        "preexisting_hold", "competition")


@dataclass(frozen=True, slots=True)
class Claim:
    ref: tuple
    ug: bool
    mask: int
    labels: tuple


@dataclass(frozen=True, slots=True)
class Event:
    day: str
    room: str
    mask: int
    members: tuple[Claim, ...]
    options: tuple[str, ...]
    failure: str | None

    @property
    def ug(self):
        return sum(c.ug for c in self.members)

    @property
    def start(self):
        return (self.mask & -self.mask).bit_length() - 1


def source_valid(r):
    if not r["single_value"] or r["single_value"] < 1 or r["unit_conflict"]:
        return False
    if r["kind"] not in ("computer_seminar", "computer_classroom", "conference_room", "classroom"):
        return False
    if r["unit"] not in ("attendee_seats", "student_seats", "seats_excluding_presenter", "student_workstations"):
        return False
    if r["access"] != "flexible" and (r["access"] != "specified" or (r["positions"] or 0) < 1):
        return False
    if r["board_detail"] not in ("Yes", "No") or r["projector_detail"] is None:
        return False
    return not r["computer_places"] or r["platform"] in ("Windows", "Mac")


def equivalent(a, b):
    """Verify independently from allocation. Positive requirements survive mixed wording."""
    if not (source_valid(a) and source_valid(b)):
        return False
    if (a["unit"], a["access"], a["kind"]) != (b["unit"], b["access"], b["kind"]):
        return False
    if a["single_value"] > b["single_value"] or (a["positions"] or 0) > (b["positions"] or 0):
        return False
    if a["computer_places"]:
        if a["platform"] != b["platform"] or (b["computer_places"] or 0) < a["computer_places"]:
            return False
    if b["board_detail"] != "Yes" and (a["board_detail"] == "Yes" or a["board_extra"]):
        return False
    if b["projector_detail"] is not True and (a["projector_detail"] or a["projection_listed"]):
        return False
    return True


def components(claims):
    """Union by intersecting minute bits. Adjacent occupied spans remain separate."""
    groups = []
    for c in claims:
        merged, joined = c.mask, [c]
        keep = []
        for mask, members in groups:
            if mask & c.mask:
                merged |= mask
                joined.extend(members)
            else:
                keep.append((mask, members))
        groups = keep + [(merged, joined)]
    return sorted(groups, key=lambda pair: pair[0] & -pair[0])


def daily(rows, deadline):
    """Exact independent weighted interval DP over occupied room end times."""
    frontier = {(): (0, 0)}
    for row in sorted(rows, key=lambda x: (x.start, x.room)):
        if not row.options:
            continue
        if monotonic() >= deadline or len(frontier) > 100_000:
            raise TimeoutError("Independent bound unavailable within the check budget")
        begin = row.start
        end = row.mask.bit_length()
        next_states = {}
        for state, score in frontier.items():
            kept = tuple((room, until) for room, until in state if until > begin)
            if score > next_states.get(kept, (-1, 0)):
                next_states[kept] = score
            busy = {k for k, _ in kept}
            for target in row.options:
                if target in busy:
                    continue
                key = tuple(sorted(kept + ((target, end),)))
                crossing = row.ug if target.partition(" ")[0] != row.room.partition(" ")[0] else 0
                gain = score[0] + 1, score[1] - crossing
                if gain > next_states.get(key, (-1, 0)):
                    next_states[key] = gain
        frontier = next_states
    return max(frontier.values())


def bound(events, deadline=float("inf")):
    """Separate dates have no shared decision. Return best coverage and then least crossing."""
    days = [daily(rows, deadline) for _, rows in groupby(sorted(events, key=lambda x: x.day), lambda x: x.day)]
    return sum(n for n, _ in days), -sum(c for _, c in days)


class Audit:
    def __init__(self, rows, places):
        self.places = places
        first = self.unpack(rows, "calendar_week")
        if first != self.unpack(rows, "meeting_index"):
            raise ValueError("P85 changed a Moody minute or source assignment")
        book, self.blocked = first
        self.holds = {}
        self.events = []
        for key in sorted(book):
            day, room = key
            union = 0
            for mask, group in components(book[key]):
                if union & mask:
                    raise ValueError("Unmerged overlap")
                union |= mask
                if any(c.ug for c in group):
                    if room not in places:
                        raise ValueError("Unreviewed source")
                    self.events.append((day, room, mask, tuple(group)))
            self.holds[key] = union

    @staticmethod
    def unpack(rows, basis):
        seen = set()
        blocked = set()
        book = defaultdict(list)
        for row in rows:
            for m in row["meetings"] + row["extra_meetings"]:
                if m["building"] not in CFG["buildings"] or not m["room"]:
                    continue
                key = row["unique"], str(m["index"])
                if key in seen:
                    raise ValueError("Duplicate room claim")
                seen.add(key)
                mask = span(m)
                dates = list(positions(row, m, basis))
                if not mask or not dates:
                    if primary(row):
                        raise ValueError("Missing undergraduate dates or clock")
                    blocked.add(m["building"] + " " + m["room"])
                    continue
                if len(set(d for d, _ in dates)) != len(dates):
                    raise ValueError("Duplicate meeting date")
                case = Claim(key, primary(row), mask, tuple(m["teachers"]))
                for day, loc in dates:
                    book[day, " ".join(loc)].append(case)
        return book, blocked

    def select(self, closure, through, policy):
        if policy not in CFG["policies"]:
            raise ValueError("Unknown intervention")
        shut = {k for k in self.places if k == closure or k.startswith(closure + " ")}
        if not shut:
            raise ValueError("Unknown incident")
        available = sorted(self.places.keys() - shut - self.blocked)
        choices = {}
        for room in shut:
            same = [k for k in available if k.partition(" ")[0] == room.partition(" ")[0]]
            scope = available if policy == "campus" else same
            matches = tuple(k for k in scope if equivalent(self.places[room], self.places[k]))
            if policy == "none":
                choices[room] = (), "no_reallocation"
            elif room in self.blocked or not source_valid(self.places[room]):
                choices[room] = (), "unresolved_source"
            elif not scope:
                choices[room] = (), "closed_or_policy"
            elif not matches:
                choices[room] = (), "no_equivalent"
            else:
                choices[room] = matches, None
        jobs = []
        for day, room, mask, group in self.events:
            if day < CFG["start"] or day > through or room not in shut:
                continue
            matches, reason = choices[room]
            options = tuple(r for r in matches if not self.holds.get((day, r), 0) & mask)
            jobs.append(Event(day, room, mask, group, options, reason if not matches else (
                None if options else "preexisting_hold")))
        return jobs

    @staticmethod
    def compare(jobs, events):
        """Check the complete input to the optimizer, including which candidates were absent."""
        for job, e in zip(jobs, events, strict=True):
            if ((job.day, job.source, job.ug) != (e.day, e.room, e.ug)
                    or (1 << job.end) - (1 << job.start) != e.mask
                    or job.claims != tuple(sorted(c.ref for c in e.members)) or job.options != e.options):
                raise ValueError("Input scope, frozen interval, co-occupancy or eligibility mismatch")

    def check(self, events, ranks, *, deadline=float("inf")):
        """Rebuild each allocation from ranks. Occupants move intact for their exact minutes."""
        booked = defaultdict(int)
        totals = Counter()
        causes = Counter()
        references = defaultdict(set)
        labels = defaultdict(set)
        moved_days = set()
        for i, (e, rank) in enumerate(zip(events, ranks, strict=True)):
            if type(rank) is not int or not 0 <= rank <= len(e.options):
                raise ValueError(f"Invalid candidate ordinal for bundle {i}")
            target = e.options[rank - 1] if rank else None
            cross = bool(target and target.partition(" ")[0] != e.room.partition(" ")[0])
            if target:
                slot = e.day, target
                if e.mask & (booked[slot] | self.holds.get(slot, 0)):
                    raise ValueError(f"Occupied destination at bundle {i}")
                booked[slot] |= e.mask
            else:
                causes[e.failure or "competition"] += 1
            totals["covered"] += bool(target)
            totals["possible_alone"] += bool(e.options)
            totals["cross_building"] += cross
            totals["co_occupied"] += len(e.members) > 1
            for c in e.members:
                if c.ug:
                    totals["ug_component_dates"] += 1
                    totals["ug_gross_minutes"] += c.mask.bit_count()
                    totals["ug_moved"] += bool(target)
                    totals["ug_crossing"] += cross
                    totals["ug_lost_minutes"] += 0 if target else c.mask.bit_count()
                    totals["ug_unlabelled"] += not c.labels
                    references["all"].add(c.ref[0])
                    references["changed" if target else "lost"].add(c.ref[0])
                else:
                    totals["other_component_dates"] += 1
                    totals["other_moved"] += bool(target)
                labels["all"].update(c.labels)
                labels["moved" if target else "lost"].update(c.labels)
                if cross:
                    labels["cross"].update(c.labels)
                if target:
                    moved_days.update((x, e.day) for x in c.labels)
        upper, min_cross = bound(events, deadline)
        if (totals["covered"], -totals["ug_crossing"]) > (upper, -min_cross):
            raise ValueError("Independent upper bound contradicted")
        n = len(events)
        return dict(
            bundles=n, covered=totals["covered"], unserved=n - totals["covered"], upper=upper,
            minimum_cross_at_upper=min_cross, crossing_bundles=totals["cross_building"],
            possible_alone=totals["possible_alone"], joint_bundles=totals["co_occupied"],
            ug_component_dates=totals["ug_component_dates"], ug_moved=totals["ug_moved"],
            ug_unserved=totals["ug_component_dates"] - totals["ug_moved"],
            ug_crossing=totals["ug_crossing"], ug_missing_label=totals["ug_unlabelled"],
            ug_gross_minutes=totals["ug_gross_minutes"], ug_lost_minutes=totals["ug_lost_minutes"],
            other_component_dates=totals["other_component_dates"], other_moved=totals["other_moved"],
            ug_registrations=len(references["all"]), ug_changed_registrations=len(references["changed"]),
            ug_with_loss=len(references["lost"]), labels=len(labels["all"]), labels_moved=len(labels["moved"]),
            labels_crossing=len(labels["cross"]), labels_lost=len(labels["lost"]), label_days_moved=len(moved_days),
            losses={k: causes[k] for k in LOSS})
