"""Evidence overlay for the nine Fall 2026 anchors missing a level basis in the campus edition."""
import argparse
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from . import _clock, _days, evidence_union as union

PATH = Path(__file__).with_name("level-audit.json")
COUNTED = {"ug", "ug_guidance"}


@lru_cache(maxsize=1)
def _data():
    data = json.loads(PATH.read_text("utf8"))
    if data["base"] != "campus":
        raise ValueError("Check base inventory")
    for school, case in data["cases"].items():
        for url, edition, locator in case["references"].values():
            name = urlsplit(url)
            if (name.scheme != "https" or not name.hostname or not name.hostname.endswith("."+school)
                    or not edition or not locator):
                raise ValueError("Check institutional reference")
        for rule in case["rules"]:
            if ("codes" in rule) == ("band" in rule) or rule["ref"] not in case["references"]:
                raise ValueError("Review code list or school rule")
    return data


def classify(school, course):
    """Use a school's explicit course list or scoped guide. Never decide a student's eligibility."""
    case = _data()["cases"][school]
    parts = re.fullmatch(r"([A-Za-z0-9/& ()_-]+) (\d{1,4})[A-Za-z]*", course)
    for rule in case["rules"]:
        if "codes" in rule:
            if course not in rule["codes"]:
                continue
        elif (not parts or ("subject" in rule and rule["subject"] != parts[1])
              or not rule["band"][0] <= int(parts[2]) <= rule["band"][1]):
            continue
        url, edition, locator = case["references"][rule["ref"]]
        extra = case["references"][rule["corroboration"]][0] if "corroboration" in rule else None
        return dict(level=rule["level"], level_basis=rule["basis"], level_source=url,
                    level_edition=edition, level_locator=locator, additional_source=extra)
    return dict(level="unmatched", level_basis=None, level_source=None, level_edition=None,
                level_locator=None, additional_source=None)


def _extract(school):
    from . import boston, components, course_cases, michigan, offerings, replay, rice_data, term_tables
    if school == "bu.edu":
        return (r for r in boston.meetings() if r["role"] != "exam_window")
    if school == "caltech.edu":
        return (r for r in offerings.meetings(school) if r["clock_status"] == "fixed")
    if school in {"princeton.edu", "stanford.edu"}:
        return components.meetings(school)
    if school == "rice.edu":
        return (r for r in rice_data.meetings() if r["clock_status"] == "fixed")
    if school == "umich.edu":
        return michigan.meetings("2026-08-18")
    if school == "unc.edu":
        return term_tables.meetings(school)
    if school == "virginia.edu":
        return course_cases.meetings(school)
    if school == "wfu.edu":
        return (r for r in replay.check_snapshot()[1] if r["school_id"] == school)
    raise ValueError("Unknown school")


def meetings(school=None):
    """One row per displayed interval in the relevant original anchor, no new offerings."""
    cases = _data()["cases"]
    for sid in ([school] if school else cases):
        case = cases[sid]
        for i, r in enumerate(_extract(sid), 1):
            if not all(r[k] for k in ("days", "start", "end")):
                continue
            if r["school_id"] != sid or r.get("term", "2026-fall") != "2026-fall":
                raise ValueError("Mismatched institution or edition")
            _days(r["days"])
            _clock(r["start"], r["end"])
            level = classify(sid, r["course"])
            # An official syllabus plan is the only observed date range in these nine anchors.
            dated = bool(sid == "bu.edu" and r["first"] and r["last"] and r["date_basis"] == "syllabus")
            key = r.get("ref") or r.get("class_id") or r.get("number")
            yield dict(school_id=sid, dataset=case["dataset"], term="2026-fall",
                       extract_index=i, course=r["course"], section=r.get("section"), source_key=key,
                       days=r["days"], start=r["start"], end=r["end"], timezone=r.get("timezone"),
                       first=r["first"] if dated else None, last=r["last"] if dated else None,
                       source=r.get("source") or r["url"], level_checked=_data()["version"],
                       **level, ug_evidence=level["level"] in COUNTED,
                       individual_permission=None, enrollment_capacity=None)


def records(school=None):
    """Report the original denominator and every disjoint evidence category."""
    original = union.load("campus")
    missing = {r["school_id"]: r for r in union.select(original, role="anchor") if r["ug_timed"] is None}
    if missing.keys() != _data()["cases"].keys():
        raise ValueError("Inspect changes to campus anchors")
    for sid in ([school] if school else missing):
        src, case = missing[sid], _data()["cases"][sid]
        rows = list(meetings(sid))
        if src["dataset"] != case["dataset"] or src["timed"] != len(rows):
            raise ValueError("Changed anchor denominator")
        primary = [r for r in rows if r["ug_evidence"]]
        direct = [r for r in primary if r["level"] == "ug"]
        dated = sum(bool(r["first"] and r["last"]) for r in rows)
        if dated != src["dated"]:
            raise ValueError("Review anchor dates")
        yield dict(school_id=sid, term="2026-fall", dataset=src["dataset"], timed=len(rows),
                   dated=dated, courses=len({r["course"] for r in rows}), levels=dict(Counter(
                       r["level"] for r in rows)), ug_timed=len(primary),
                   ug_dated=sum(bool(r["first"] and r["last"]) for r in primary),
                   direct_timed=len(direct), direct_dated=sum(bool(r["first"] and r["last"]) for r in direct),
                   ug_courses=len({r["course"] for r in primary}),
                   ug_basis=dict(Counter(r["level_basis"] for r in primary)),
                   sources=sorted({r["level_source"] for r in primary}), note=case["note"],
                   enrollment_capacity=None, individual_permission=None)


def enriched(*, include_guidance=False):
    """A fresh, optional in-memory union view. Never overwrite the original evidence index."""
    data = union.load("campus")
    by_dataset = {r["dataset"]: r for r in records()}
    for school in data["schools"]:
        for row in school["datasets"]:
            if row["dataset"] not in by_dataset:
                continue
            info = by_dataset[row["dataset"]]
            if row["coverage_role"] != "anchor" or row["ug_timed"] is not None:
                raise ValueError("Wrong overlay target")
            note = "本科层次补证 · " + info["note"]
            row.update(level_reference=info["sources"], level_breakdown=info["levels"],
                       method_note=note, limitations=row["limitations"]+" "+note)
            scope = "ug" if include_guidance else "direct"
            row.update(ug_timed=info[scope+"_timed"], ug_dated=info[scope+"_dated"])
    data.update(level_overlay="guided" if include_guidance else "direct", level_version=_data()["version"])
    return data


def progress_rows():
    for r in records():
        yield dict(school_id=r["school_id"], term=r["term"], scenario_id="undergraduate_level_review",
                   run_id="level-"+r["dataset"]+"-v1-20261220", status="reference_only",
                   evidence_type="real_partial", blocker="catalog_or_guidance_only_not_individual_permission",
                   artifact_path="university/policies/LEVEL_AUDIT.md", coverage=r)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--school", choices=tuple(_data()["cases"]))
    cli.add_argument("--rows", action="store_true")
    cli.add_argument("--summary", action="store_true")
    args = cli.parse_args()
    if args.summary:
        print(json.dumps({k: union.summary(v)["anchors_with_ug_time"] for k, v in (
            ("original", union.load("campus")), ("direct", enriched(include_guidance=False)),
            ("with_guidance", enriched(include_guidance=True)))}, indent=2))
    else:
        print(json.dumps(list((meetings if args.rows else records)(args.school)), indent=2))
