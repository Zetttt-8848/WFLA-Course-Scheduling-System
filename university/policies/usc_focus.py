"""Fall 2026 USC component candidates, writing restrictions and official special finals."""
from collections import Counter, defaultdict
from datetime import date, timedelta
from functools import lru_cache
from itertools import combinations, product
import json
from pathlib import Path

from . import _clock, usc

DATA = Path(__file__).with_name("usc-focus-rules.json")
FOCUS = ("CSCI 170", "CSCI 201", "CSCI 270", "ENGR 102", "MATH 125", "WRIT 150", "WRIT 340")


def _rules():
    return json.loads(DATA.read_text("utf8"))


def _cite(data, name):
    url, edition, locator = data["sources"][name]
    return dict(source=url, edition=edition, locator=locator, retrieved=data["retrieved"],
                school_id=data["school_id"], term=data["term"])


def rule_cards(course=None):
    data = _rules()
    for rule in data["rules"]:
        if course is not None and course not in rule["courses"] and "*" not in rule["courses"]:
            continue
        yield dict(rule, **_cite(data, rule["source"]), individual_permission=None)


@lru_cache(maxsize=1)
def _focus():
    result = {c: [] for c in FOCUS}
    seen = set()
    for row in usc.sections("campus"):
        if row["course"] not in result:
            continue
        if (row["section"] in seen or row["listings_for_id"] != 1 or row["identity_conflict"]
                or row["component"] not in usc.TYPES or row["section_max"] is None):
            raise ValueError("Check focus identity or component")
        result[row["course"]].append(row)
        seen.add(row["section"])
    if not all(result.values()):
        raise ValueError("Missing course")
    return result


def clearance_rows():
    """An undated department list may contain IDs missing from this term's publication."""
    data = _rules()
    present = {s["section"] for s in _focus()["WRIT 340"]}
    for group in data["clearance"]:
        for sid in group["sections"]:
            yield dict(_cite(data, group["source"]), course="WRIT 340", section=sid,
                       topic=group["topic"], condition=group["condition"],
                       same_id_in_course=sid in present, restriction_verified_for_term=None)


def meetings(course=None):
    caps = {r["courses"][0]: r for r in rule_cards() if r["action"] == "review_cap"}
    named = {r["section"]: r for r in clearance_rows() if r["same_id_in_course"]}
    for code, rows in _focus().items():
        if course is not None and code != course:
            continue
        for row in rows:
            # This edition has exactly one fixed or unknown clock per component.
            slot, = row["intervals"]
            if row["fixed"]:
                status = "reserved_quiz" if row["component"] == "Quiz" else "listed"
            else:
                status = {"": "blank", "TBA": "tba"}[row["schedule"]]
            cap = caps.get(code, {}).get("nominal_max")
            out = {k: v for k, v in row.items() if k not in {"intervals", "same_id_courses"}}
            yield dict(out, **slot, same_id_courses=list(row["same_id_courses"]), clock_status=status,
                       department_max=cap, department_limit_source=caps.get(code, {}).get("source"),
                       above_department_max=(row["section_max"] > cap) if cap else None,
                       clearance_reference=named.get(row["section"]), actual_focus_minutes=None,
                       registration_verified=None, attendance_dates=None)


def _runs(rows):
    """Start a new discussion/lab run only after the previous one ended.

    Consecutive lecture rows without children between are ambiguous. A singleton
    quiz cannot be attributed to a particular lecture from its table position.
    """
    blocks = []
    for row in rows:
        kind = row["component"]
        if kind == "Quiz":
            continue
        if kind == "Lecture":
            if not blocks or blocks[-1]["children"]:
                blocks.append(dict(lectures=[], children=[]))
            blocks[-1]["lectures"].append(row)
        elif blocks:
            blocks[-1]["children"].append(row)
        else:
            raise ValueError("Unanchored child component")
    return blocks


def candidate_links(course=None, *, order_only=False):
    """Structural triples or pairs. Do not treat any of these as authorized combinations."""
    for code, rows in _focus().items():
        if course is not None and course != code:
            continue
        children = [r for r in rows if r["component"] in {"Discussion", "Lab"}]
        if not children:
            continue
        quizzes = [r for r in rows if r["component"] == "Quiz"]
        if len(quizzes) > 1 or len({r["component"] for r in children}) != 1:
            raise ValueError("Unexpected role mix")
        quiz = quizzes[0] if quizzes else None
        for block in _runs(rows):
            for lecture, child in product(block["lectures"], children):
                if child not in block["children"]:
                    if order_only:
                        continue
                    tier = "pool_only"
                elif len(block["lectures"]) > 1:
                    tier = "adjacent_lectures_ambiguous"
                elif sum(r["component"] == "Lecture" for r in rows) == 1:
                    tier = "single_lecture"
                else:
                    tier = "under_lecture_candidate"
                yield dict(school_id="usc.edu", term="2026-fall", course=code,
                           lecture=lecture["section"], component=child["component"], child=child["section"],
                           quiz=quiz["section"] if quiz else None, tier=tier,
                           quiz_link="single_listed_unverified" if quiz else None,
                           all_times_displayed=all(r["fixed"] for r in (lecture, child, quiz) if r),
                           type_source=usc.GUIDE, link_source=usc.LINKS, listing_source=lecture["source"],
                           retrieved=lecture["retrieved"], pair_authorized=None, enrollment_available=None)


