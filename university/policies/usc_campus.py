"""USC Fall 2026 all-program directory audit. Public display evidence, never live seat offers."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime
import json
from pathlib import Path

from . import usc, usc_levels
from .usc_pack import TERM, INDEX, check_index


EDITION = "campus"
REVIEW = Path(__file__).with_name("usc-campus-review.json")
ATTEMPT = {"timeout", "unverified"}


def _check_event(event, lookup, *, empty):
    known = lookup.get(event["source"])
    if not known or any(event[k] != known[k] for k in known):
        raise ValueError("Unknown programme source")
    allowed = set(known) | {"retrieved"} | ({"notice", "displayed_url"} if empty else {"outcome"})
    if set(event) != allowed:
        raise ValueError("Unexpected fields in review")
    stamp = datetime.fromisoformat(event["retrieved"].replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        raise ValueError("Require an explicit UTC offset")
    if empty:
        if event["notice"] != "No Courses" or event["displayed_url"] != known["source"].replace(
                TERM + "/program", INDEX):
            raise ValueError("Empty requires a matching source and positive No Courses notice")
    elif event["outcome"] not in ATTEMPT:
        raise ValueError("Unsupported failed-attempt type")


def check_review(review, index, present):
    """Missing pages are never treated as empty. A later success can resolve an earlier failure."""
    check_index(index)
    if set(review) != {"edition", "term", "index_retrieved", "empty", "attempts"} or (
            review["edition"], review["term"], review["index_retrieved"]) != (
                EDITION, "2026-fall", index["retrieved"]):
        raise ValueError("Check review edition or inventory date")
    lookup = {r["source"]: r for r in index["programs"]}
    notices, attempts = {}, defaultdict(list)
    for event in review["empty"]:
        _check_event(event, lookup, empty=True)
        link = event["source"]
        if link in notices or link in present:
            raise ValueError("Conflicting positive and negative observations")
        notices[link] = event
    for event in review["attempts"]:
        _check_event(event, lookup, empty=False)
        attempts[event["source"]].append(event)
    if set(present) - set(lookup):
        raise ValueError("Invalid program outside index")
    return notices, attempts


def collect_review(root):
    """Pack only explicitly whitelisted public notices and acquisition outcomes."""
    index = json.loads((root / "index.json").read_text("utf8"))
    check_index(index)
    present = {p["source"] for p in index["programs"] if (
        root / (p["school"] + "_" + p["program"] + ".json")).is_file()}
    path = root / "reviews"
    notices = [json.loads(f.read_text("utf8")) for f in sorted(path.glob("*_*.json"))]
    log = path / "attempts.jsonl"
    failures = [json.loads(line) for line in log.read_text("utf8").splitlines()] if log.exists() else []
    review = dict(edition=EDITION, term="2026-fall", index_retrieved=index["retrieved"],
                  empty=notices, attempts=failures)
    check_review(review, index, present)
    return review


def _status(page, empty, attempts):
    if page is not None:
        if not page["records"] or not any(c["rows"] for c in page["records"]):
            raise ValueError("A page without section evidence requires review")
        return "observed"
    if empty is not None:
        return "no_courses"
    return "attempt_failed" if attempts else "not_reviewed"


def programs():
    """Current outcomes by directory pair, including resolved attempts and positive absence evidence."""
    index, _ = usc._index(EDITION)
    pages = {p["source"]: p for p in usc.pages(EDITION)}
    review = json.loads(REVIEW.read_text("utf8"))
    notices, attempts = check_review(review, index, set(pages))
    for p in index["programs"]:
        url = p["source"]
        page, empty = pages.get(url), notices.get(url)
        failures = attempts.get(url, [])
        status = _status(page, empty, failures)
        data = page or empty
        panels = [c for c in page["records"] if c["rows"]] if page else []
        entries = [r for c in panels for r in c["rows"]]
        codes = [c["course"] for c in panels]
        yield dict(p, school_id="usc.edu", term=review["term"], index=index["source"],
                   index_retrieved=index["retrieved"], outcome=status,
                   retrieved=data["retrieved"] if data else None,
                   displayed_url=data["displayed_url"] if data else None,
                   notice=empty["notice"] if empty else None,
                   logged_attempts=[dict(retrieved=f["retrieved"], outcome=f["outcome"]) for f in failures],
                   course_mix=usc_levels.program_band(codes) if page else None,
                   course_levels=dict(Counter(usc_levels.band(c) for c in codes)) if page else None,
                   level_source=usc_levels.SOURCE, level_retrieved=usc_levels.AS_OF,
                   panels=len(panels) if data else None, listings=len(entries) if data else None,
                   ids=len({row["section"] for row in entries}) if data else None,
                   source_enrollment_verified=None, undergraduate_access_verified=None)


def clock_status(row):
    if row["identity_conflict"]:
        return "conflict"
    if row["fixed"]:
        return "fixed"
    value = row["schedule"]
    if value is None:
        return "unsupported_text"
    if not value:
        return "blank"
    if value == "TBA":
        return "tba"
    if any(r["start"] for r in row["intervals"]):
        return "partial_tba"
    if any(r["days"] for r in row["intervals"]):
        return "day_tba"
    if _standalone_tba(value):
        return "partial_tba"
    return "unparsed"


def _standalone_tba(raw):
    """Keep a complete meeting plus a standalone TBA without assuming a day for it."""
    if not raw or not (raw.endswith(" TBA") or raw.startswith("TBA ")):
        return []
    leading = raw.startswith("TBA ")
    slots = usc.intervals(raw[4:] if leading else raw[:-4])
    if not all(t["start"] and t["end"] and t["days"] for t in slots):
        return []
    unknown = dict(days=None, start=None, end=None)
    return [unknown, *slots] if leading else [*slots, unknown]


def _merge(sid, rows):
    conflict = rows[0]["identity_conflict"]
    if not all(r["section"] == sid and r["identity_conflict"] == conflict for r in rows):
        raise ValueError("Inconsistent registration identity")
    first = rows[0]
    codes = sorted({r["course"] for r in rows})
    labels = sorted({r["also_listed"] for r in rows if r["also_listed"]})
    icon = {r["clearance_icon"] for r in rows}
    status = clock_status(first)
    exact = set(codes)
    provenance = [dict(school=r["school"], program=r["program"], course=r["course"],
                       panel=r["panel"], row=r["row"], also_listed=r["also_listed"],
                       clearance_icon=r["clearance_icon"], source=r["source"], retrieved=r["retrieved"])
                  for r in rows]
    out = dict(
        school_id="usc.edu", term="2026-fall", edition=EDITION, section=sid, listings=len(rows),
        courses=codes, other_labels=labels, unpaired_labels=sorted(set(labels) - exact),
        cross_course=len(codes) > 1, identity_conflict=conflict, provenance=provenance,
        levels={c: usc_levels.band(c) for c in codes}, ug_band=any(usc_levels.undergraduate_band(c) for c in codes),
        level_source=usc_levels.SOURCE, level_retrieved=usc_levels.AS_OF,
        clock_status=status, fixed=status == "fixed",
        clearance_icon=first["clearance_icon"] if len(icon) == 1 else None,
        mixed_clearance_icons=len(icon) > 1,
        room_display=sorted({r["room_display"] for r in rows}), room=None, resource_verified=None,
        session=None, first=None, last=None, seat_available=None, clearance_granted=None,
        common_seat_pool=None, verified_pairs=None, eligibility_verified=None, undergraduate_verified=None)
    for field in ("schedule", "intervals", "section_max", "component", "units", "units_min", "units_max"):
        out[field] = None if conflict else first[field]
    if status == "partial_tba" and not any(t["start"] for t in out["intervals"]):
        out["intervals"] = _standalone_tba(first["schedule"])
    return out


def identities():
    """De-duplicate by term and five-digit section ID. Suppress conflicting times and denominators."""
    groups = defaultdict(list)
    for row in usc.sections(EDITION):
        groups[row["section"]].append(row)
    for sid in sorted(groups):
        yield _merge(sid, groups[sid])


def meetings(*, ug_band=False, fixed_only=True):
    """Rows de-duplicated by section, not by alias. All slots of an ID must travel together.

    Fixed means readable, not weekly attendance. A quiz window can be used only on selected dates.
    """
    for row in identities():
        if (ug_band and not row["ug_band"]) or (fixed_only and not row["fixed"]):
            continue
        slots = row.pop("intervals") or [dict(days=None, start=None, end=None)]
        for i, slot in enumerate(slots, 1):
            yield dict(row, **slot, interval_index=i, intervals_in_section=len(slots))


def alias_checks():
    """Compare an explicitly printed other course with that course's actual listed IDs."""
    groups = list(usc.courses(EDITION))
    by_code = defaultdict(list)
    for c in groups:
        by_code[c["course"]].append(c)
    for c in groups:
        target = c["also_listed"]
        if not target:
            continue
        source = set(c["published_order"])
        matches = by_code[target]
        comparison = set(matches[0]["published_order"]) if len(matches) == 1 else None
        if not matches:
            status = "target_not_listed"
        elif len(matches) > 1:
            status = "multiple_target_panels"
        elif source == comparison:
            status = "same_ids"
        elif source & comparison:
            status = "some_shared_ids"
        else:
            status = "different_ids"
        yield dict(school_id="usc.edu", term="2026-fall", school=c["school"], program=c["program"],
                   course=c["course"], also_listed=target, panel=c["panel"], source=c["source"],
                   retrieved=c["retrieved"], status=status, sections=c["published_order"],
                   shared_sections=sorted(source & comparison) if comparison is not None else None,
                   source_only=sorted(source - comparison) if comparison is not None else None,
                   target_only=sorted(comparison - source) if comparison is not None else None,
                   other_sources=sorted({m["source"] for m in matches}),
                   common_seat_pool=None, separate_capacity_verified=None)

