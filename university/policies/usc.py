"""USC public registration components. Identity, time and denominators are different evidence."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re

from . import _clock, _days
from .usc_pack import BASE, PILOT, check_index, check_page
from .usc_sessions import sessions

DAYS = dict(zip("Mon Tue Wed Thu Fri Sat Sun".split(), "MTWRFSU"))
PART = re.compile(r"((?:(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun), )+)"
                  r"(?:(\d{1,2}:\d\d)(?: (am|pm))?-(\d{1,2}:\d\d) (am|pm)|TBA)(?: |$)")
TYPES = {"Lecture", "Discussion", "Lab", "Quiz"}
GUIDE = "https://academicprograms.usc.edu/wp-content/uploads/2025/08/AEA-Navigation-Guides-Course-Types.pdf"
LINKS = "https://ask.usc.edu/s/article/000002229"
ROOMS = Path(__file__).with_name("usc-rooms.json")


def rooms(campus=None):
    data = json.loads(ROOMS.read_text("utf8"))
    for r in data["rows"]:
        if campus is None or campus == r["campus"]:
            yield dict(r, school_id="usc.edu", source=data["source"], retrieved=data["retrieved"],
                       edition=data["edition"], service=None, assignable=None)


def _read(record, name):
    if record["file"] != name or not re.fullmatch(r"[A-Za-z0-9_-]+\.json", name):
        raise ValueError("Check USC shard")
    raw = (BASE / name).read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != record["sha256"]:
        raise ValueError("USC snapshot hash mismatch")
    return json.loads(raw)


def _index(edition):
    if not re.fullmatch(r"[a-z0-9-]+", edition):
        raise ValueError("Invalid edition")
    data = json.loads((BASE / f"manifest-{edition}.json").read_text("utf8"))
    if (data["school_id"], data["term"], data["edition"]) != ("usc.edu", "2026-fall", edition):
        raise ValueError("Unexpected term")
    index = _read(data["index"], "index.json")
    check_index(index)
    shards = {p["file"]: p for p in data["programs"]}
    if len(shards) != len(data["programs"]) or set(shards) - {
            p["school"] + "_" + p["program"] + ".json" for p in index["programs"]}:
        raise ValueError("Invalid program mapping")
    return index, shards


def inventory(edition=PILOT):
    index, shards = _index(edition)
    for p in index["programs"]:
        yield dict(p, school_id="usc.edu", term="2026-fall", index=index["source"],
                   retrieved=index["retrieved"], sampled=(p["school"]+"_"+p["program"]+".json") in shards)


def pages(edition=PILOT):
    index, shards = _index(edition)
    for p in index["programs"]:
        key = p["school"] + "_" + p["program"] + ".json"
        if key in shards:
            data = _read(shards[key], key)
            check_page(data, p)
            yield data


def _time(clock, suffix):
    h, m = map(int, clock.split(":"))
    if not 1 <= h <= 12 or m >= 60:
        raise ValueError("Invalid clock")
    return f"{h % 12 + 12 * (suffix == 'pm'):02d}:{m:02d}"


def intervals(schedule):
    """Retain TBA / incomplete components, including day-only TBA. No partial fallback."""
    unknown = [dict(days=None, start=None, end=None)]
    if not schedule or schedule == "TBA":
        return unknown
    pos, out = 0, []
    while pos < len(schedule):
        match = PART.match(schedule, pos)
        if not match:
            return unknown
        names, a, ap, b, bp = match.groups()
        days = _days("".join(DAYS[x] for x in names[:-2].split(", ")))
        start = end = None
        if a:
            start, end = _time(a, ap or bp), _time(b, bp)
            if start >= end:
                return unknown
            _clock(start, end)
        out.append(dict(days=days, start=start, end=end))
        pos = match.end()
    return out or unknown


def _credits(value):
    if not value or not re.fullmatch(r"\d+(?:\.\d+)?(?: - \d+(?:\.\d+)?)?", value):
        return None, None
    values = list(map(float, value.split(" - ")))
    return min(values), max(values)


def sections(edition=PILOT):
    """One row per listing. A section may be listed more than once."""
    rows, groups, identity = [], defaultdict(set), defaultdict(set)
    for p in pages(edition):
        for panel, c in enumerate(p["records"], 1):
            for index, r in enumerate(c["rows"], 1):
                sid = r["section"]
                groups[sid].add(c["course"])
                identity[sid].add(tuple(r[k] for k in ("schedule", "component", "units", "limit")))
                slots = intervals(r["schedule"])
                lo, hi = _credits(r["units"])
                rows.append(dict(school_id="usc.edu", term="2026-fall", school=p["school"],
                                 program=p["program"], course=c["course"], also_listed=c["also_listed"],
                                 section=sid, panel=panel, row=index, units=r["units"], units_min=lo,
                                 units_max=hi, component=r["component"], schedule=r["schedule"],
                                 intervals=slots, fixed=all(v["start"] is not None for v in slots),
                                 section_max=r["limit"], clearance_icon=r["clearance_icon"],
                                 room_display=r["place_display"], source=p["source"], retrieved=p["retrieved"],
                                 room=None, session=None, first=None, last=None, enrollment_group=None,
                                 eligibility_verified=None, undergraduate_verified=None, seat_available=None))
    counts = Counter(r["section"] for r in rows)
    for r in rows:
        sid = r["section"]
        yield dict(r, same_id_courses=sorted(groups[sid]), listings_for_id=counts[sid],
                   identity_conflict=len(identity[sid]) > 1, resource_verified=None)


def meetings(edition=PILOT):
    """Every interval of every listing. Group by the term and section ID before measuring supply."""
    for row in sections(edition):
        values = row.pop("intervals")
        for n, slot in enumerate(values, 1):
            yield dict(row, **slot, interval_index=n, intervals_in_section=len(values))


def identities(edition=PILOT):
    """Report unique public IDs and conflict checks, without choosing an owning course."""
    grouped = defaultdict(list)
    for r in sections(edition):
        grouped[r["section"]].append(r)
    for sid, listed in sorted(grouped.items()):
        first = listed[0]
        conflict = first["identity_conflict"]
        yield dict(section=sid, courses=first["same_id_courses"], listings=len(listed),
                   identity_conflict=conflict, intervals=None if conflict else first["intervals"],
                   section_max=None if conflict else first["section_max"],
                   sources=sorted({r["source"] for r in listed}), common_seat_pool=None)


def _summary(course_rows):
    rows = list(course_rows)
    labels = {r["component"] for r in rows}
    # Official instructions apply to standard components. Composite/further labels need review.
    conventional = labels <= TYPES and "Lecture" in labels
    unique = len({r["section"] for r in rows}) == len(rows) and not any(r["identity_conflict"] for r in rows)
    anchors = [r for r in rows if r["component"] == "Lecture"]
    if not conventional or not unique:
        basis = "review_component_or_identity"
    elif len(labels) == 1:
        basis = "lecture_only"
    elif len(anchors) == 1:
        basis = "one_lecture_candidate"
    else:
        basis = "multiple_lectures_unverified_links"
    pools = {}
    for label in sorted(labels, key=str):
        matching = [r for r in rows if r["component"] == label]
        limits = [r["section_max"] for r in matching]
        pools[label or "unknown"] = dict(
            sections=[r["section"] for r in matching],
            published_sum=sum(limits) if unique and None not in limits else None,
            fixed=sum(r["fixed"] for r in matching))
    totals = [p["published_sum"] for p in pools.values()]
    ceiling = min(totals) if conventional and None not in totals else None
    return dict(basis=basis, component_pools=pools, nominal_component_ceiling=ceiling,
                all_fixed=all(r["fixed"] for r in rows), published_order=[r["section"] for r in rows],
                verified_pairs=None, available_capacity=None, type_source=GUIDE, link_source=LINKS)


def courses(edition=PILOT):
    """Component pools in source order. A bound per listing; never additive across aliases."""
    groups = defaultdict(list)
    for r in sections(edition):
        groups[(r["school"], r["program"], r["panel"])].append(r)
    for (school, program, panel), rows in groups.items():
        r = rows[0]
        yield dict(school=school, program=program, panel=panel, course=r["course"],
                   also_listed=r["also_listed"], source=r["source"], retrieved=r["retrieved"],
                   **_summary(rows))


def program_totals(edition=PILOT):
    """Disclosed only for program pages with 10+ section IDs, registrations and total denominator."""
    for page in pages(edition):
        if page["aggregate"] is not None:
            yield dict(school=page["school"], program=page["program"], source=page["source"],
                       retrieved=page["retrieved"], **page["aggregate"], unique_students=None,
                       cross_program_sum_allowed=False)


def summarize(edition=PILOT):
    rows = list(sections(edition))
    group = list(courses(edition))
    labels = list(identities(edition))
    index = list(inventory(edition))
    fixed = [r for r in rows if r["fixed"]]
    return dict(index_programs=len(index), school_codes=len({p["school"] for p in index}),
                sampled_programs=sum(p["sampled"] for p in index), panels_with_sections=len(group),
                listed_sections=len(rows), timeslots=sum(len(r["intervals"]) for r in fixed),
                timed_listings=len(fixed), unique_section_ids=len(labels),
                timed_ids=sum(bool(r["intervals"] and all(t["start"] for t in r["intervals"])) for r in labels),
                repeated_ids=sum(r["listings"] > 1 for r in labels),
                inconsistent_ids=sum(r["identity_conflict"] for r in labels),
                explicit_alias_panels=sum(bool(c["also_listed"]) for c in group),
                listed_denominators=sum(r["section_max"] is not None for r in rows),
                unique_id_denominators=sum(r["section_max"] is not None for r in labels),
                d_clearance_icons=sum(r["clearance_icon"] for r in rows),
                room_displays=dict(Counter(r["room_display"] for r in rows)),
                component_groups=dict(Counter(c["basis"] for c in group)),
                reported_program_totals=len(list(program_totals(edition))),
                session_codes=len(list(sessions())), nominal_room_counts=dict(Counter(r["campus"] for r in rooms())),
                verified_enrollment=None, verified_bundle_capacity=None)


def progress_rows(edition=PILOT):
    yield dict(school_id="usc.edu", term="2026-fall", scenario_id="usc_programs_" + edition,
               run_id=f"usc-{edition}-v1-20261220", evidence_type="real_partial", status="reference_only",
               blocker="no_verified_section_sessions_or_enrollment_links_or_full_eligibility",
               artifact_path="university/policies/USC.md", coverage=summarize(edition))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--edition", default=PILOT)
    cli.add_argument("--course")
    args = cli.parse_args()
    out = list(progress_rows(args.edition))
    if args.course:
        out = [c for c in courses(args.edition) if c["course"] == args.course]
    print(json.dumps(out, indent=2))
