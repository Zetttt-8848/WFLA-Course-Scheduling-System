"""Ann Arbor CSP versioned sections, registration gates, and final-exam candidates."""
from collections import Counter
import json
from pathlib import Path
import re

from . import _clock, _days
from .michigan_source import CSP, EXAMS

DATA = Path(__file__).with_name("michigan-fall.json")
RULES = Path(__file__).with_name("michigan-rules.json")
EDITIONS = ("2026-04-30", "2026-08-18")
LATEST = EDITIONS[-1]
ECON_PLAN = ("ECON 101", "ECON 102", "ECON 251", "ECON 401", "ECON 402", "ECON 451",
             "ECON 452", "ECON 453", "ECON 454", "MATH 115", "MATH 116", "MATH 215",
             "MATH 217", "STATS 250")


def metadata():
    data = json.loads(DATA.read_text("utf8"))
    if ((data["term"], data["school_id"]) != ("2026-fall", "umich.edu") or
            [(t["updated"], t["source"]) for t in data["tables"]] != list(zip(EDITIONS, CSP)) or
            data["exams"]["source"] != EXAMS):
        raise ValueError("Check Michigan edition")
    return data


def rules():
    return json.loads(RULES.read_text("utf8"))


def sections(edition=LATEST):
    data = metadata()
    table = data["tables"][EDITIONS.index(edition)]
    seen = set()
    for r in table["sections"]:
        if (r["class_id"] in seen or not re.fullmatch(r"\d{5}", r["class_id"]) or
                not re.fullmatch(r"[A-Z]+ \d{3}", r["course"]) or
                not re.fullmatch(r"\d{3}", r["section"]) or not r["intervals"]):
            raise ValueError("Review class id or clock")
        seen.add(r["class_id"])
        for interval in r["intervals"]:
            _days(interval["days"])
            _clock(interval["start"], interval["end"])
        yield dict(r, school_id=data["school_id"], term=data["term"], retrieved=data["retrieved"],
                   source=table["source"], updated=edition, first=None, last=None, room=None,
                   section_max=None, seat_available=None, verified_eligibility=None, linked_class_id=None,
                   reserved_group_ids=None, instructor_id=None, section_credits=None)


def meetings(edition=LATEST):
    """Emit one row per interval. Keep all rows for the same class_id atomically."""
    for r in sections(edition):
        intervals = r.pop("intervals")
        for i, v in enumerate(intervals, 1):
            yield dict(r, **v, interval_index=i, intervals_in_class=len(intervals))


def changes():
    old, new = [dict((r["class_id"], r) for r in metadata()["tables"][k]["sections"])
                for k in (0, 1)]
    return dict(added=sorted(new.keys() - old.keys()), absent=sorted(old.keys() - new.keys()),
                revised=sorted(k for k in old.keys() & new.keys() if old[k] != new[k]),
                unchanged=sum(old[k] == new[k] for k in old.keys() & new.keys()))


def required_links(edition=LATEST):
    """Legend identifies the requirement. Candidate class IDs do not establish an authorized pair."""
    rows = list(sections(edition))
    for row in rows:
        if row["legend"] == "auto_from_linked_discussion":
            candidates = [s["class_id"] for s in rows
                          if s["course"] == row["course"] and s["component"] == "DIS"]
            yield dict(course=row["course"], automatic_class=row["class_id"],
                       register_component="DIS", published_candidates=candidates,
                       linked_class_id=None, source=row["source"], page=row["page"], legend_page=3)