def summarize():
    directory = list(programs())
    ids = list(identities())
    seen = [p for p in directory if p["outcome"] == "observed"]
    fixed = [r for r in ids if r["fixed"]]
    ug = [r for r in ids if r["ug_band"]]
    fixed_ug = [r for r in ug if r["fixed"]]
    if sum(r["listings"] for r in ids) != sum(p["listings"] for p in seen):
        raise ValueError("Manifest and deduplicated identities disagree")
    return dict(
        index_programs=len(directory), school_codes=len({r["school"] for r in directory}),
        outcomes=dict(Counter(p["outcome"] for p in directory)),
        logged_attempts=sum(len(r["logged_attempts"]) for r in directory),
        recovered=sum(bool(r["logged_attempts"]) and r["outcome"] in ("observed", "no_courses") for r in directory),
        course_mix=dict(Counter(p["course_mix"] for p in seen)),
        panels_with_sections=sum(p["panels"] for p in seen), listed_sections=sum(p["listings"] for p in seen),
        unique_section_ids=len(ids), repeated_ids=sum(r["listings"] > 1 for r in ids),
        cross_course_ids=sum(r["cross_course"] for r in ids),
        inconsistent_ids=sum(r["identity_conflict"] for r in ids),
        alias_comparison=dict(Counter(r["status"] for r in alias_checks())),
        readable_denominators=sum(r["section_max"] is not None for r in ids),
        reported_program_totals=sum(1 for _ in usc.program_totals(EDITION)),
        clock_status=dict(Counter(r["clock_status"] for r in ids)),
        timed_ids=len(fixed), intervals=sum(len(r["intervals"]) for r in fixed),
        timed_components=dict(Counter(r["component"] for r in fixed)),
        ug_ids=len(ug), timed_ug_ids=len(fixed_ug), ug_intervals=sum(len(r["intervals"]) for r in fixed_ug),
        timed_ug_components=dict(Counter(r["component"] for r in fixed_ug)),
        ids_showing_clearance_icon=sum(r["clearance_icon"] is True for r in ids),
        mixed_clearance_icons=sum(r["mixed_clearance_icons"] for r in ids),
        sign_in_room_ids=sum(r["room_display"] == ["sign_in"] for r in ids),
        verified_resource_ids=sum(r["resource_verified"] is True for r in ids),
        verified_enrollment=None, verified_bundle_capacity=None)


