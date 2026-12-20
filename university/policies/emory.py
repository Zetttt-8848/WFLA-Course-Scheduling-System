"""Emory NBB fall program table and annotated equivalents. No room or enrollment assumptions."""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path

from . import _clock, _days
from .emory_source import SOURCE

DATA = Path(__file__).with_name("emory-fall.json")
CORE = "https://nbb.emory.edu/academics/core-courses.html"
MAJOR = "https://nbb.emory.edu/academics/nbb-major-requirements.html"
# Each group explicitly has 'same as' annotations. Keep spelling discrepancies for review.
SAME_AS = (("NBB 317-1", "PSYC 327-1", "ANT 317-1"), ("NBB 318-1", "WGS 318-1"),
           ("BIOL 320-1", "PSYC 320-1"), ("PSYC 309-1", "LING 309-1"))
CHECK_SPELLING = (("NBB 370-2", "BIOL 385-1"), ("NBB 370-3", "PSYC 324-1"))
OTHER_LABELS = {"NBB 201": "ANT 200", "NBB 301": "BIOL 360", "NBB 302": "PSYC 353",
                "ANT 339": "HLTH 310-1"}
CORE_FACTS = {
    "NBB 201": dict(recommended_year=2, fall_only=True, corequisite=["BIOL 141"]),
    "NBB 301": dict(recommended_year=3, fall_only=False, required=["BIOL 141", "BIOL 142"],
                    required_chemistry_terms=2, suggested_prior_or_concurrent=["intro_physics"]),
    "NBB 302": dict(recommended_year=3, fall_only=False, suggested_any=["NBB 301", "PSYC 110"]),
    "NBB 401W": dict(recommended_year=4, fall_only=True, required=["NBB 201", "NBB 301", "NBB 302"],
                     exception="instructor_permission", program_alternative="NBB 402W")}


def metadata():
    data = json.loads(DATA.read_text("utf8"))
    if (data["school_id"], data["term"], data["source"]) != ("emory.edu", "2026-fall", SOURCE):
        raise ValueError("Check Emory edition")
    return data


def meetings():
    """Deduplicate repeated labels. Retain all cross-list codes, including unresolved ones."""
    data = metadata()
    out = {}
    for r in data["rows"]:
        if r["days"]:
            _days(r["days"])
        if r["start"] or r["end"]:
            _clock(r["start"], r["end"])
        key = r["course"] + "-" + r["section"]
        if key in out:
            if (r["course"] != "NBB 499R" or
                    any(out[key][k] != v for k, v in r.items() if k != "top")):
                raise ValueError("Unexpected repeated section")
            out[key]["row_tops"].append(r["top"])
            continue
        group = next((a for a in SAME_AS + CHECK_SPELLING if key in a), None)
        out[key] = dict(r, section_key=key, row_tops=[r["top"]], school_id=data["school_id"],
                        source=data["source"], retrieved=data["retrieved"], term=data["term"],
                        clock_usable=r["warning"] is None, other_code=OTHER_LABELS.get(r["course"]),
                        alias_candidates=list(group) if group else [],
                        alias_basis=("review_abbreviation" if group in CHECK_SPELLING else
                                     "same_as" if group else None), common_seat_pool=None,
                        section_max=None, seat_available=None, room=None, component=None,
                        first=None, last=None, verified_eligibility=None)
    for group in SAME_AS + CHECK_SPELLING:
        if len({tuple(out[k][a] for a in ("days", "start", "end")) for k in group}) != 1:
            raise ValueError("Review nonmatching alias times")
    yield from out.values()


def core_rules():
    for key, facts in CORE_FACTS.items():
        yield dict(course=key, **facts, year_source=MAJOR, prerequisite_source=CORE,
                   status="general_program_guidance", retrieved=metadata()["retrieved"])


def core_overlaps():
    """Cross-course weekly clashes, without assuming the same learner needs all courses this term."""
    for a, b in combinations([r for r in meetings() if r["course"] in CORE_FACTS and r["clock_usable"]], 2):
        if a["course"] == b["course"]:
            continue
        if set(a["days"]) & set(b["days"]) and a["start"] < b["end"] and b["start"] < a["end"]:
            yield dict(left=a["section_key"], right=b["section_key"], source=SOURCE,
                       simultaneous_enrollment_required=None)


def summarize():
    rows = list(meetings())
    return dict(source_rows=len(metadata()["rows"]), courses=len({r["course"] for r in rows}),
                listed_course_sections=len(rows), usable_intervals=sum(r["clock_usable"] for r in rows),
                warnings=dict(Counter(r["warning"] for r in rows if r["warning"])),
                corroborated_alias_sets=len(SAME_AS), review_alias_sets=len(CHECK_SPELLING),
                core_rows=sum(r["course"] in CORE_FACTS for r in rows),
                core_weekly_clashes=len(list(core_overlaps())),
                verified_teaching_groups=None, verified_enrollment=None)


def progress_rows():
    yield dict(school_id="emory.edu", term="2026-fall", scenario_id="emory_nbb_fall",
               run_id="emory-nbb-v1-20261220", evidence_type="real_partial", status="reference_only",
               blocker="nbb_program_only_no_verified_alias_pool_or_room_or_seat_counts",
               artifact_path="university/policies/EMORY.md", coverage=summarize())


if __name__ == "__main__":
    print(json.dumps(dict(progress=list(progress_rows()), conflicts=list(core_overlaps())), indent=2))
