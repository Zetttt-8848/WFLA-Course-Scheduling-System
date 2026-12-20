"""Dated, capacity-checked Rice case sets. No roster membership or inferred seats."""
from __future__ import annotations

from argparse import ArgumentParser
from datetime import date
import json
from pathlib import Path
import re

from . import _range
from .rice import DETAIL
from .rice_data import sections, slot_time

DATA = Path(__file__).with_name("rice-cases")
FIELDS = ("ref code meetings section_max group_max cross_list other_sections level_list flags "
          "type mode as_of").split()
MONTHS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()


def _iso(raw):
    d, m, y = raw.split("-")
    return date(int(y), MONTHS.index(m) + 1, int(d)).isoformat()


def _parse(slot):
    match = re.fullmatch(r"(.+) \((\d+-[A-Z]{3}-\d{4}) - (\d+-[A-Z]{3}-\d{4})\)", slot)
    if not match:
        raise ValueError(f"Unknown dated slot: {slot}")
    a, b = _iso(match[2]), _iso(match[3])
    days, start, end = slot_time(match[1])
    if not start or not end or start >= end or b < a:
        raise ValueError("Review unresolved meeting slot")
    return [days, start, end, a, b]


def _json(path):
    return json.loads(path.read_text("utf8"))


def _validate(sub, report):
    if report["subject"] != sub or report["term"] != "2026-fall" or report["school_id"] != "rice.edu":
        raise ValueError("Unexpected case set")
    s = {r["ref"]: r for r in sections()}
    required = {ref for ref, r in s.items() if r["subject"] == sub and any(x[1] for x in r["slots"])}
    details = report["details"]
    cross = {c for ref in required for c in details[ref]["cross_list"]}
    if set(details) != required | cross or report["primary"] != sorted(required):
        raise ValueError("Unresolved or additional section identities")
    for ref, row in details.items():
        if row["source"]["url"] != DETAIL + ref or row["ref"] != ref:
            raise ValueError("Wrong source")
        if s[ref]["course"] + " " + s[ref]["section"] != row["code"]:
            raise ValueError("Course code differs from the public schedule")
        if [slot[:3] for slot in row["meetings"]] != s[ref]["slots"]:
            raise ValueError("Meeting slots differ from the public schedule")
        for slot in row["meetings"]:
            _range(slot[3], slot[4])
        for k in ("section_max", "group_max"):
            if row[k] is not None and (type(row[k]) is not int or row[k] < 0):
                raise ValueError("Invalid capacity")
        peers = set(row["cross_list"])
        if ref in peers or len(peers) != len(row["cross_list"]):
            raise ValueError("Duplicate cross-list identity")
        if not set(row["other_sections"]).issubset(s):
            raise ValueError("Unknown other section")
        if not peers and row["group_max"] is not None:
            raise ValueError("Unresolved combined cap")
        for peer in peers:
            if peer not in details or peers | {ref} != {peer, *details[peer]["cross_list"]}:
                raise ValueError(f"Unclosed cross-list set {ref} -> {peer}")
            if row["group_max"] is None or row["group_max"] != details[peer]["group_max"]:
                raise ValueError("Inconsistent combined maximum")
    totals = report.get("aggregate")
    if totals is not None and (totals["calls"] < 10 or totals["numerator"] < 10
                               or totals["calls"] != len(required)
                               or totals["denominator"] != sum(details[r]["section_max"] for r in required)):
        raise ValueError("Invalid aggregate scope")


