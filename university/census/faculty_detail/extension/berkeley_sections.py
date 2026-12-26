"""UC Berkeley public class pages and their displayed Associated Sections HTML."""
from __future__ import annotations

from collections import defaultdict
from datetime import date
import re
from urllib.parse import urljoin

from ..common import check, get, source_record

BASE = "https://classes.berkeley.edu/"
DAYS = dict(zip(("Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"), "MTWRFSU", strict=True))
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
NUMERIC = ("open", "enrolled", "limit", "waitlisted", "waitlist_limit")


def html(url):
    from bs4 import BeautifulSoup
    check(re.fullmatch(re.escape(BASE) + r"(?:content/[a-zA-Z0-9-]+|sections/associated/\d+)", url),
          "Expected public course or Associated Sections link")
    raw = get(url)
    return raw, BeautifulSoup(raw, "html.parser")


def clean(tag):
    return " ".join(tag.get_text(" ").split()) if tag is not None else ""


def clock(value):
    mt = re.fullmatch(r"(\d+):(\d\d) (am|pm)", value.lower())
    check(mt and 1 <= int(mt[1]) <= 12 and int(mt[2]) < 60, "Unrecognized clock")
    return 60 * (int(mt[1]) % 12 + (12 if mt[3] == "pm" else 0)) + int(mt[2])


def calendar_date(s):
    month, day, year = s.replace(",", "").split()
    check(month in MONTHS, "Date")
    return date(int(year), MONTHS.index(month)+1, int(day)).isoformat()


def meeting(days, period, place, dates=""):
    item = {"days": None, "start": None, "end": None, "room": place or None, "first": None, "last": None}
    if dates and dates not in ("To Be Announced", "TBA"):
        a, b = dates.split(" - ")
        item["first"], item["last"] = calendar_date(a), calendar_date(b)
        check(item["first"] <= item["last"], "Reversed date range")
    if days and days not in ("To Be Announced", "TBA", "TBD"):
        parts = re.split(r"[, ]+", days)
        check(set(parts) <= set(DAYS), "Unrecognized day names")
        item["days"] = "".join(DAYS[x] for x in parts)
    if period and period not in ("To Be Announced", "TBA", "TBD"):
        a, b = re.split(" *- *", period)
        item["start"], item["end"] = clock(a), clock(b)
    return item


def number(text, label):
    found = re.search(r"\b" + re.escape(label) + r"\s*(-?[\d,]+)\b", text)
    check(found, "Missing " + label)
    return int(found[1].replace(",", ""))


def main_page(url):
    """One parent or independently checked child class. Never collect instructor names."""
    raw, h = html(url)
    label = clean(h.title).split(" | ")[0]
    match = re.fullmatch(r"(20\d\d) (Spring|Fall|Summer) (.+) (\w+) ([A-Z]+) (\w+)", label)
    check(match and match[4] == match[6], "Course title " + label)
    year, period, code, section, kind, _ = match.groups()
    info = " ".join(clean(t) for t in h.select(".sf--section-number, .sf--extras"))
    detail = re.search(r"Class #:\s*(\d+)", info)
    mode = re.search(r"Instruction Mode:\s*(.*)$", info)
    units = re.search(r"Units:\s*(\d+(?:\.\d+)?)(?= Instruction Mode:|$)", info)
    check(detail and mode, "Class ID or mode")
    enrollment = clean(h.select_one(".current-enrollment"))
    counts = [number(enrollment, key) for key in ("Total Open Seats:", "Enrolled:", "Capacity:", "Waitlisted:", "Waitlist Max:")]
    reserve = number(enrollment, "Open Reserved Seats:") if "Open Reserved Seats:" in enrollment else None
    times = []
    for section_row in h.select(".sf--meeting-details"):
        times.append(meeting(*(clean(section_row.select_one(".sf--" + name))
                               for name in ["meeting-days", "meeting-time", "location", "meeting-dates"])))
    node = h.select_one('#section-associated-sections [data-element="associated_sections"]')
    # This is the public HTML fragment the site's own Associated Sections panel displays.
    fragment = None
    if node is not None:
        sid = node["data-section-id"]
        check(sid.isdigit(), "Associated sections source")
        fragment = BASE + "sections/associated/" + sid
    row = {"term": period + " " + year, "course": code, "section": section, "kind": kind,
           "class_number": detail[1], "mode": mode[1], "meetings": times, "url": url,
           "units": None if not units else float(units[1]),
           "consent_required": "Consent of department required" in enrollment,
           "open_reserved": reserve, "associated_url": fragment, **dict(zip(NUMERIC, counts, strict=True))}
    return row, raw, h


