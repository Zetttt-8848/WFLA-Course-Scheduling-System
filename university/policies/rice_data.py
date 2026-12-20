"""Rice 202710 class meetings, excluding exams and institutional personnel."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
from datetime import date, datetime
from hashlib import sha256
import json
from pathlib import Path
import re

from . import _days
from .rice import LIST, ROOT, SCHOOL

TERM = "2026-fall"
DATA = Path(__file__).with_name("rice-fall")
KEYS = "subject ref course section part_of_term section_credits slots".split()
LIMIT = 750 * 1024


def slot_time(slot):
    if not slot:
        return None, None, None
    if re.fullmatch("[MTWRFSU]+", slot):
        return _days(slot), None, None
    parsed = re.fullmatch(r"(\d+:\d\d[AP]M) - (\d+:\d\d[AP]M) ([MTWRFSU]+)", slot)
    if not parsed:
        raise ValueError(f"Review time format {slot!r}")
    start, end = (datetime.strptime(x, "%I:%M%p").strftime("%H:%M") for x in parsed.groups()[:2])
    return _days(parsed[3]), start, end


def _encode(code, r):
    subject, number, section = r["code"].split()
    if subject != code or not re.fullmatch(r"\d{5}", r["ref"]):
        raise ValueError("Unexpected section")
    if not all(re.fullmatch("[A-Z0-9]+", x) for x in (subject, number, section)):
        raise ValueError("Unexpected course or section code")
    amount = r"(?:\d+|\d*\.\d+)"
    if not re.fullmatch(fr"{amount}(?: (?:TO|OR) {amount})?", r["units"]):
        raise ValueError(f"Review unit format {r['units']!r}")
    slots = [slot_time(t) for t in r["slots"]]
    return [code, r["ref"], subject + " " + number, section, r["part"], r["units"], slots]


def export(cache, folder, version):
    if folder.exists():
        raise ValueError("Choose a new directory to preserve snapshots")
    idx = json.loads((cache / "index.json").read_text("utf8"))
    if idx["source"]["url"] != ROOT:
        raise ValueError("Unexpected course source")
    labels = idx["facts"]
    if len(set(labels)) != len(labels) or not labels:
        raise ValueError("Review subject index")
    meta = dict(school_id=SCHOOL, term=TERM, version=version, index=idx["source"],
                scope="Fall Semester 2026 (202710), initial public search subject menu",
                schedule_url="https://registrar.rice.edu/fall-semester-2026-course-scheduling-information",
                calendar_url="https://registrar.rice.edu/calendars/fall-semester-2026",
                locations_url="https://registrar.rice.edu/students/class_meeting_locations",
                sources={}, columns=KEYS, slot_columns=["days", "start", "end"], parts=[])
    pieces, buf, seen = [], bytearray(), set()
    for key in labels:
        if not re.fullmatch("[A-Z0-9]+", key):
            raise ValueError("Unexpected topic")
        item = json.loads((cache / (key + ".json")).read_text("utf8"))
        if item["source"]["url"] != LIST + key:
            raise ValueError("Source does not match index")
        meta["sources"][key] = dict(item["source"], classes=len(item["facts"]))
        for row in item["facts"]:
            if row["ref"] in seen:
                raise ValueError("Review repeated CRN")
            seen.add(row["ref"])
            chunk = (json.dumps(_encode(key, row), separators=(",", ":")) + "\n").encode()
            if b"@" in chunk or len(chunk) > LIMIT:
                raise ValueError("Check for unexpected data")
            if len(buf) + len(chunk) > LIMIT:
                pieces.append(buf)
                buf = bytearray()
            buf.extend(chunk)
    if not buf:
        raise ValueError("No section rows")
    menu = json.loads((cache / "menu.json").read_text("utf8"))
    if (menu["term"] != "202710" or menu["url"] != ROOT or
            menu["codes"] != [k for k, row in meta["sources"].items() if row["classes"]]):
        raise ValueError("Fall term menu mismatch")
    meta["term_menu"] = menu
    pieces.append(buf)
    folder.mkdir(parents=True)
    for i, blob in enumerate(pieces, 1):
        name = f"sections-{i:03d}.jsonl"
        (folder / name).write_bytes(blob)
        meta["parts"].append(dict(name=name, sha256=sha256(blob).hexdigest(), records=blob.count(b"\n")))
    (folder / "index.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
                                      encoding="utf8", newline="\n")


def metadata():
    meta = json.loads((DATA / "index.json").read_text("utf8"))
    if meta["columns"] != KEYS or meta["school_id"] != SCHOOL or meta["term"] != TERM:
        raise ValueError("Unexpected Rice snapshot")
    return meta


def sections():
    meta = metadata()
    for part in meta["parts"]:
        raw = (DATA / part["name"]).read_bytes().replace(b"\r\n", b"\n")
        if sha256(raw).hexdigest() != part["sha256"] or raw.count(b"\n") != part["records"]:
            raise ValueError("Rice section hash or count mismatch")
        for text in raw.decode("utf8").splitlines():
            r = dict(zip(KEYS, json.loads(text), strict=True))
            source = meta["sources"][r["subject"]]
            yield dict(r, school_id=SCHOOL, term=TERM, retrieved=source["retrieved"],
                       snapshot=meta["version"], source=source["url"])


def meetings():
    """Published CLAS slots only. Never infer dates by copying the registrar calendar."""
    for row in sections():
        slots = row.pop("slots")
        for n, (days, a, b) in enumerate(slots or [(None, None, None)], 1):
            fixed = days and a and b and a < b
            yield dict(row, days=days, start=a, end=b, index=n, type=None, campus=None,
                       clock_status="fixed" if fixed else "unknown", status_code=None,
                       first=None, last=None, date_basis=None, room_id=None, room=None,
                       building=None, location_id=None, section_max=None, group_max=None)


def summarize():
    meta = metadata()
    data = list(sections())
    counts = Counter(r["subject"] for r in data)
    if len({r["ref"] for r in data}) != len(data) or any(
            counts[k] != src["classes"] for k, src in meta["sources"].items()):
        raise ValueError("Repeated CRN or subject count mismatch")
    rows = list(meetings())
    unknown = {r["ref"] for r in rows if r["clock_status"] != "fixed"}
    if set(counts) != set(meta["term_menu"]["codes"]):
        raise ValueError("Fall subject mismatch")
    return {"school_id": SCHOOL, "term": TERM, "initial_subjects": len(meta["sources"]),
            "menu_subjects": len(meta["term_menu"]["codes"]),
            "subjects_with_results": len(counts), "courses": len({r["course"] for r in data}),
            "parts_of_term": len({r["part_of_term"] for r in data}), "section_keys": len(data),
            "meeting_rows": len(rows), "timed_rows": sum(r["clock_status"] == "fixed" for r in rows),
            "complete_timed_sections": len(data) - len(unknown),
            "multiple_slot_sections": sum(len(r["slots"]) > 1 for r in data),
            "official_total_ug_sections": None, "availability_verified": None}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--dest", type=Path)
    parser.add_argument("--version", type=date.fromisoformat)
    args = parser.parse_args()
    if any(vars(args).values()):
        if not all(vars(args).values()):
            parser.error("Supply --cache --dest --version together")
        export(args.cache, args.dest, args.version.isoformat())
    else:
        print(json.dumps(summarize(), indent=2))
