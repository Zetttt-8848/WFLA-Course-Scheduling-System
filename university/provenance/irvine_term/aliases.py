"""Audit cross-list relations without inferring seat entitlements.

A code pair in explanatory prose never links classes. Only mutually closed
notices can form a candidate group. A connected component that contains
an absent peer or a nonreciprocal edge remains an unresolved component.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from typing import NamedTuple

from ..relocations.review import require
from .source import Listing


class Cluster(NamedTuple):
    rows: tuple[Listing, ...]
    absent: tuple[str, ...]
    flags: tuple[str, ...]

    @property
    def closed(self):
        return not self.absent and "peer_mismatch" not in self.flags

    @property
    def family(self):
        here = {item.undergraduate for item in self.rows}
        return "mixed" if len(here) > 1 else "undergraduate" if True in here else "outside"


def clusters(records):
    by_code = {x.code: x for x in records}
    require(len(by_code) == len(records), "Duplicate code before cross-list check")
    graph = defaultdict(set)
    for item in records:
        for peer in item.peers:
            graph[item.code].add(peer)
            graph[peer].add(item.code)
    remaining = set(graph)
    flagged = []
    for origin in sorted(graph):
        if origin not in remaining:
            continue
        visited, stack = {origin}, [origin]
        while stack:
            for neighbor in graph[stack.pop()] - visited:
                visited.add(neighbor)
                stack.append(neighbor)
        remaining.difference_update(visited)
        members = tuple(sorted(visited))
        rows = tuple(by_code[k] for k in members if k in by_code)
        missing = tuple(k for k in members if k not in by_code)
        flags = []
        if missing:
            flags.append("absent")
        if any(r.key != members for r in rows):
            flags.append("peer_mismatch")
        if not flags:
            for attr in ("cap", "combined", "kind", "clock", "place", "status", "units"):
                if len({getattr(x, attr) for x in rows}) != 1:
                    flags.append("different_" + attr)
            combined = {x.combined for x in rows}
            if combined != {sum(x.own for x in rows)}:
                flags.append("enrollment_residual")
            if len(combined) == 1 and "different_cap" not in flags and rows[0].combined > rows[0].cap:
                flags.append("above_common_max")
            if len({x.reserved for x in rows}) > 1:
                flags.append("different_nor")
        flagged.append(Cluster(rows, missing, tuple(flags)))
    require(not remaining and {r.code for g in flagged for r in g.rows} == {
        r.code for r in records if r.peers or r.code in graph
    }, "Unassigned cross-list code")
    return flagged


def summary(group):
    closed = [g for g in group if g.closed]
    aligned = [g for g in closed if "different_cap" not in g.flags]
    flags = Counter(tag for g in group for tag in g.flags)
    return dict(components=len(group), printed_codes=sum(len(g.rows) for g in group),
                undergraduate_codes=sum(r.undergraduate for g in group for r in g.rows),
                ug_incoming_only=sum(r.undergraduate and not r.peers for g in group for r in g.rows),
                missing_references=sum(len(g.absent) for g in group),
                closed=len(closed), closed_codes=sum(len(g.rows) for g in closed),
                size=dict(sorted(Counter(str(len(g.rows)) for g in closed).items())),
                declared_flags=dict(sorted(flags.items())),
                multiple_flags=sum(len(g.flags) > 1 for g in group),
                no_flag=sum(not g.flags for g in closed),
                aligned_max=len(aligned),
                aligned_repeated_sum=sum(sum(r.cap for r in g.rows) for g in aligned),
                aligned_once_sum=sum(g.rows[0].cap for g in aligned),
                across_entries=sum(len({r.page for r in g.rows}) > 1 for g in closed),
                has_tba=sum(any("TBA" in (r.clock+" "+r.place) for r in g.rows) for g in closed),
                authorized_free_seats=None)


def census(records, pages):
    collections = clusters(records)
    result = {}
    for target in ("all", "undergraduate", "mixed", "outside"):
        selected = [g for g in collections if target == "all" or g.family == target]
        stats = summary(selected)
        stats["across_units"] = sum(len({pages[r.page-1].unit for r in g.rows}) > 1
                                    for g in selected if g.closed)
        result[target] = stats
    return result
