"""P91. Explicit Fall 2026 UT Austin M 408N to UGS 303 requirement and dated exams."""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from . import austin_revisions

ROOT = austin_revisions.ROOT
TIP = "https://tip.cns.utexas.edu/linked-restricted-reserved-courses"
ADVISING = "https://tip.cns.utexas.edu/new-student-orientation"
ADMISSION = "https://tip.cns.utexas.edu/"
EXAM_MATH = ("58750", "58755")
MATH = EXAM_MATH + ("58760", "58765", "58770", "58775")
UGS = ("67955", "67960")
MATH_PDF = "17403578"
MATH_LINKS = {**dict.fromkeys(EXAM_MATH, MATH_PDF), "58760": "17415943", "58765": "17415943",
              "58770": "17415946", "58775": "17415946"}
UGS_PDF = "17383736"
HASHES = {MATH_PDF: "c7488ae15b865d6f95a7a8b6df96f3809eb2072c6209899248403c75633993a0",
          "17415943": "a919861b72acdfb6e3dfcfe2fb0feb6bc12fead113333a9a819bb9e3f60d05d1",
          "17415946": "ed4dc37fb2962113edb68d65e9f827d013937cbd5ec18ca5a92db0324f97d3e0",
          UGS_PDF: "7fb573f3c60276cf2d572a812c2a0d14f74c97d84dfb3a2a6caa7f94a69827c3"}
MIDTERMS = ("2026-09-25", "2026-10-30", "2026-11-20")
# Printed P82, p.263. Do not select the unrelated topic group 5723.
SEMINARS = frozenset(str(u) for u in range(49955, 50036, 5))


def requirements():
    """Three math syllabi name the UGS topic. UGS syllabus p.1 identifies both numbers."""
    for u in MATH:
        yield dict(unique=u, course="M 408N", concurrent="UGS 303", one_of=list(UGS),
                   math_source=ROOT+MATH_LINKS[u]+"/", topic_source=ROOT+UGS_PDF+"/",
                   source_pages=[1 if u in EXAM_MATH else 2, 1], per_number_pairing=None, reverse_required=None,
                   advisor_cluster_number=None, available=None)


def missing_corequisite(numbers):
    """Return math numbers whose named UGS course is absent. Empty is only a necessary check."""
    ids = set(numbers)
    return [] if ids.intersection(UGS) else sorted(ids.intersection(MATH))


def conditions():
    """Separate cohort guidance from verified term registration rules."""
    return dict(source=TIP, advising=ADVISING, admissions=ADMISSION, cohort_page_year=None,
                optional_linked_cluster=["M 408N", "UGS 303"], offered_utma_band=[55, 69],
                general_calculus_utma_minimum=70, automatic_score_exception=None,
                invitation_required=True, required_seminar="NSC 108", required_first_term_science=True,
                exact_cluster_id=None, neuroscience_assigned_science=None,
                topic_admission="tip_scholars", room_and_seat_rights=None)


def paired_overlaps(rows):
    """Intersections for the 12 possible clock checks. No assertion these pairs are authorized."""
    ids = set(MATH+UGS)
    selected = [r for r in rows if r["unique"] in ids]
    by_number = {r["unique"]: r for r in selected}
    if len(selected) != 8 or by_number.keys() != ids:
        raise ValueError("Use both linked topics")
    for math in MATH:
        for sig in UGS:
            for a in by_number[math]["meetings"]:
                for b in by_number[sig]["meetings"]:
                    start, end = max(a["start"], b["start"]), min(a["end"], b["end"])
                    dates = sorted(set(a["dates"]) & set(b["dates"]))
                    if start < end and dates:
                        yield dict(math=math, ugs=sig, math_component=a["index"], ugs_component=b["index"],
                                   dates=dates, print_start=start, print_end=end,
                                   syllabus_overlap_end="10:50" if math == "58770" and a["index"] == 2 else None,
                                   per_number_authorization=None)


def exams():
    """One set of exams across the two math numbers. Do not count twice."""
    for n, day in enumerate(MIDTERMS, 1):
        for phase, start, end in (("individual", "10:00", "11:00"), ("group", "11:00", "12:00")):
            yield dict(course="M 408N", numbers=list(EXAM_MATH), exam=n, phase=phase,
                       date=day, start=start, end=end, room=None, source=ROOT+MATH_PDF+"/", page=4,
                       related_ugs_overlap_expected=phase == "individual", replaces_lecture=None)
    yield dict(course="M 408N", numbers=list(EXAM_MATH), exam=4, phase="final",
               date="2026-12-11", start="08:00", end="10:00", room=None,
               source=ROOT+MATH_PDF+"/", page=4, related_ugs_overlap_expected=False, replaces_lecture=None)