def course_metrics():
    """Both ceilings require one of each type. The ordered scenario additionally assumes local links."""
    for code, rows in _focus().items():
        sums = Counter()
        for r in rows:
            sums[r["component"]] += r["section_max"]
        flat = min(sums.values())
        local, blocks = 0, []
        for group in _runs(rows):
            lmax = sum(r["section_max"] for r in group["lectures"])
            cmax = sum(r["section_max"] for r in group["children"])
            local += min(lmax, cmax) if group["children"] else lmax
            if group["children"]:
                blocks.append(dict(lectures=[r["section"] for r in group["lectures"]],
                                   children=[r["section"] for r in group["children"]],
                                   lecture_sum=lmax, child_sum=cmax))
        local = min(local, flat)
        links = list(candidate_links(code))
        counts = Counter(r["tier"] for r in links)
        yield dict(course=code, sections=len(rows), fixed=sum(r["fixed"] for r in rows),
                   fixed_patterns=len({(s["days"], s["start"], s["end"]) for r in rows if r["fixed"]
                                       for s in r["intervals"]}),
                   public_denominators=dict(sums), pool_bound=flat, order_scenario_bound=local,
                   order_blocks=blocks, possible_combinations=len(links) or len(rows),
                   by_order_scenario=(len(links)-counts["pool_only"]) if links else len(rows),
                   tier_counts=dict(counts), verified_capacity=None, verified_pairs=None,
                   source=rows[0]["source"], retrieved=rows[0]["retrieved"])


@lru_cache(maxsize=1)
def _codes():
    return frozenset(r["course"] for r in usc.sections("campus"))


def exam_events():
    """Course-level exceptions only. Unknown attendance. Never infer a Quiz time from a final."""
    data = _rules()
    used = set()
    for n, (day, start, end, prefix, nums) in enumerate(data["exam_groups"], 1):
        when = date.fromisoformat(day)
        if not "2026-12-09" <= day <= "2026-12-16":
            raise ValueError("Outside published exam period")
        _clock(start, end)
        for num in nums.split():
            course = prefix + " " + num.upper()
            if course in used:
                raise ValueError("Ambiguous special examination")
            used.add(course)
            yield dict(_cite(data, "finals"), course=course, published_number=num, group=n,
                       kind="special_final", date=day, start=start, end=end,
                       two_week_notice=(when - timedelta(days=14)).isoformat(),
                       listed_course=course in _codes(), room=None, attendance_verified=None,
                       section=None, exception_granted=None)


def exam_review(courses):
    """Flag possible adjustments for a hypothetical set. Unknown courses are explicitly returned."""
    selected = set(courses)
    exams = {e["course"]: e for e in exam_events() if e["course"] in selected}
    same_day = defaultdict(list)
    for code, event in exams.items():
        same_day[event["date"]].append(code)
    pairs = []
    for day, codes in same_day.items():
        for a, b in combinations(codes, 2):
            if exams[a]["start"] < exams[b]["end"] and exams[b]["start"] < exams[a]["end"]:
                pairs.append(dict(courses=[a, b], date=day, two_week_notice=exams[a]["two_week_notice"]))
    return dict(overlap=pairs, more_than_two={k: v for k, v in same_day.items() if len(v) > 2},
                unassessed=sorted(selected-set(exams)), events=list(exams.values()), accommodation=None)


def summarize():
    rows, metrics = list(meetings()), list(course_metrics())
    exams, refs = list(exam_events()), list(clearance_rows())
    return dict(courses=len(metrics), sections=len(rows), clocks=dict(Counter(r["clock_status"] for r in rows)),
                above_department_max=[r["section"] for r in rows if r["above_department_max"]],
                rule_cards=len(list(rule_cards())), named_clearance=len(refs),
                same_clearance_id=sum(r["same_id_in_course"] for r in refs),
                special_final_courses=len(exams), special_final_match=sum(r["listed_course"] for r in exams),
                verified_pairs=None, actual_focus_minutes=None, registration_capacity=None)


def progress_rows():
    yield dict(school_id="usc.edu", term="2026-fall", scenario_id="usc_component_policy",
               run_id="usc-focus-v1-20261220", evidence_type="real_partial", status="reference_only",
               blocker="order_based_candidates_no_pair_authorization_or_quiz_attendance",
               artifact_path="university/policies/USC_FOCUS.md", coverage=summarize())


if __name__ == "__main__":
    print(json.dumps(dict(progress=list(progress_rows()), courses=list(course_metrics())), indent=2))
