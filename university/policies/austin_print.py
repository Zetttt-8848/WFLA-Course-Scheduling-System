"""One checked UT Austin Fall 2026 public print edition. Performs no network operations.

Run with a local, authorized PDF using the PyMuPDF edition in AUSTIN_PRINT.md.
No original text, instructor names or derived name hashes are written to the projection.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re

from . import DAYS
from . import austin


def _check(test, issue):
    if not test:
        raise ValueError(issue)


def _row_type(x, size, text):
    """Print-space x from the left edge of one of the two columns (PDF points)."""
    if size == 12:
        return "division"
    if size == 8 and abs(x) < .2:
        return "course"
    if size == 8 and abs(x - 54) < .2:
        return "title"
    if size != 7:
        raise ValueError("Unknown row size")
    if abs(x - 54) < .2:
        return "entry" if text.startswith("•") else "note"
    if 58 <= x <= 59:
        return "unique"
    if abs(x - 81) < .2:
        return "day"
    if 109 <= x < 119 or abs(x - 144) < .2:
        return "time"
    if abs(x - 193.6) < .2:
        return "staff"
    raise ValueError("Unrecognized layout")


def _page_rows(doc):
    """Preserve printed column order, even across a page/column break within a group."""
    _check(len(doc) == 362, "Unexpected number of pages")
    for p, page in enumerate(doc, 1):
        offset = 36 if p % 2 else 18
        rows = defaultdict(dict)
        headers = []
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", ()):
                for s in line["spans"]:
                    text = s["text"].strip()
                    if not text:
                        continue
                    x, y = (round(v, 1) for v in s["origin"])
                    size = round(s["size"], 1)
                    if y <= 27:
                        headers.append(text)
                        continue
                    if (y == 750.3 and text == str(p) and (x < 24 or x > 575)):
                        continue
                    if size in (9, 10, 14, 18, 84.9):
                        continue  # department headings, cover labels, background
                    col = int(x >= offset + 280)
                    slot = _row_type(x - offset - col * 284.5, size, text)
                    row = rows[p, col, y]
                    _check(slot not in row, "Repeated layout cell")
                    row[slot] = text
        _check(Counter(headers) == Counter("course unique days time room instructor".split() * 2),
               "Unexpected page headers")
        yield from sorted(rows.items())


def _groups(doc):
    """Ephemeral page rows grouped by bullet and inherited course/topic. Never export raw."""
    div = -1
    code = None
    group = 0
    record = None
    for pos, row in _page_rows(doc):
        if "division" in row:
            # Jackson School heading is printed in two consecutive 12-point lines.
            if pos != (161, 0, 56.6):
                div += 1
            code = None
            continue
        if "course" in row:
            code = row["course"]
            _check(austin.CODE.fullmatch(code), "Unexpected course code")
        if "title" in row:
            _check(code and 0 <= div < len(austin.DIVISIONS), "Missing course or school")
            title = row["title"]
            notes = []
            group += 1
            first = pos[0]
        elif "note" in row:
            notes.append(row["note"])
        elif "entry" in row:
            if record:
                yield record
            label = (row.get("unique") or row["entry"][1:]).strip().split()
            _check(len(label) in (1, 2) and re.fullmatch(r"[0-9]{5}", label[0]), "Invalid unique number")
            note = re.sub(r"(?<=[A-Za-z])-\s+(?=[a-z])", "", " ".join(notes))
            record = dict(division=austin.DIVISIONS[div], course=code, group=group,
                          header_page=first, unique=label[0], title=title, note=note, segments=tuple(notes),
                          lines=[(pos, row, label[1] if len(label) == 2 else None)])
        else:
            _check(record and "time" in row and set(row) <= {"day", "time"}, "Orphan meeting")
            record["lines"].append((pos, row, row.get("day")))
    if record:
        yield record
    _check(div == len(austin.DIVISIONS) - 1 and group == 7377, "Missing school or group")


def _clock(text):
    """Decode printed end P and the latest start preceding it within a 12-hour cycle."""
    m = re.fullmatch(r"([0-9]{1,2})([0-5][0-9]) - ([0-9]{1,2})([0-5][0-9])(P?)", text)
    _check(m, "Unexpected printed clock")
    a, b, c, d, pm = m.groups()
    _check(1 <= int(a) <= 12 and 1 <= int(c) <= 12, "Clock hour outside 1..12")
    end = int(c) * 60 + int(d) + (720 if pm and int(c) != 12 else 0)
    start = int(a) * 60 + int(b)
    if start + 720 < end:
        start += 720
    _check(6 * 60 <= start < end <= 23 * 60, "Invalid daytime class interval")
    return tuple(f"{v // 60:02}:{v % 60:02}" for v in (start, end))


def _days(token):
    if token is None:
        return None
    days = token.replace("TH", "R")
    _check(days and days == "".join(x for x in DAYS if x in days), "Unexpected day token")
    return days


def _time_location(value):
    parts = (value or "").split()
    start = end = building = room = None
    if len(parts) in (3, 5):
        start, end = _clock(" ".join(parts[:3]))
        parts = parts[3:]
    if parts:
        _check(len(parts) == 2 and re.fullmatch(r"[A-Z0-9]{1,4}", parts[0])
               and re.fullmatch(r"[A-Z0-9.]+", parts[1]), "Unexpected room")
        building, room = parts
    return start, end, building, room


def _staff(text, ids):
    # Printed surname + initial, not an employee identifier. Truncated labels unresolved.
    if not text:
        return [], "missing"
    if not re.fullmatch(r"[^,]+, \S", text):
        return [], "incomplete_label"
    token = ids.setdefault(text, f"P{len(ids)+1:05d}")
    return [token], "printed_label_only"


def _section(record, ids):
    meetings = []
    unattached = []
    for index, (pos, data, day) in enumerate(record["lines"], 1):
        page, col, y = pos
        start, end, building, room = _time_location(data.get("time"))
        _check(not day or start, "Weekday without time")
        if index > 1 and not day:
            _check(room and not start, "Unclassified extra location")
            unattached.append(dict(page=page, building=building, room=room))
            continue
        teachers, basis = _staff(data.get("staff"), ids)
        meetings.append(dict(index=index, page=page, column=col+1, days=_days(day),
                             start=start, end=end, building=building, room=room, teachers=teachers,
                             staff_basis=basis))
    note = record["note"]
    rank, units = austin.rank_units(record["course"], record["division"],
                                   noncredit=record["title"] in ("DISCUSSION", "LABORATORY"))
    # These flags are pointers for follow-up review, not adjudicated permissions.
    base = {k: record[k] for k in ("unique", "course", "division", "group", "header_page")}
    return dict(**base, rank=rank, units=units, page=meetings[0]["page"],
                teachers=meetings[0]["teachers"], staff_basis=meetings[0]["staff_basis"],
                meetings=meetings, unattached_rooms=unattached,
                special_pattern=bool(re.search(
                    r"\b(?:class meets\b(?! with)|dates?|(?:first|last|second) half|"
                    r"(?:August|September|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.? [0-9])", note, re.I)),
                meets_with=bool(re.search(r"\bmeets with\b", note, re.I)),
                same_as=bool(re.search(r"\bsame as\b", note, re.I)),
                prerequisite_notice=bool(re.search(r"\bprerequisites?\b", note, re.I)),
                restriction_notice=bool(re.search(r"\brestricted\b", note, re.I)))


def _audit(doc, result):
    """Reconcile the page and number independently from text, words and layout."""
    by_text = Counter()
    by_column = Counter()
    for p, page in enumerate(doc, 1):
        offset = 36 if p % 2 else 18
        by_text.update((p, token) for token in re.findall(r"•\s*([0-9]{5})\b", page.get_text()))
        for x, _, _, _, word, *_ in page.get_text("words"):
            if min(abs(x - offset - 58.55), abs(x - offset - 284.5 - 58.55)) < .5:
                if re.fullmatch(r"[0-9]{5}", word):
                    by_column[p, word] += 1
    expected = Counter((r["page"], r["unique"]) for r in result)
    _check(by_text == expected == by_column, "Disagreement in source page or unique numbers")


def parse(doc):
    ids = {}
    result = [_section(row, ids) for row in _groups(doc)]
    _check(len(result) == len({r["unique"] for r in result}) == 11659, "Missing or repeated number")
    _check(sum(len(r["meetings"]) for r in result) == 14243, "Lost attached meeting")
    _audit(doc, result)
    return result


def serialize(rows):
    return b"".join((json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n").encode() for r in rows)


def open_print(path):
    import pymupdf
    data = Path(path).read_bytes()
    _check(sha256(data).hexdigest() == austin.DIGEST, "Unreviewed PDF edition; stop before parsing")
    return pymupdf.open(stream=data, filetype="pdf")


def write_new(path, data):
    with Path(path).open("xb") as f:
        f.write(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("projection", type=Path)
    args = parser.parse_args()
    with open_print(args.pdf) as doc:
        rows = parse(doc)
    data = serialize(rows)
    manifest = austin.manifest()
    _check(sha256(data).hexdigest() == manifest["projection_sha256"], "Different projection")
    _check(austin.statistics(rows) == manifest["statistics"], "Aggregate mismatch")
    write_new(args.projection, data)
    print(json.dumps(manifest["statistics"], indent=2))


if __name__ == "__main__":
    main()
