"""Public, read-only linkage audit. No defaults are imputed and no schedule is resubmitted."""

from __future__ import annotations

from collections import Counter
import csv
from datetime import date
from pathlib import Path
import re

from .. import release as initial
from ..events import release as incident
from ..study import INPUT
from . import ARCHIVE, PAGES, completed, digest, doc, p92, policies, read, require

FINGERPRINT = "ce82b6acf02b51872d90efde0510e55c0b5b77d8de5670eed29a0bcc1dabedca"
METRICS = ("exposed", "restored", "outstanding", "no_protected_option", "with_option",
           "also_p95_ticket", "also_p98_change", "other_known", "other_unknown", "same_day")


def indices(info):
    require(info["term"] == "2026-fall" and info["registration_domain"] == 703
            and info["projections"] == INPUT and info["registrar_assignment"] is None and info["pass_95"] is None,
            "Changed study scope or unsupported determination")
    pending, known = {}, {}
    numbers, ordinals = set(), set()
    sources, papers = policies(), info["papers"]
    require(sources.keys() == papers.keys() == PAGES.keys(), "Missing source document")
    all_complete = completed()
    require(len(all_complete) == len(info["known"]) and {doc(f) for _, f in all_complete} == info["known"].keys(),
            "Missing reference intervals")
    for tag, f in [("hold", f) for f in sources.values()] + all_complete:
        key = doc(f)
        if tag == "hold":
            item = papers[key]
            seq = item["indices"]
            require(item["checked_pages"] == list(PAGES[key]) and max(PAGES[key]) <= item["pages"]
                    and f["page"] in PAGES[key] and re.fullmatch("[0-9a-f]{64}", item["sha256"]),
                    "Document fingerprint, length or page drift")
            family, start, end = item["first_meeting"]
            default = p92.default_window(family, start)
            require(start < end and default and default["assignment"] is None and not default["nearest"],
                    "Default cannot establish an assignment")
            if f["reason"] == "weekday_conflict":
                require(date.fromisoformat(f["date"]).weekday() == 5 and f["stated_day"] == "F"
                        and f["actual_day"] == "S", "Weekday mismatch changed")
            else:
                require(f["end"] is None, "Review any newly supplied clock")
        else:
            seq = info["known"][key]
            require(f["start"] < f["end"], "Incomplete comparison interval")
        for n, slot in zip(f["numbers"], seq, strict=True):
            require(type(slot) is int and 0 <= slot < 703 and n not in numbers and slot not in ordinals,
                    "Invalid or overlapping crosswalk")
            numbers.add(n)
            ordinals.add(slot)
            if tag == "hold":
                pending[slot] = key
            else:
                known[slot] = (tag, f)
    require(len(pending) == 30 and len(known) == 66, "Scope changed")
    return pending, known


def load(path=ARCHIVE):
    record = read(path)
    require(digest(record) == FINGERPRINT, "Updated sources require separate review")
    indices(record)
    return record


def expand(group, n):
    require(all(type(m) is int and m > 0 for m, _ in group) and sum(m for m, _ in group) == n,
            "Changed denominator")
    return [j for count, j in group for _ in range(count)]


def check_intervals(routes, known):
    for route in routes:
        keys = route["keys"]
        tags = Counter(known[k][0] for k in keys if k in known)
        require(len(keys) == len(set(keys)) == 6 and tags["P92"] == route["parent_finals"]
                and tags["P99"] == route["later"]["p99_home"], "Known final coverage differs")


def panel_records(a, b, pending, known):
    edition, phase, margin = a["key"]
    require(a["key"] == b["key"] and set(pending) == {
        i for i, flags in b["evidence"]["listed"] if "p92_unresolved" in flags
    }, "Original held registrations differ")
    before, after = a["cert"]["routes"], b["cert"]["routes"]
    check_intervals(before, known)
    check_intervals(after, known)
    facts = policies()
    support = {tuple(d["pair"]): d["restricted"][0] for d in b["evidence"]["support"]}
    for i, (start, end) in enumerate(zip(a["cells"], b["cells"], strict=True)):
        n, q = start["N"], start["q"]
        require((n, q) == (end["N"], end["q"]), "Incompatible cohorts")
        common = dict(edition=edition, lab_rotation=phase, extra_transfer_minutes=margin, N=n, q=q)
        first = expand(a["cert"]["controls"][i]["first"], n)
        previous = expand(start["policies"]["all"]["value"]["blocks"], n)
        trial = end["stages"]["residual"]
        current = expand(trial["witness"]["blocks"], n)
        figures = {key: Counter(dict.fromkeys(METRICS, 0)) for key in facts}
        for j, k, ref in zip(previous, current, first, strict=True):
            if k is not None:
                require(not set(after[k]["keys"]).intersection(pending), "Outstanding clock admitted")
            if j is None:
                continue
            routes = before[j]["keys"]
            deferred = [pending[u] for u in routes if u in pending]
            reasons = set(b["pending"][j])
            require(len(deferred) <= 1 and bool(deferred) == ("p92_unresolved" in reasons),
                    "Multiple or untracked final holds")
            if not deferred:
                continue
            label, = deferred
            require(reasons <= {"p92_unresolved", "p95_ticket", "p98_change"}, "Additional reason found")
            count = figures[label]
            count.update(exposed=1, restored=int(k is not None), outstanding=int(k is None),
                         also_p95_ticket=int("p95_ticket" in reasons), also_p98_change=int("p98_change" in reasons))
            if k is not None:
                continue
            require(len(reasons) == 1, "Additional unresolved risk found")
            fits = bool(support[j, ref])
            other = [known[u][1] for u in routes if u in known]
            same = [f for f in other if f["date"] == facts[label]["date"]]
            require(all(doc(f) == "17399112" and label == "17365981" for f in same),
                    "Same-date records need review")
            count.update(no_protected_option=int(not fits), with_option=int(fits),
                         other_known=len(other), other_unknown=5-len(other), same_day=int(bool(same)))
        require(sum(v["exposed"] for v in figures.values()) <= trial["result"]["affected"]
                and sum(v["restored"] for v in figures.values()) <= trial["result"]["recovered"],
                "Exposure or restoration exceeds the parent cohort")
        for key, v in figures.items():
            require(v["restored"] + v["outstanding"] == v["exposed"] and
                    v["no_protected_option"] + v["with_option"] == v["outstanding"] and
                    v["other_known"] + v["other_unknown"] == 5*v["outstanding"], "Incomplete partition")
            yield dict(**common, document=key, evidence_type="public_simulation", pass_95=None, **v)


def records(info):
    require(digest(info) == FINGERPRINT, "Use the reviewed source snapshot")
    links = indices(info)
    return [row for a, b in zip(initial.load(), incident.load(), strict=True)
            for row in panel_records(a, b, *links)]


def summary(rows):
    totals = {k: Counter(dict.fromkeys(METRICS, 0)) for k in policies()}
    seen = set()
    for row in rows:
        signature = tuple(row[name] for name in ("edition", "lab_rotation", "extra_transfer_minutes",
                                                 "N", "q", "document"))
        require(signature not in seen, "Duplicate cohort and document")
        seen.add(signature)
        totals[row["document"]].update({k: row[k] for k in METRICS})
    require(len(seen) == 216*len(totals), "Incomplete case grid")
    return totals


def export(rows, path):
    with Path(path).open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