def overlaps(row):
    """Intersections with published class blocks, retaining paired-class ambiguities."""
    for event in exams():
        for m in row["meetings"]:
            dates = m.get("candidate_dates", m.get("dates"))
            if not dates or event["date"] not in dates or not (m["start"] and m["end"]):
                continue
            if max(m["start"], event["start"]) >= min(m["end"], event["end"]):
                continue
            u = row["unique"]
            kind = ("linked_ugs" if u in UGS else "own_math" if u in EXAM_MATH else "outside_pair")
            yield dict(**event, affected=u, component=m["index"], overlap=kind,
                       joint_or_replacement_confirmed=None)


def verify(rows, docs):
    """P82 or P83 complete section set and P87 public index. Fail closed on a changed year or group."""
    ids = set(MATH+UGS)
    expected = {u: ROOT+MATH_LINKS.get(u, UGS_PDF)+"/" for u in ids}
    selected = [d for d in docs if d["unique"] in ids]
    if (len(selected) != len(ids) or {d["unique"]: d["url"] for d in selected} != expected
            or any(d["term"] != "2026-fall" or d["course"] != ("M 408N" if d["unique"] in MATH else "UGS 303")
                   for d in selected)):
        raise ValueError("HB syllabus links changed")
    sections = [r for r in rows if r["group"] in (5724, 6303, 7258)]
    if len(sections) != 25 or {r["unique"] for r in sections} != ids | SEMINARS:
        raise ValueError("Check course-topic identifiers in the P82 edition")
    pairs = {}
    for r in sections:
        u = r["unique"]
        if u in SEMINARS:
            if (r["course"], r["group"], r["units"]) != ("NSC 108", 5724, 1):
                raise ValueError("Check TIP seminar topic")
            continue
        m, discussion = r["meetings"]
        if u in EXAM_MATH:
            slot = ("MWF", "11:00", "12:00", "ECJ", "1.214")
        elif u in UGS:
            slot = ("MWF", "10:00", "11:00", "ECJ", "1.214")
        elif u in ("58760", "58765"):
            slot = ("TR", "14:00", "15:30", "CPE", "2.208")
        else:
            slot = ("TR", "15:30", "17:00", "BUR", "112")
        if ((r["course"], r["group"]) != (("M 408N", 6303) if u in MATH else ("UGS 303", 7258))
                or discussion["days"] != ("TR" if u in EXAM_MATH else "F" if u in UGS else "MW")
                or tuple(m[k] for k in ("days", "start", "end", "building", "room")) != slot):
            raise ValueError("Linked lecture changed")
        pairs[u] = r
    clashes = list(paired_overlaps(sections))
    if [(e["math"], e["ugs"], len(e["dates"])) for e in clashes] != [("58770", u, 28) for u in UGS]:
        raise ValueError("Check candidate-pair dates")
    counts = Counter(e["overlap"] for u, r in pairs.items() if u in EXAM_MATH+UGS for e in overlaps(r))
    if counts != {"own_math": 6, "linked_ugs": 6}:
        raise ValueError("Recheck linked exam dates")
    return counts


def seminars(rows):
    """Print-only candidates. No evidence of an assigned advisor cluster ID or seats."""
    found = [r for r in rows if r["group"] == 5724 and r["course"] == "NSC 108"]
    if len(found) != 17 or {r["unique"] for r in found} != SEMINARS:
        raise ValueError("Use complete P82 projection")
    yield from found


def verify_directory(directory):
    for number, wanted in HASHES.items():
        if sha256((Path(directory)/(number+".pdf")).read_bytes()).hexdigest() != wanted:
            raise ValueError("Recheck public evidence")
    return len(HASHES)


def summary():
    return dict(math_numbers=len(MATH), required_ugs_topic_numbers=len(UGS),
                printed_tip_seminars=len(SEMINARS), syllabus_files=len(HASHES),
                split_exam_math_numbers=len(EXAM_MATH), assessment_dates=4, split_midterm_days=len(MIDTERMS),
                clock_pairs_reviewed=12, incompatible_pairs=2, incompatible_math_number="58770",
                overlaps_ugs_lecture_each=len(MIDTERMS), confirmed_replacements=None,
                exact_cluster_assignments=None, admission=None)


def progress_rows():
    yield dict(school_id="utexas.edu", term="2026-fall", scenario_id="ut_calculus_cluster",
               run_id="austin-tip-p91-20261226", evidence_type="real_partial",
               artifact_path="university/policies/AUSTIN_TIP.md", status="reference_only",
               blocker="advising_cluster_keys_and_shared_midterm_arrangements_not_public", coverage=summary())


if __name__ == "__main__":
    print(json.dumps(summary(), indent=2))
