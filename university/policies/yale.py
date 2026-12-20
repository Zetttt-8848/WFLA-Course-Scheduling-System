"""Yale College public catalog audit. No inferred section IDs, seats, dates or room assignments."""
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import re

from . import _days, _clock
from .yale_source import BASE

CODE = re.compile(r"([A-Z&]{2,8} \d+L?)(a or b|a|b)?")
PERIOD = re.compile(r"((?:[MTWF]|Th)+) (\d{1,2}(?::\d\d)?[ap]m)-(\d{1,2}(?::\d\d)?[ap]m)")


def rules():
    return json.loads(Path(__file__).with_name("yale-rules.json").read_text("utf8"))


def metadata():
    data = json.loads(Path(__file__).with_name("yale-fall.json").read_text("utf8"))
    if data["source"] != BASE or data["term"] != "2026-fall":
        raise ValueError("Check edition")
    return data


def _time(token):
    return datetime.strptime(token, "%I:%M%p" if ":" in token else "%I%p").strftime("%H:%M")


def clocks(raw):
    if not raw or raw == "HTBA":
        return []
    result = []
    for part in raw.split(", "):
        m = PERIOD.fullmatch(part)
        if not m:
            raise ValueError("Check multi-block Yale clock")
        days = _days(m[1].replace("Th", "R"))
        start, end = _time(m[2]), _time(m[3])
        _clock(start, end)
        result.append(dict(days=days, start=start, end=end))
    return result


def grouped():
    """Use whole alias sets as keys. Reject mismatched times or competing alias groups."""
    data = metadata()
    lookup, groups = {}, {}
    for slug, page in data["pages"].items():
        for n, heading, timing in page["rows"]:
            parts = [CODE.fullmatch(code).groups() for code in heading.lstrip("* ").split(" / ")]
            codes = tuple(sorted(code for code, suffix in parts))
            label = parts[0][1]
            if label not in ("a", "a or b") or any(s and s != label for _, s in parts):
                raise ValueError("Inspect mixed term handoff")
            if len(set(codes)) != len(codes) or any(lookup.setdefault(c, codes) != codes for c in codes):
                raise ValueError("Review an ambiguous cross-list")
            seen = groups.setdefault(codes, {
                "school_id": "yale.edu", "term": data["term"], "retrieved": data["retrieved"],
                "codes": list(codes), "suffix": label, "raw_clock": timing, "listings": [],
                "section": None, "section_max": None, "seat_available": None, "first": None,
                "last": None, "eligibility_verified": None, "room": None,
                "clock_basis": "single_term_catalog" if label == "a" else "both_terms_unsplit",
                "intervals": clocks(timing) if label == "a" else [],
                "multiple_subjects": len({c.split()[0] for c in codes}) > 1,
                "lab_codes": [c for c in codes if c.endswith("L")],
            })
            if (seen["suffix"], seen["raw_clock"]) != (label, timing):
                raise ValueError("Cross-listed timing disagrees")
            seen["listings"].append(dict(course=parts[0][0], source=BASE + slug + "/",
                                         ordinal=n, heading=heading))
    return [groups[k] for k in sorted(groups)]


def meetings():
    """Clock facts for explicitly fall-only catalog groups, including multi-meeting courses."""
    for row in grouped():
        periods = row.pop("intervals")
        for n, period in enumerate(periods, start=1):
            yield dict(row, **period, index=n, total=len(periods))


def review(course, *, qualifications=None, year=None):
    """Manually reviewed subset. A clear report is not permission to enroll."""
    if isinstance(qualifications, str) or (year is not None and (
            type(year) is not int or year not in (1, 2, 3, 4))):
        raise ValueError("Check anonymous attributes")
    group = next((r for r in grouped() if course in r["codes"]), None)
    clauses = rules()["courses"]
    if not group or len(set(group["codes"]).intersection(clauses)) != 1:
        raise KeyError(course)
    code = next(c for c in group["codes"] if c in clauses)
    entry = next(item for item in group["listings"] if item["course"] == code)
    cond = clauses[code]
    flags = []
    if "years" in cond and year not in cond["years"]:
        flags.append("check_year" if year is None else "outside_year")
    if "manual_grouping" in cond:
        flags.append("resolve_prerequisite_grouping")
    elif qualifications is None:
        flags.append("confirm_history_and_approvals")
    else:
        held = set(qualifications)
        if held.intersection(cond.get("after_exclusion", [])):
            flags.append("after_exclusion")
        if not set(cond.get("all", [])).issubset(held):
            flags.append("missing_supervision_or_approval")
        if any(not held.intersection(grp) for grp in cond.get("one_of_each", [])):
            flags.append("missing_prerequisite_or_approval")
        if "options" in cond and not any(set(opt).issubset(held) for opt in cond["options"]):
            flags.append("missing_prerequisite_or_approval")
    return dict(codes=group["codes"], conditions=cond, checks=flags, source=entry,
                eligibility_verified=None, seat_available=None)


def summarize():
    pages = metadata()["pages"]
    groups = grouped()
    skipped = Counter()
    for page in pages.values():
        skipped.update(page["excluded"])
    included = sum(len(v["rows"]) for v in pages.values())
    return dict(subject_links=len(pages), source_blocks=sum(skipped.values()) + included,
                pages_no_blocks=sum(not p["rows"] and not p["excluded"] for p in pages.values()),
                excluded=dict(skipped), included_listings=included, groups=len(groups),
                multi_subject_groups=sum(r["multiple_subjects"] for r in groups),
                fall_only=sum(r["suffix"] == "a" for r in groups),
                both_terms=sum(r["suffix"] == "a or b" for r in groups),
                ambiguous_clocks=sum(r["suffix"] != "a" and r["raw_clock"] != "HTBA" for r in groups),
                fall_timed_groups=sum(bool(r["intervals"]) for r in groups),
                fall_timed_intervals=sum(len(r["intervals"]) for r in groups),
                timed_with_lab_code=sum(bool(r["intervals"] and r["lab_codes"]) for r in groups),
                reviewed_conditions=len(rules()["courses"]), verified_section_count=None)


def progress_rows():
    yield dict(school_id="yale.edu", term="2026-fall", scenario_id="yale_college_catalog",
               run_id="ycps-v1-20261220", evidence_type="real_partial", status="reference_only",
               blocker="catalog_only_no_section_numbers_or_live_seats",
               artifact_path="university/policies/YALE.md", coverage=summarize())


if __name__ == "__main__":
    print(json.dumps(list(progress_rows()), indent=2))
