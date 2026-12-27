"""Normalize only class scheduling facts. Publish differences against the earlier department sheet."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from pathlib import Path
import re

from .public import (CAMPUS, COURSE_SET, DESIGN, EXTENDED, HERE, KINDS, NOTE_KEYS,
                     courses, digest, frozen, read, require, spec, url)

FIELDS = ("campus", "kind", "credits", "levels", "registration", "honors", "abroad", "flags", "note_labels")
CLOCK_FIELDS = ("days", "slot", "place")
OLD = "basic"
NEW = "extended"
FROZEN = "1d4e2927ca42d15312cd91ebc5f183291ff6e0ad7eb9e671b3521edba64ab07e"


def _group_fields(rows):
    result = {}
    for key in FIELDS:
        groups = defaultdict(list)
        values = {}
        for crn, r in sorted(rows.items()):
            val = r[key]
            signature = digest(val)
            groups[signature].append(crn)
            values[signature] = val
        result[key] = [[values[signature], ids] for signature, ids in groups.items()]
    return result


def _base(clock):
    return {k: clock[k] for k in CLOCK_FIELDS}


def _department(r):
    return dict(days=r["days"], slot=[r["start"], r["end"]] if r["clock_status"] == "fixed" else None,
                place=r["building_code"] + "|" + r["room"] if r["building_code"] else None)


def as_basic(rows):
    """The first pass retained a generic kind for every supplemental exam event."""
    result = {}
    for crn, r in rows.items():
        v = {k: value for k, value in r.items() if k not in ("credits", "note_labels")}
        v["meetings"] = [{**m, "kind": "other" if m["kind"] == "common_exam" else m["kind"]}
                         for m in r["meetings"]]
        result[crn] = v
    return result


def manifest(number, rec):
    require(rec["url"] == url(number) and rec["http_status"] == 200
            and rec["digest"] == digest(rec["rows"]), "Incomplete public listing")
    return {k: rec[k] for k in ("checked", "http_status", "response_sha256", "digest")}


def summarize(folder, first=None):
    d = spec()
    index = {}
    rows = {}
    schedule = {r["ref"]: r for r in frozen()}
    dates = set()
    extras, differences, further = {}, {}, {}
    for n in courses():
        current = read(Path(folder).resolve() / (n + ".json"))
        index[n] = {"url": url(n), NEW: manifest(n, current)}
        if first is not None:
            earlier = read(Path(first).resolve() / (n + ".json"))
            index[n][OLD] = manifest(n, earlier)
            require(earlier["rows"] == as_basic(current["rows"]), "Listing fields changed between passes")
        for ref, r in sorted(current["rows"].items()):
            require(ref not in rows and r["meetings"] and r["meetings"][0]["kind"] == r["kind"],
                    "Review duplicated registration number or missing primary meeting")
            rows[ref] = r
            for clock in r["meetings"]:
                dates.add(tuple(clock["dates"] or []))
            if len(r["meetings"]) > 1:
                further[ref] = [{**_base(m), "kind": m["kind"]} for m in r["meetings"][1:]]
            printed = _base(r["meetings"][0])
            if ref in schedule:
                prior = schedule[ref]
                require((prior["course"], prior["section"]) == ("MATH " + n, r["section"]),
                        "Source course or section changed")
                if printed != _department(prior):
                    differences[ref] = printed
            else:
                extras[ref] = [n, r["section"], printed]
    require(schedule.keys() <= rows.keys() and len(dates) == 1, "Review missing or changed course periods")
    return dict(schema="gt_oscar_ug_ledger_v1", design=DESIGN, school_id=d["school_id"], term=d["term"],
                sources=index, academic_dates=list(next(iter(dates))), fields=_group_fields(rows),
                additional_crns=extras, changed_primary=differences, extra_meetings=further)


def _validate_time(value):
    require(value is None or re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5][0-9]", value), "Invalid clock string")


def _validate_clock(m):
    require(set(m) == {*CLOCK_FIELDS, "kind", "dates"}, "Unexpected clock field")
    if m["slot"] is not None:
        a, b = m["slot"]
        _validate_time(a)
        _validate_time(b)
        require(a < b and m["days"] and re.fullmatch("[MTWRFSU]{1,7}", m["days"]), "Invalid time or days")
    else:
        require(m["days"] is None, "Partially specified time needs review")
    require(m["kind"] in {*KINDS.values(), "common_exam"} and
            (m["place"] in {None, "other"} or re.fullmatch(r"\d{3}[a-z]?\|[*A-Z0-9-]{1,12}", m["place"])),
            "Unknown meeting kind or room")


def check_rows(rows):
    for k, r in rows.items():
        require(re.fullmatch(r"\d{5}", k) and re.fullmatch(r"[A-Za-z0-9]{1,8}", r["section"]),
                "Unexpected section label")
        require(r["campus"] in set(CAMPUS.values()) and r["kind"] in set(KINDS.values())
                and (r["credits"] is None or re.fullmatch(r"\d{1,2}\.\d{3}", r["credits"]))
                and set(r["flags"]) <= NOTE_KEYS.keys() and set(r["note_labels"]) <= {*EXTENDED, "same_course_set"}
                and all(type(r[b]) is bool for b in ("honors", "abroad")), "Invalid listing metadata")
        require(r["levels"] == sorted(set(r["levels"])) and set(r["levels"]) <= {"ug", "grad"},
                "Unknown academic-level label")
        if r["registration"] is not None:
            start, end = r["registration"]
            require(datetime.fromisoformat(start) <= datetime.fromisoformat(end), "Registration date order")
        for m in r["meetings"]:
            _validate_clock(m)


def reconstruct(data, both=True):
    d = spec()
    require((data["school_id"], data["term"], data["design"]) == (d["school_id"], d["term"], DESIGN)
            and data["schema"] == "gt_oscar_ug_ledger_v1" and set(data["sources"]) == set(courses()),
            "Scope changed")
    base = {r["ref"]: (r["course"].split()[-1], r["section"], _department(r)) for r in frozen()}
    require(set(data["changed_primary"]) <= base.keys() and not (data["additional_crns"].keys() & base.keys()),
            "Unexpected exception to the source sheet")
    base.update(data["additional_crns"])
    ids = set(base)
    require(set(data["fields"]) == set(FIELDS) and set(data["extra_meetings"]) <= ids, "Inconsistent fields")
    rows = {ref: {"section": s} for ref, (_, s, _) in base.items()}
    for key, groups in data["fields"].items():
        seen = set()
        for value, keys in groups:
            require(keys and set(keys) <= ids and keys == sorted(set(keys)) and not seen.intersection(keys),
                    "Missing or duplicated field group")
            for k in keys:
                rows[k][key] = value
            seen.update(keys)
        require(seen == ids, "Missing field group")
    start, end = data["academic_dates"]
    require(datetime.fromisoformat(start) < datetime.fromisoformat(end), "Invalid term range")
    for k, r in rows.items():
        m = data["changed_primary"].get(k, base[k][2])
        r["meetings"] = [{"kind": r["kind"], "dates": [start, end], **m}]
        r["meetings"].extend({"dates": [start, end], **v} for v in data["extra_meetings"].get(k, []))
    check_rows(rows)
    counts = {}
    for n, src in data["sources"].items():
        require(src["url"] == url(n), "Wrong public course link")
        part = {ref: v for ref, v in rows.items() if base[ref][0] == n}
        counts[n] = len(part)
        for key in ([OLD, NEW] if both else [NEW]):
            info = src[key]
            require(info["http_status"] == 200 and re.fullmatch(r"[a-f0-9]{64}", info["response_sha256"])
                    and datetime.fromisoformat(info["checked"]).utcoffset().total_seconds() == 0
                    and digest(part if key == NEW else as_basic(part)) == info["digest"],
                    "Reconstructed course does not match the source digest")
        if both:
            require(src[OLD]["checked"] < src[NEW]["checked"], "Source pass dates reversed")
    require(sum(counts.values()) == len(rows), "Unknown course number")
    return {k: {**row, "number": base[k][0], "in_department": k not in data["additional_crns"]}
            for k, row in sorted(rows.items())}


def load():
    data = read(HERE / "ledger.json")
    require(digest(data) == FROZEN, "OSCAR evidence changed")
    return data


def replay(folder, first=None):
    d = summarize(folder, first)
    reviewed = load()
    require(reconstruct(d, first is not None) == reconstruct(reviewed), "A public schedule has changed")
    return d
