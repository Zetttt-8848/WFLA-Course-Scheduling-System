"""P83 note-derived companion to the frozen Austin Fall 2026 P82 print projection.

Schedules are never fetched. Output contains typed facts, no free-form note text.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import date, timedelta
from hashlib import sha256
import json
from pathlib import Path
import re

from . import austin, austin_print
from . import DAYS

MANIFEST = Path(__file__).with_name("austin_notes_manifest.json")
MONTHS = ("August", "September", "October", "November", "December")
MONTH = "(?:" + "|".join(MONTHS) + ")"
DATE_SPAN = re.compile(r"\b(?:class|course) meets (" + MONTH + r") ([0-9]{1,2})- ?(?:(" +
                       MONTH + r") )?([0-9]{1,2})(?=\.| in Austin, Texas|$)", re.I)
CLAUSE = re.compile(r"\b(same as|meets with)\s+([^.]+)", re.I)
TARGET = re.compile(r"([A-Z](?: ?[A-Z]){0,2} [0-9]{3}[A-Z]{0,2})(?: \(TOPIC ([0-9]+)\))?")
SEQUENCES = {"02595", "02600", "02605", "02610"}
ALSO = {"02820", "02835"}
LISTS = {"12715", "12745", "12860", "12880", "12885", "12890", "19105", "30645", "30650",
         "30655", "30660", "32610", "32615", "32620", "32625", "44180"}


def _iso(month, number):
    return date(2026, MONTHS.index(month.title()) + 8, int(number)).isoformat()


def _range(first, last):
    current = date.fromisoformat(first)
    stop = date.fromisoformat(last)
    if current > stop:
        raise ValueError("Reversed date bounds")
    while current <= stop:
        yield current.isoformat()
        current += timedelta(days=1)


def _date_list(text):
    """Month carry-forward and inclusive ranges only within an explicit enumeration."""
    dates = []
    month = None
    for part in re.split(r"(?:, (?:and )?| and )", text.strip().rstrip(".").strip()):
        m = re.fullmatch(r"(?:(" + MONTH + r") )?(\d{1,2})(?:-(\d{1,2}))?", part)
        if not m or (not m[1] and not month):
            raise ValueError("Unexpected day list")
        month = m[1] or month
        dates.extend(_range(_iso(month, m[2]), _iso(month, m[3] or m[2])))
    if dates != sorted(set(dates)):
        raise ValueError("Unordered day list")
    return dates


def _targets(text):
    """Read separate clauses. No link inference from shared title, room or teacher."""
    results = []
    for kind, items in CLAUSE.findall(text.replace("TOP- IC", "TOPIC")):
        for item in items.split(", "):
            match = TARGET.fullmatch(item)
            if not match:
                raise ValueError("Unreviewed cross-reference format")
            results.append(dict(kind=kind.lower().replace(" ", "_"), course=match[1],
                                topic=int(match[2]) if match[2] else None))
    return results


def _business(unique, text):
    # The first printed meeting omits the later Tuesday block. Nothing establishes
    # the Tuesday/Friday rooms or that the first printed instructor carries over.
    text = text.replace("2pm- 4pm", "2pm-4pm").replace("Septembe r", "September")
    windows = []
    for first, last, day, start_mo, start_d, end_mo, end_d in re.findall(
        r"Class meets ([23])pm-([34])pm (Monday|Tuesday|Wednesday)s, (" + MONTH +
        r") (\d{1,2})-(" + MONTH + r") (\d{1,2})", text
    ):
        windows.append(dict(days=day[0], start=f"{12+int(first)}:00", end=f"{12+int(last)}:00",
                            first=_iso(start_mo, start_d), last=_iso(end_mo, end_d)))
    if len(windows) != 2 or windows[1]["days"] != "T":
        raise ValueError("Expected two phases of B A 181C")
    if unique in ("02595", "02605"):
        if not re.search(r"also meets 2pm-4pm Fridays,? August 21 and September 4", text):
            raise ValueError("Missing additional Friday dates")
        windows.append(dict(days="F", start="14:00", end="16:00", dates=["2026-08-21", "2026-09-04"]))
    return dict(kind="two_phases", windows=windows)


def _calendar(unique, raw):
    text = re.sub(r"(?<=[A-Za-z])-\s+(?=[a-z])", "", raw)
    if unique in SEQUENCES:
        return _business(unique, text)
    if unique in LISTS:
        date_list = re.search(r"Class meets (?:1-5pm )?((?:" + MONTH + r") [^.]+)", text)
        if not date_list:
            raise ValueError("Missing dates in an enumerated note")
        result = dict(kind="explicit_list", dates=_date_list(date_list[1]))
        if unique == "19105":
            if "Class meets 1-5pm" not in text:
                raise ValueError("Missing dated clock")
            result.update(start="13:00", end="17:00")
        return result
    if unique == "23135":  # broken word in the PDF text layer
        text = text.replace("C lass meets", "Class meets")
    if unique == "34420" and "Class September 8-December 7" in text:
        return dict(kind="date_only_hint", first="2026-09-08", last="2026-12-07")
    values = DATE_SPAN.findall(text)
    if not values:
        return None
    if len(values) != 1:
        raise ValueError("Multiple teaching spans require review")
    mo1, d1, mo2, d2 = values[0]
    result = dict(kind="range", first=_iso(mo1, d1), last=_iso(mo2 or mo1, d2))
    if result["first"] > result["last"]:
        raise ValueError("Reversed teaching span")
    if unique in ALSO:
        if "Class also meets Friday, August 21 and September 4" not in text:
            raise ValueError("Missing additional Friday line")
        result["extra_dates"] = ["2026-08-21", "2026-09-04"]
    return result


def annotation(unique, raw):
    targets = _targets(raw)
    calendar = _calendar(unique, raw)
    concurrent = bool(re.search(r"\bconcurrent(?:ly)?\b", raw, re.I))
    if targets or calendar or concurrent:
        return dict(unique=unique, links=targets, calendar=calendar, concurrent_notice=concurrent)
    return None


def extract(doc):
    rows = []
    for record in austin_print._groups(doc):
        item = annotation(record["unique"], " ".join(record["segments"]))
        if item:
            rows.append(item)
    return rows


def annotations(path):
    data = Path(path).read_bytes()
    if sha256(data).hexdigest() != manifest()["notes_sha256"]:
        raise ValueError("Expected reviewed P83 projection")
    return {item["unique"]: item for item in (json.loads(line) for line in data.splitlines())}


def _bounded(dates, spec):
    return [d for d in dates if spec["first"] <= d <= spec["last"]]


def _window_dates(window):
    if "dates" in window:
        return list(window["dates"])
    return _bounded(austin.regular_dates(window["days"]), window)


def _extra(window, index):
    return dict(index=index, start=window.get("start"), end=window.get("end"),
                days=window["days"], dates=_window_dates(window), date_basis="additional_note",
                room=None, building=None, teachers=[], staff_basis="missing")


def _annotate(r, item):
    """Keep P82 meeting dates unchanged; expose separately filtered candidates."""
    calendar = item.get("calendar")
    r.update(note_links=item.get("links", []), concurrent_notice=item.get("concurrent_notice", False),
             date_note=calendar, extra_meetings=[])
    for m in r["meetings"]:
        m.update(candidate_dates=m["dates"], candidate_basis=m["date_basis"])
    if calendar is None:
        return
    kind = calendar["kind"]
    if kind == "range":
        for m in r["meetings"]:
            if m["dates"] is not None:
                m.update(candidate_dates=_bounded(m["dates"], calendar), candidate_basis="term_intersection")
        if calendar.get("extra_dates"):
            r["extra_meetings"].append(_extra(dict(days="F", dates=calendar["extra_dates"]), "extra1"))
        return
    if kind == "date_only_hint":
        return
    if len(r["meetings"]) != 1:
        raise ValueError("Multiple meetings need date attribution")
    head = r["meetings"][0]
    if kind == "two_phases":
        w = calendar["windows"][0]
        if not all(head[field] == w[field] for field in ("days", "start", "end")):
            raise ValueError("First phase disagrees with printed row")
        head.update(candidate_dates=_window_dates(w), candidate_basis="term_intersection")
        for i, other in enumerate(calendar["windows"][1:], 1):
            r["extra_meetings"].append(_extra(other, f"extra{i}"))
    elif kind == "explicit_list":
        actual = calendar["dates"]
        weekdays = {DAYS[date.fromisoformat(d).weekday()] for d in actual}
        if head["days"] and set(head["days"]) != weekdays:
            raise ValueError("Date list conflicts with printed weekday")
        head.update(candidate_dates=list(actual), candidate_basis="explicit_list")
        # If the clock occurs only in a note, leave the printed field unchanged.
        if "start" in calendar:
            head.update(note_start=calendar["start"], note_end=calendar["end"])


def sections(path, notes):
    """P82 rows with separate candidate dates and extra meetings. Not an occupancy proof."""
    data = austin.sections(path)
    extra = annotations(notes)
    for row in data:
        _annotate(row, extra.pop(row["unique"], {}))
    if extra:
        raise ValueError("Orphaned unique numbers")
    return data


def _key(m):
    return (m["days"], m["start"], m["end"], m["building"], m["room"])


def pairs(rows):
    """Symmetric explicit course references plus exact day/time/room on a component.

    Not a proof of a joint class, not a merge instruction, and not additive seats.
    """
    targets = {r["unique"]: {a["course"] for a in r["note_links"]} for r in rows}
    seen = defaultdict(list)
    for right in rows:
        u = right["unique"]
        if not targets[u]:
            continue
        for m in right["meetings"]:
            key = _key(m)
            if not all(key):
                continue
            for left, old in seen[key]:
                v = left["unique"]
                if (left["course"] == right["course"] or left["course"] not in targets[u]
                        or right["course"] not in targets[v]):
                    continue
                if not set(m["candidate_dates"] or ()) & set(old["candidate_dates"] or ()):
                    continue
                yield dict(left=v, right=u, left_index=old["index"], right_index=m["index"],
                           same_staff_label=bool(set(old["teachers"]) & set(m["teachers"])),
                           same_candidate_dates=old["candidate_dates"] == m["candidate_dates"],
                           shared_capacity=None)
            seen[key].append((right, m))


def statistics(rows):
    matches = list(pairs(rows))
    calendars = [r for r in rows if r["date_note"]]
    return dict(
        explicit_course_targets=sum(len(r["note_links"]) for r in rows),
        mentions={k: sum(any(a["kind"] == k for a in r["note_links"]) for r in rows)
                  for k in ("same_as", "meets_with")},
        co_meetings_recovered=sum(not r["meets_with"] and any(
            a["kind"] == "meets_with" for a in r["note_links"]) for r in rows),
        possible_concurrent=sum(r["concurrent_notice"] for r in rows),
        calendar_notes=dict(Counter(r["date_note"]["kind"] for r in calendars)),
        undergraduate_calendar_notes=sum(r["rank"] in ("lower", "upper") for r in calendars),
        changed_day_sets=sum(m["dates"] != m["candidate_dates"] for r in rows for m in r["meetings"]),
        additional_windows=sum(len(r["extra_meetings"]) for r in rows),
        candidate_component_pairs=len(matches),
        matching_staff_labels=sum(m["same_staff_label"] for m in matches),
        candidate_numbers=len({m[k] for m in matches for k in ("left", "right")}),
        unreviewed_special_numbers=sum(r["special_pattern"] and not r["date_note"] for r in rows),
    )


def manifest():
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def summary():
    return manifest()["statistics"]


def progress_rows():
    yield dict(school_id="utexas.edu", term="2026-fall", scenario_id="ut_austin_print_notes",
               run_id="austin-print-notes-p83-20261226", evidence_type="real_partial",
               artifact_path="university/policies/AUSTIN_NOTES.md", status="reference_only",
               blocker="reciprocal_course_links_do_not_identify_shared_sections_or_joint_capacity",
               coverage=summary())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.pdf or args.output:
        if not (args.pdf and args.output):
            parser.error("Provide both --pdf and --output")
        with austin_print.open_print(args.pdf) as doc:
            data = austin_print.serialize(extract(doc))
        if sha256(data).hexdigest() != manifest()["notes_sha256"]:
            raise ValueError("Changed note extraction")
        austin_print.write_new(args.output, data)
    print(json.dumps(summary(), indent=2))


if __name__ == "__main__":
    main()