def export(cache, sub, dest, version):
    if not re.fullmatch("[A-Z]{2,8}", sub):
        raise ValueError("Invalid subject")
    target = dest / (sub + ".json")
    if target.exists():
        raise ValueError("Use a new directory to preserve snapshots")
    scope = sorted(r["ref"] for r in sections() if r["subject"] == sub and any(x[1] for x in r["slots"]))
    if not scope:
        raise ValueError("No published timed sections")
    aggregate = None
    caps = {}
    if (cache / (sub + "-aggregate.json")).exists():
        data = _json(cache / (sub + "-aggregate.json"))
        if data["subject"] != sub:
            raise ValueError("Wrong aggregate")
        caps = {r["ref"]: r for r in data["records"]}
        if set(caps) != set(scope):
            raise ValueError("Reconcile partial totals before publishing")
        aggregate = {k: data[k] for k in ("calls", "numerator", "denominator")}
    elif (cache / (sub + "-total.json")).exists():
        data = _json(cache / (sub + "-total.json"))
        aggregate = {k: data[k] for k in ("calls", "numerator", "denominator")}
    records = {}
    queue = list(scope)
    for ref in queue:
        if not re.fullmatch(r"\d{5}", ref):
            raise ValueError("Unexpected CRN")
        item = _json(cache / (ref + ".json"))
        row = item["facts"]
        if set(row) != set(FIELDS):
            raise ValueError("Unexpected data in section details")
        row["meetings"] = [_parse(m) for m in row["meetings"]]
        row["source"] = item["source"]
        if ref in caps:
            cap = caps[ref]
            if cap["source"]["url"] != DETAIL + ref or row["section_max"] not in (None, cap["section_max"]):
                raise ValueError("Public maximum changed")
            row.update(section_max=cap["section_max"], as_of=cap["as_of"], cap_source=cap["source"])
            if cap["permission_required"] and "permission_required" not in row["flags"]:
                row["flags"].append("permission_required")
        for related in row["cross_list"]:
            if related not in queue:
                queue.append(related)
        records[ref] = row
    report = {"school_id": "rice.edu", "term": "2026-fall", "version": version, "subject": sub,
              "scope": "All published timed CRNs in subject plus directly cross-listed CRNs",
              "rule": "https://registrar.rice.edu/facstaff/cross_list_courses",
              "glossary": "https://registrar.rice.edu/facstaff/catalog-rules",
              "primary": scope, "aggregate": aggregate, "details": records}
    _validate(sub, report)
    body = (json.dumps(report, indent=2, ensure_ascii=False) + "\n").encode()
    if b"@" in body or b'"enrolled"' in body or len(body) > 765 * 1024:
        raise ValueError("Review possible personal data or oversized file")
    dest.mkdir(parents=True, exist_ok=True)
    target.write_bytes(body)


def subjects():
    return tuple(sorted(p.stem for p in DATA.glob("*.json")))


def load(subject):
    if subject not in subjects():
        raise KeyError(subject)
    report = _json(DATA / (subject + ".json"))
    _validate(subject, report)
    return report


def meetings(subject):
    """Dated slots including related sections. Deduplicate by ref/index across case sets."""
    report = load(subject)
    base = {r["ref"]: r for r in sections()}
    for ref, row in report["details"].items():
        shared = sorted({ref, *row["cross_list"]})
        for n, (days, a, b, first, last) in enumerate(row["meetings"], 1):
            out = dict(base[ref], **{k: row[k] for k in FIELDS if k not in ("code", "meetings")})
            out.pop("slots")
            out.update(primary=ref in report["primary"], source=row["source"]["url"],
                       retrieved=row["source"]["retrieved"], snapshot=report["version"],
                       index=n, days=days, start=a, end=b, clock_status="fixed",
                       first=first, last=last, date_basis="meeting",
                       group_id="+".join(shared) if len(shared) > 1 else None,
                       room_id=None, location_id=None, status_code=None,
                       ug_listed="Undergraduate" in row["level_list"] or None)
            yield out


def summarize(subject):
    report = load(subject)
    rows = list(meetings(subject))
    main = {r["ref"]: r for r in rows if r["primary"]}
    all_refs = {r["ref"] for r in rows}
    return dict(subject=subject, timed_primary_sections=len(main), linked_external=len(all_refs) - len(main),
                dated_meetings=len(rows), primary_dated_meetings=sum(r["primary"] for r in rows),
                explicit_undergraduate=sum(bool(r["ug_listed"]) for r in main.values()),
                combined_groups=len({r["group_id"] for r in rows if r["group_id"]}),
                with_section_max=sum(r["section_max"] is not None for r in main.values()),
                permission_required=sum("permission_required" in r["flags"] for r in main.values()),
                aggregate=report["aggregate"], available_seats=None)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--subject")
    parser.add_argument("--dest", type=Path)
    parser.add_argument("--version", type=date.fromisoformat)
    args = parser.parse_args()
    if any(vars(args).values()):
        if not all(vars(args).values()):
            parser.error("Supply --cache --dest --subject --version together")
        export(args.cache, args.subject, args.dest, args.version.isoformat())
    else:
        print(json.dumps([summarize(s) for s in subjects()], indent=2))