def associated(parent):
    """Child meetings carry no dates unless separately verified on the child's own page."""
    url = parent["associated_url"]
    raw, h = html(url)
    blocks = h.select("div.detail-class-associated-sections-flex")
    check(blocks, "Empty Associated Sections panel")
    rows = []
    for block in blocks:
        header = block.select_one("h4.section-header a[href]")
        check(header, "Class section label")
        title = clean(header)
        section = title.rsplit(" ", 1)[-1]
        meta = clean(block)
        m = re.search(re.escape(title) + " " + re.escape(section) + r" ([A-Z]+) Class #: (\d+)", meta)
        check(m, "Section kind and class number")
        child = urljoin(url, header["href"])
        check(child.startswith(BASE + "content/"), "Child address")
        columns = defaultdict(list)
        for el in block.select(".detail-label"):
            column = clean(el)
            value = clean(el.parent)
            check(value.startswith(column), column)
            columns[column].append(value.removeprefix(column).strip())
        times = []
        size = max(len(columns[k]) for k in ("Days:", "Time:", "Place:"))
        for name in ("Days:", "Time:", "Place:"):
            if not columns[name]:
                columns[name].extend([""]*size)
            check(len(columns[name]) == size, "Mismatched child times")
        for i in range(size):
            times.append(meeting(*(columns[k][i] for k in ("Days:", "Time:", "Place:"))))
        counts = [number(meta, key) for key in ("Open Seats:", "Enrolled:", "Enrollment Limit:", "Waitlisted:", "Waitlist limit:")]
        rows.append({"term": parent["term"], "course": title.rsplit(" ", 1)[0], "section": section, "kind": m[1],
                     "class_number": m[2], "mode": clean(block.select_one(".detail-instruction-mode span")),
                     "meetings": times, "url": child, **dict(zip(NUMERIC, counts, strict=True))})
    rows.sort(key=lambda r: r["class_number"])
    check(len(rows) == len({r["class_number"] for r in rows}), "Duplicate child class number")
    return rows, source_record(url, raw, rows)


def validate_row(row):
    check(re.fullmatch(r"\d+", row["class_number"]), "Class number")
    check(all(type(row[k]) is int and (k == "open" or row[k] >= 0) for k in NUMERIC), "Class counts")
    for m in row["meetings"]:
        if m["days"] is not None:
            check(m["days"] and set(m["days"]) <= set("MTWRFSU"), "Weekdays")
        check((m["start"] is None and m["end"] is None) or
              (type(m["start"]) is int and type(m["end"]) is int and 0 <= m["start"] <= m["end"] < 1440),
              "Clock range")
        check((m["first"] is None and m["last"] is None) or
              (m["first"] and m["last"] and date.fromisoformat(m["first"]) <= date.fromisoformat(m["last"])),
              "Date range")


def margins(parent, rows):
    delta = {}
    for row in [parent, *rows]:
        validate_row(row)
        gap = row["open"] - (row["limit"] - row["enrolled"])
        if gap:
            delta[row["class_number"]] = gap
    return {"children": len(rows), "child_totals": {c: sum(r[c] for r in rows) for c in NUMERIC},
            "child_sum_minus_parent": {c: sum(r[c] for r in rows) - parent[c] for c in NUMERIC},
            "open_minus_limit_less_enrolled": delta,
            "above_reported_limit": [r["class_number"] for r in [parent, *rows] if r["enrolled"] > r["limit"]],
            "negative_open_count": sum(r["open"] < 0 for r in [parent, *rows])}


def crosscheck(public, linked):
    for field in ["course", "term", "class_number", "kind", "section", "mode", *NUMERIC]:
        check(public[field] == linked[field], "Class page and panel disagree on " + field)
    check(len(public["meetings"]) == len(linked["meetings"]), "Clock block count")
    for a, b in zip(public["meetings"], linked["meetings"], strict=True):
        check(all(a[k] == b[k] for k in ("days", "start", "end", "room")), "Class clock or room")
