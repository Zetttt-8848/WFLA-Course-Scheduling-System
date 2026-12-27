"""Reduce the original local observation to aggregate controls and threshold counts.

The optional cross-check below does not require the original collection code.
It accepts only the exact frozen public-field observation, never a student file.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime

from ...campus.protocol import digest

CAPTURE = "79c8bd3d21b87d71ca805ef73bd28b046d0a8f7758610b0d76a20700d5347e4b"
FIRST = "334d4d10ed4bd57aa52d575e3c77f210d8b2752d66818f66eb27bd3a88a3e88c"
FIRST_END = "2026-12-27T10:17:18+00:00"
COUNTS = ("enrolled", "limit", "open", "waitlisted")
SPLITS = ("no_queue", "queue_no_opening", "queue_and_opening")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def cap(entry):
    if any(type(entry[k]) is not int or entry[k] < 0 for k in ("limit", "enrolled", "waitlisted")):
        raise ValueError("Missing or invalid count")
    return min(entry["waitlisted"], max(0, entry["limit"] - entry["enrolled"]))


def linked_cap(parent, discussions):
    """None means the necessary matching conditions were not established."""
    if discussions is None or not discussions:
        return None
    parent_cap = cap(parent)
    subtotal = sum(map(cap, discussions))
    if any(parent[k] != sum(item[k] for item in discussions) for k in ("enrolled", "waitlisted")):
        return None
    return min(parent_cap, subtotal)


def tiers(caps):
    """The jth entry counts groups whose ceiling is at least j, starting at 1."""
    return [sum(v >= j for v in caps) for j in range(1, max(caps, default=0) + 1)]


def totals(records):
    return dict(rows=len(records), **{k: sum(r[k] for r in records) for k in COUNTS})


def seconds(start, end):
    return int((datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds())


def project(observation):
    require(digest(observation) == CAPTURE, "Only the reviewed observation is accepted")
    require(observation["phase"] == "development_observation" and observation["holdout_eligible"] is False,
            "Ineligible for holdout assessment")
    pages = observation["catalog"]
    lectures, panels, repeats = (observation[k] for k in ("lectures", "associations", "confirmations"))
    previous = {**observation, **{k: {i: p for i, p in observation[k].items() if p["ended_utc"] <= FIRST_END}
                                       for k in ("lectures", "associations", "confirmations")}}
    require(digest(previous) == FIRST, "Earlier observation differs")
    sources = [*pages, *lectures.values(), *panels.values(), *repeats.values()]
    require(all(digest(p["data"]) == p["fields_sha256"] for p in sources), "Field digest mismatch")
    require(all(p["registrar_as_of"] is None for p in sources), "New registrar timestamps")
    require(len(sources) == len({p["url"] for p in sources}), "Page counted twice")
    ordered = sorted(sources, key=lambda p: p["started_utc"])
    require(all(a["ended_utc"] <= b["started_utc"] for a, b in zip(ordered, ordered[1:])),
            "Overlapping intervals")
    inventory = [row for page in pages for row in page["data"]["rows"]]
    require(all(s["term"] == "2027 Spring" and s["level"] == "Undergraduate" for s in inventory),
            "Only undergraduate course labels in this term")
    require(len(inventory) == len({s["class_number"] for s in inventory}), "Repeated department row")
    component = Counter(s["component"] for s in inventory)
    listed = {s["class_number"] for s in inventory if s["component"] == "Discussion"}
    require({s["class_number"] for s in inventory if s["component"] == "Lecture"} == lectures.keys(),
            "A lecture could not be checked")
    require({k for k, p in lectures.items() if p["data"]["associated"]} == panels.keys(),
            "Linked panel absent")
    groups = {k: [] for k in SPLITS}
    child_by_id, crosschecks, all_caps, matched, tighter, delays = {}, set(), [], [], [], []
    status = Counter()
    for key, page in lectures.items():
        parent = page["data"]
        require(parent["class_number"] == key and parent["component"] == "Lecture", "Lecture mismatch")
        a = cap(parent)
        all_caps.append(a)
        groups[SPLITS[0 if not parent["waitlisted"] else 1 + int(parent["open"] > 0)]].append(parent)
        if key not in panels:
            status["no_panel"] += 1
            continue
        panel = panels[key]
        require(panel["url"] == parent["associated"], "Mismatched panel")
        delays.append(seconds(page["started_utc"], panel["ended_utc"]))
        for child in panel["data"]:
            k = child["class_number"]
            require(k not in child_by_id and child["course"] == parent["course"]
                    and child["component"] == "Discussion", "Repeated or mismatched discussion")
            child_by_id[k] = child
            if (k not in listed or child["open"] != child["limit"] - child["enrolled"]
                    or child["open"] < 0 or (parent["open"] > 0 and child["waitlisted"] > 0)):
                crosschecks.add(k)
        b = linked_cap(parent, panel["data"])
        if b is None:
            require(sum(r["enrolled"] for r in panel["data"]) == parent["enrolled"]
                    and sum(r["waitlisted"] for r in panel["data"]) != parent["waitlisted"],
                    "Recheck which marginal counts differ")
            status["different_totals"] += 1
        else:
            status["equal_totals"] += 1
            matched.append(a)
            tighter.append(b)
    require(listed <= child_by_id.keys(), "A listed discussion could not be reconciled")
    require(crosschecks == repeats.keys(), "A selected follow-up is missing")
    for k, page in repeats.items():
        ref = child_by_id[k]
        require(page["url"] == ref["detail"] and all(ref[field] == page["data"][field]
                for field in (*COUNTS, "waitlist_limit", "class_number", "section", "course", "component")),
                "Follow-up mismatch")
    records = [p["data"] for p in lectures.values()] + list(child_by_id.values())
    require(all(r["open"] == r["limit"] - r["enrolled"] >= 0 for r in records),
            "Posted opening arithmetic or capacity mismatch")
    panel_rows = {k: totals([r for s, r in child_by_id.items() if (s in listed) == member])
                  for k, member in (("listed", True), ("only_in_panel", False))}
    return {
        "schema": "berkeley-economics-grouped-1", "school_id": observation["school_id"],
        "term": observation["term"], "phase": observation["phase"], "holdout_eligible": False,
        "checked": "2026-12-27", "capture_digest": CAPTURE,
        "initial": {"digest": FIRST, "end_utc": FIRST_END,
                    "lectures": len(previous["lectures"]), "panels": len(previous["associations"])},
        "start_utc": ordered[0]["started_utc"], "end_utc": ordered[-1]["ended_utc"],
        "max_pair_seconds": max(delays), "effective_time": None,
        "department": {"urls": [p["url"] for p in pages],
                       "all_rows": sum(p["data"]["all_rows"] for p in pages), "components": dict(component)},
        "web_pages": len(sources), "targeted_rechecks": len(repeats), "status": dict(status),
        "reserved_fields_present": sum(p["data"]["reserved"] is not None for p in lectures.values()),
        "lectures": {k: totals(group) for k, group in groups.items()},
        "discussions": panel_rows,
        "at_least": {"all_lecture": tiers(all_caps), "matched_lecture": tiers(matched),
                     "matched_lecture_and_discussion": tiers(tighter)},
    }