def progress_rows():
    yield dict(school_id="usc.edu", term="2026-fall", scenario_id="usc_programs_campus",
               run_id="usc-campus-audit-v1-20261220", evidence_type="real_partial",
               status="reference_only", blocker="no_live_enrollment_availability_or_complete_resources",
               artifact_path="university/policies/USC_CAMPUS.md", coverage=summarize())


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--program")
    mode.add_argument("--course")
    mode.add_argument("--section")
    mode.add_argument("--alias")
    mode.add_argument("--review-cache", type=Path)
    cli.add_argument("--output", type=Path)
    args = cli.parse_args()
    if (args.review_cache is None) != (args.output is None):
        cli.error("--review-cache and --output are required together")
    if args.review_cache is not None:
        review = collect_review(args.review_cache)
        with args.output.open("x", encoding="utf8") as out:
            json.dump(review, out, indent=2)
            out.write("\n")
        print(json.dumps({"notices": len(review["empty"]), "attempts": len(review["attempts"])}))
        return
    if args.program:
        selected = [r for r in programs() if r["program"] == args.program]
    elif args.course:
        selected = [r for r in usc.courses(EDITION) if r["course"] == args.course]
    elif args.section:
        selected = [r for r in identities() if r["section"] == args.section]
    elif args.alias:
        selected = [r for r in alias_checks() if args.alias in {r["course"], r["also_listed"]}]
    else:
        selected = list(progress_rows())
    if not selected:
        raise SystemExit("No matching record")
    print(json.dumps(selected, indent=2))


if __name__ == "__main__":
    main()
