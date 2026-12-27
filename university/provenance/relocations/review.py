"""Reconcile published room movements, never adopting their counts as a student base."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime
import json
from pathlib import Path
from urllib.parse import urlsplit

from ...campus.protocol import digest

HERE = Path(__file__).resolve().parent
FROZEN = "a2f3b65fd171d1f421b8b2cd2ba3a93c7f5b9d977d2a34102d0de7a1c15859dd"
NONE = {"N": None, "K": None, "hard_violations": None, "pass_95": None,
        "affected": None, "recovered": None, "newly_unserved": None, "runtime_s": None,
        "student_load_p95": None, "instructor_load_p95": None}


def require(test, message):
    if not test:
        raise ValueError(message)


def read(name):
    def unique(items):
        d = {}
        for k, v in items:
            require(k not in d, "Duplicate JSON key")
            d[k] = v
        return d
    return json.loads((HERE / name).read_text("utf8"), object_pairs_hook=unique)


def load():
    data = read("movements.json")
    require(digest(data) == FROZEN, "Reviewed movements changed")
    return data


def official(key, url):
    parts = urlsplit(url)
    return (parts.scheme == "https" and parts.hostname == parts.netloc and not parts.query
            and not parts.fragment and (parts.netloc == key or parts.netloc.endswith("." + key))
            and not any(c.isspace() or c in "\\()[]<>" for c in url))


def _pairs(freq, minimum=0):
    require(isinstance(freq, dict), "Expected a histogram")
    for k, v in freq.items():
        require(k.isascii() and k.isdecimal() and str(int(k)) == k and int(k) >= minimum
                and type(v) is int and v > 0, "Malformed histogram")
        yield int(k), v


def _weight(freq):
    return sum(k * v for k, v in _pairs(freq))


def summarize(src):
    require(official(src["school_id"], src["url"]) and official(src["school_id"], src["level_guide"]),
            "Source outside university domain")
    rows, labels = src["moves"], src["labels"]
    numeric_fields = [rows, *labels.values(), *src["notice_boundaries"].values(), *src["excluded"].values(),
                      src["to_buildings"], src["origin_collisions"]]
    require(all(type(x) is int and x >= 0 for x in numeric_fields), "A count is invalid")
    require(rows > 0 and sum(labels.values()) == rows == sum(src["notice_boundaries"].values()),
            "Mismatched movement populations")
    relevant = {"L", "U"} if src["school_id"] == "ucdavis.edu" else {"S", "M"}
    require(set(labels) <= relevant, "Unexpected course level")
    require(date.fromisoformat(src["date"]) >= datetime.fromisoformat(src["notice"]).date(), "Notice order")
    for key in ("duration_minutes", "from_room_use", "to_room_use"):
        require(list(_pairs(src[key], 1)), "Empty distribution")
    minutes = _weight(src["duration_minutes"])
    require(sum(src["duration_minutes"].values()) == rows == _weight(src["from_room_use"])
            == _weight(src["to_room_use"]), "Room counts differ")
    require(minutes == _weight(src["concurrent_by_minute"]), "Minute totals differ")
    source_count = sum(src["from_room_use"].values())
    dest_count = sum(src["to_room_use"].values())
    peak = max(int(t) for t in src["concurrent_by_minute"])
    require(peak <= min(source_count, dest_count) and 1 <= src["to_buildings"] <= dest_count,
            "Impossible concurrent demand")
    gaps = list(_pairs(src["gaps_minutes"]))
    require(sum(v for _, v in gaps) == rows - dest_count, "Incomplete room reuse accounting")
    require(src["origin_collisions"] == 0, "Origin overlaps")
    return dict(school_id=src["school_id"], term=src["term"], date=src["date"], moves=rows,
                eligible_label_scope="undergraduate_code_present", source_rooms=source_count,
                destination_rooms=dest_count, destination_buildings=src["to_buildings"],
                peak_concurrent=peak, minutes=minutes, peak_minutes=src["concurrent_by_minute"][str(peak)],
                origin_overlaps=src["origin_collisions"], destination_overlaps=sum(v for g, v in gaps if g < 0),
                min_turnover_minutes=min((g for g, _ in gaps), default=None),
                adjacent_pairs=rows - dest_count, lead_from_bulletin_minutes=src["notice_lead_min"],
                turnover_sensitivity={str(m): sum(v for g, v in gaps if g < m) for m in (5, 10, 15, 30)},
                level_counts=labels, **NONE)


def build():
    d = load()
    return dict(schema=d["schema"], checked=d["checked"], evidence_type="real_partial", status="reference_only",
                source_digest=FROZEN, rows=[summarize(s) for s in d["days"].values()])


def progress_rows():
    report = build()
    units = defaultdict(list)
    for r in report["rows"]:
        units[r["school_id"], r["term"]].append({
            k: r[k] for k in ("date", "moves", "level_counts", "source_rooms", "destination_rooms",
                              "peak_concurrent", "min_turnover_minutes")})
    for (school, term), days in sorted(units.items()):
        yield dict(school_id=school, term=term, scenario_id="room_relocation_notice", run_id=report["schema"],
                   coverage={"days": days, "scope": "published_meetings_with_undergraduate_code"},
                   evidence_type="real_partial", status="reference_only", **NONE,
                   blocker="no_linked_preincident_or_restored_person_schedules",
                   artifact_path="university/provenance/relocations/README.md")