def exam_for(course, *, section=None, first_meeting=None, begins=None, component=None):
    """Return candidates, never evidence of actual administration or an automatic waiver."""
    exams = metadata()["exams"]
    matches = [e for e in exams["special"] if e["course"] == course]
    base = dict(course=course, source=EXAMS, approved_alternates=None, confirmed_exam=None)
    if matches:
        eligible = [e for e in matches if e["section"] in (None, section)]
        if eligible:
            return dict(base, basis="special_schedule", candidates=[e for e in eligible if not e["alternate"]],
                        requires_conflict_permission=[e for e in eligible if e["alternate"]])
        if section is None:
            return dict(base, basis="need_section", candidates=[])
    if course == "BIOPHYS 150":
        return dict(base, basis="confirm_subject_alias", candidates=[])
    slots = [s for s in exams["regular"] if s["day"] == first_meeting and s["begins"] == begins
             and component in ("LEC", "SEM", "REC")]
    return dict(base, basis="regular_template" if slots else "unresolved", candidates=slots)


def pathway_coverage():
    """Measure a given list of course codes. A lab, discussion or exam alone is insufficient."""
    rows = list(sections())
    for course in ECON_PLAN:
        subset = [r for r in rows if r["course"] == course]
        yield dict(course=course, listed_class_ids=[r["class_id"] for r in subset],
                   components=dict(Counter(r["component"] for r in subset)),
                   special_exam_entries=len(exam_for(course)["candidates"]),
                   complete_campus_supply=None, verified_bundles=None)


def waitlist_policy(course, *, elective=None, declared=None, graduating=None,
                    registered_elective_credits=None, before_juniors=None):
    """Anonymous Economics waitlist checks. No seat, eligibility, or actual quota inference."""
    if (declared not in (None, "major", "minor", "neither") or
            any(x is not None and type(x) is not bool for x in (elective, graduating, before_juniors)) or
            (registered_elective_credits is not None and
             (type(registered_elective_credits) is not int or registered_elective_credits < 0))):
        raise ValueError("Check anonymous priority attributes")
    key = re.fullmatch(r"ECON ([1-4]\d{2})", course)
    if not key:
        raise ValueError("Only ECON 100–499")
    sources = rules()["sources"]
    base = dict(course=course, waitlist_open=None, seat_available=None,
                source=sources["economics_waitlist"], urgent_priority=None)
    if int(key[1]) < 400 or key[1] in ("401", "402", "451", "452"):
        if key[1] in ("101", "102"):
            base.update(verify_all_lectures_full=True, confirm_override_rules=True,
                        faq=sources["economics_faq"])
        return dict(base, order="fifo_if_open")
    if elective is not True:
        return dict(base, order="confirm_elective_classification")
    degree = None if declared is None else declared in ("major", "minor")
    short = None
    if degree and registered_elective_credits is not None:
        short = registered_elective_credits < (9 if declared == "major" else 3)
    conditions = [degree, graduating, short, before_juniors]
    base["urgent_priority"] = False if False in conditions else (None if None in conditions else True)
    return dict(base, order="urgent_first_fifo_within_group")


def summarize():
    rows = list(sections())
    exams = metadata()["exams"]
    return dict(courses=len({r["course"] for r in rows}), classes=len(rows),
                intervals=sum(len(r["intervals"]) for r in rows), labels=dict(Counter(r["legend"] for r in rows)),
                auto_discussion_requirements=len(list(required_links())), verified_pairs=None,
                versions=changes(), special_exam_entries=len(exams["special"]),
                regular_exam_starts=len(exams["regular"]),
                exact_pathway_codes=len(ECON_PLAN),
                codes_with_some_sections=sum(bool(s["listed_class_ids"]) for s in pathway_coverage()),
                verified_capacity=None, verified_enrollment=None)


def progress_rows():
    yield dict(school_id="umich.edu", term="2026-fall", scenario_id="michigan_csp_fall",
               run_id="michigan-csp-v1-20261220", evidence_type="real_partial", status="reference_only",
               blocker="only_csp_no_complete_roster_or_verified_link_pairs_or_seat_counts",
               artifact_path="university/policies/MICHIGAN.md", coverage=summarize())


if __name__ == "__main__":
    print(json.dumps(dict(progress=list(progress_rows()), links=list(required_links()),
                          pathway=list(pathway_coverage())), indent=2))
