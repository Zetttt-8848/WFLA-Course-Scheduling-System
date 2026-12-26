"""Fall 2026 UC Berkeley Math offering and historical registration cross-checks.

Read-only, non-personal projection. No contact with Class Search, no seat holds.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime
from hashlib import sha256
import json
from itertools import combinations
from pathlib import Path
import re

from . import berkeley, berkeley_space, load_profiles, teaching_dates

CHECKED = "2026-12-26"
SOURCE = "https://math.berkeley.edu/courses/course-offerings/fall-2026"
BANDS = "https://graduate.catalog.berkeley.edu/policies/units-courses"
EVANS = "https://math.berkeley.edu/resources/rooms"
ENROLL = "https://math.berkeley.edu/courses/enrollment"
FILE = Path(__file__).with_name("berkeley-math.json")
_LABEL = re.compile(r"([CH]?\d{1,3}[A-Z]{0,2}) (\d{2,3}) (LAB|LEC|GRP|SEM)")
_TIME = re.compile(r"(MoWeFr|TuTh|Tu|Th|We) (\d\d:\d\d[AP]M) - (\d\d:\d\d[AP]M)")
_DAYS = {"MoWeFr":"MWF","TuTh":"TR","Tu":"T","Th":"R","We":"W"}
# Same five columns on a single official room features table.
_EVANS = {
    "Evans 732":(27,28,"whiteboard","HDMI/VGA"),
    "Evans 736":(30,31,"chalkboard","VGA"),
    "Evans 740":(40,40,"chalkboard","VGA"),
    "Evans 891":(24,24,"chalkboard","VGA"),
    "Evans 939":(38,38,"chalkboard","HDMI/VGA"),
}
DISCUSSION = frozenset("3 10A 10B 16A 16B 51 52 53 54 55 56 110 113".split())
CORE = frozenset("104 110 113 128A 185".split())


def normalize(row):
    label, times, room, ccn, link = row
    code = _LABEL.fullmatch(label)
    meeting = _TIME.fullmatch(times)
    if not code or not meeting or not re.fullmatch(r"\d{5}",ccn):
        raise ValueError("Unexpected Math schedule code")
    if not re.fullmatch(r"[A-Za-z ]+ [A-Z]?\d{1,4}",room):
        raise ValueError("Review room label")
    token, section, kind = code.groups()
    expected = "https://classes.berkeley.edu/content/2026-fall-math-" + "-".join(
        (token.lower(),section,kind.lower(),section))
    if link != expected:
        raise ValueError("Check department class link")
    days, start, end = meeting.groups()
    a,b = (datetime.strptime(t,"%I:%M%p").strftime("%H:%M") for t in (start,end))
    if a >= b:
        raise ValueError("Check time ordering")
    return dict(ccn=ccn,course="MATH "+token,section=section,component=kind,
                days=_DAYS[days], start=a, end=b, room=room, link=link)


def extract(html):
    """Optional exact reconstruction from a local, authorized department HTML file."""
    from bs4 import BeautifulSoup
    doc = BeautifulSoup(html,"html.parser")
    tables = doc.select("table")
    def clean(cell):
        return " ".join(cell.get_text(" ",strip=True).split())
    if len(tables)!=1 or not doc.title or "Fall 2026" not in clean(doc.title):
        raise ValueError("Verify term and table")
    if [clean(th) for th in tables[0].select("thead th")] != [
            "Course","Course Title","Days/Time","Location","Instructor","Course Control Number"]:
        raise ValueError("Check columns")
    rows = []
    for tr in tables[0].select("tbody tr"):
        cells = tr.select("td")
        if len(cells)!=6 or cells[0].a is None:
            raise ValueError("Missing link or field")
        rows.append(normalize([clean(cells[i]) for i in (0,2,3,5)]+[cells[0].a.get("href")]))
    if not rows or len({r["ccn"] for r in rows})!=len(rows):
        raise ValueError("Review CCN coverage")
    return rows


def _load():
    data = json.loads(FILE.read_text("utf8"))
    if data["source"] != SOURCE or len(data["offerings"]) != len({r["ccn"] for r in data["offerings"]}):
        raise ValueError("Review source or duplicate CCN")
    return data


def compare_html(path):
    html = Path(path).read_bytes()
    rows = extract(html)
    current = _load()
    return dict(raw_bytes_equal=sha256(html).hexdigest()==current["sha256"],
                projected_rows_equal=rows==current["offerings"], rows=len(rows))


def rooms():
    """Do not use chairs as capacity. Leave mixed and unverified bounds open."""
    old = {r["room"]:r for r in berkeley_space.rooms()}
    inventory = {}
    for r in berkeley.inventory():
        if r["room"]:
            inventory.setdefault(r["room"],[]).append(r)
    for name in sorted({r["room"] for r in _load()["offerings"]}):
        if name in old:
            yield dict(old[name],source_type="prior_berkeley_space")
            continue
        details = inventory.get(name,[])
        extra = {}
        issues = []
        cap = None
        source = "unmatched"
        if name in _EVANS:
            cap, chairs, board, connectors = _EVANS[name]
            extra = dict(capacity=cap,chair_count=chairs,board=board,video=connectors,
                         projector=True,speakers=False,source=EVANS,permission_known=None)
            source = "evans"
        elif len(details)==1:
            source = "odac_additional"
            if details[0]["standard_above_maximum"]:
                issues.append("odac_standard_exceeds_maximum")
            else:
                cap = details[0]["maximum"]
        elif details:
            issues.append("ambiguous_room")
        yield dict(room=name, prior=details, supplement=extra, source_type=source, checked=CHECKED,
                   nominal_ceiling=cap, issues=issues, authorized_capacity=None, at_time_available=None)


def indexed():
    """The five-month-old Class Search index supplies only selected historical limits."""
    data = _load()
    seen = set()
    for item in data["historical"]:
        if item["ccn"] in seen:
            raise ValueError("Duplicate case CCN")
        seen.add(item["ccn"])
        row, = [r for r in data["offerings"] if r["ccn"]==item["ccn"]]
        if not all(item[k]==v for k,v in row.items() if k!="link") or row["component"]!="LEC":
            raise ValueError("Historical clock, key or location differs")
        yield dict(item, first="2026-08-26", last="2026-12-11", status="historical_search_index",
                   checked=CHECKED, reported_age_months_approx=5, actual_enrollment=None,
                   reserved_quota=None, seat_available=None)


def sections():
    data = _load()
    now = {r["ccn"]:r for r in indexed()}
    spaces = {r["room"]:r for r in rooms()}
    calendar = load_profiles()["berkeley.edu"]
    bands = berkeley.policy()["catalog_number_bands"]
    for number, row in enumerate(data["offerings"],1):
        token = row["course"].split()[1]
        digits = int(re.fullmatch(r"[CH]?(\d+)[A-Z]*",token)[1])
        band = next(v for lo,hi,v in bands if lo<=digits<=hi)
        item = now.get(row["ccn"])
        room = spaces[row["room"]]
        yield dict(row, school_id="berkeley.edu",term="2026-fall",source=data["source"],row=number,
                   retrieved=data["retrieved"],band=band,band_source=BANDS,honors=token.startswith("H"),
                   crosslist_prefix=token.startswith("C"), indexed=item, nominal_ceiling=room["nominal_ceiling"],
                   room_issues=room["issues"], registration_rule=ENROLL,
                   needs_matching_discussion=True if token in DISCUSSION else None,
                   phase_one_policy="core_reserves" if token in CORE else
                   "other_upper_review" if band=="upper" else None,
                   first=item["first"] if item else None,last=item["last"] if item else None,
                   regular_dates=teaching_dates(calendar,row["days"]) if item else None,
                   historical_limit=item["section_max"] if item else None,
                   live_limit=None, seat_available=None, eligibility_verified=None, linked_ccns=None)


def concurrent():
    """Compare new Math room-times against one another and the 775-CCN EECS snapshot."""
    math_rows = list(sections())
    others = [m for m in berkeley.meetings() if m["state"]=="timed" and m["room"]]
    for a,b in combinations(math_rows+others,2):
        if not a["course"].startswith("MATH "):
            break
        if a["room"] != b["room"]:
            continue
        days = "".join(d for d in a["days"] if d in b["days"])
        start,end = max(a["start"],b["start"]),min(a["end"],b["end"])
        if not days or start>=end:
            continue
        yield dict(ccns=(a["ccn"],b["ccn"]),courses=(a["course"],b["course"]),room=a["room"],
                   days=days,start=start,end=end,verified_joint_use=None,actual_conflict=None)


def summary():
    rows = list(sections())
    older = list(indexed())
    spaces = list(rooms())
    occupancy = list(concurrent())
    return dict(checked=CHECKED, source=SOURCE, distinct_ccns=len(rows), rooms=len(spaces),
                courses=len({r["course"] for r in rows}), by_band=dict(Counter(r["band"] for r in rows)),
                components=dict(Counter(r["component"] for r in rows)), matched_indexed_limits=len(older),
                historical_lecture_limits_sum=sum(i["section_max"] for i in older),
                rooms_with_nominal_ceiling=sum(r["nominal_ceiling"] is not None for r in spaces),
                ccns_with_nominal_ceiling=sum(r["nominal_ceiling"] is not None for r in rows),
                historical_dated_projection=sum(len(r["regular_dates"] or ()) for r in rows),
                need_discussion=sum(r["needs_matching_discussion"] is True for r in rows),
                simultaneous_room_pairs=len(occupancy), actual_booking_packages=None)


def progress_rows():
    yield dict(school_id="berkeley.edu",term="2026-fall",scenario_id="math_department_offerings",
               run_id="berkeley-math-v1-20261226",evidence_type="real_partial",status="reference_only",
               artifact_path="university/policies/BERKELEY_MATH.md",
               blocker="discussion_links_and_current_seat_limits_missing", coverage=summary())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html",type=Path)
    args = parser.parse_args()
    result = summary()
    if args.html:
        result["comparison"] = compare_html(args.html)
    print(json.dumps(result,indent=2))
