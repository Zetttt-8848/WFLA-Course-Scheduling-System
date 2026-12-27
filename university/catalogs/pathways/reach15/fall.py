"""Compare every school-linked architecture number with one archived fall display.

Ordinal positions stay independent of academic season. The display cannot identify
students, prove attendance, establish undergraduate permission or offer a seat.
"""
from __future__ import annotations

from itertools import combinations
import math
import re

from ....policies import usc as schedule, usc_levels
from ...model import digest, read_json
from ...verify import require
from ..reach14.reports import _csv
from . import ordinal, usc

ARCH = schedule.BASE / "ARCH_ARCH.json"
ARCH_HASH = "089de7249aa88e15543015ac1dd065ff8749e49f03eb2850ebfd553b84f4b372"
SOURCE = "https://classes.usc.edu/term/20263/program/ARCH/school/ARCH"
HANDBOOK = "https://oec.usc.edu/wp-content/uploads/2026/08/Student-Handbook-2026-August-25-002.pdf#page=69"
CSV = usc.ROOT / "fall_checks.csv"
TABLE = usc.ROOT / "fall.md"

# All 21 numbers next to school course links. The order inside each semester
# carries no priority. Exclude only entries without an architecture course link.
NUMBERS = (
    ("102A", "104", "105AL"), ("102B", "105BL", "108"),
    ("218", "219"), ("211", "228", "229"),
    ("318", "319", "581"), ("328", "329", "431"),
    ("470A", "521", "588"), ("470B",),
)


def page_numbers(page):
    """Extract visible numbers, even where the course link's slug adds a suffix."""
    require(page["title"] == usc.TITLE, "unexpected degree")
    track, = [item for item in page["blocks"].values() if item["name"] == "curriculum-track"]
    rows = track["content"]["rows"]
    result = []
    for row in rows:
        observed = []
        for fragment in re.split(r"</p>|<br\s*/?>|</li>", row["content"], flags=re.I):
            linked = re.findall(r'href="https://arch\.usc\.edu/courses/(\d+[a-z]*)-', fragment, re.I)
            if not linked:
                continue
            label = re.match(r"^(\d+[a-z]*)\b", ordinal.norm(fragment), re.I)
            require(label and len(linked) == 1 and label[1][:3] == linked[0][:3], "ambiguous ARCH label")
            observed.append(label[1].upper())
        require(len(observed) == len(re.findall(r'href="https://arch\.usc\.edu/courses/', row["content"], re.I)),
                "unparsed course link")
        result.append(tuple(sorted(observed)))
    return tuple(result)


def credit_check(gpa=None, instructor=None, chair=None, notice=None):
    """USC handbook p. 69, undergraduate degree credit only. Never return authorization."""
    require(all(x is None or type(x) is bool for x in (instructor, chair, notice)), "invalid approval status")
    require(gpa is None or (type(gpa) in (int, float) and math.isfinite(gpa) and gpa >= 0),
            "invalid cumulative USC GPA")
    if (gpa is not None and gpa < 2) or instructor is False or chair is False:
        return "condition_not_met"
    if gpa is None or instructor is None or chair is None or notice is not True:
        return "unverified"
    return "listed_conditions_documented"


def archive():
    manifest = read_json(ARCH.with_name("manifest-campus.json"))
    entry, = [s for s in manifest["programs"] if s["file"] == ARCH.name]
    require(manifest["term"] == "2026-fall" and manifest["school_id"] == "usc.edu" and
            entry["sha256"] == digest(ARCH.read_text(encoding="utf-8").encode()) == ARCH_HASH,
            "campus term or archive changed")
    page = read_json(ARCH)
    schedule.check_page(page, {"school": "ARCH", "program": "ARCH", "source": SOURCE})
    courses = {r["course"]: r for r in page["records"]}
    require(len(courses) == len(page["records"]), "duplicate course heading")
    return page, courses


def matches():
    page, courses = archive()
    facts = usc.verify()
    out = []
    for term, numbers in zip(facts["terms"], NUMBERS, strict=True):
        require(term["example_number"] in numbers, "example course not among all course links")
        for number in numbers:
            code = "ARCH " + number
            rows = courses.get(code, {}).get("rows", [])
            require(len(rows) <= 1, "new section alternatives require a new comparison")
            listed = rows[0] if rows else None
            meetings = schedule.intervals(listed["schedule"]) if rows else []
            if listed:
                require(listed["place_display"] == "sign_in" and all(m["days"] and m["start"] and m["end"]
                        for m in meetings), "location coverage or weekly time changed")
            out.append(dict(year=term["year"], semester=term["semester"], code=code, label=usc_levels.band(code),
                            section=listed["section"] if rows else None, schedule=listed["schedule"] if rows else None,
                            clearance_icon=listed["clearance_icon"] if rows else None, meetings=meetings,
                            undergraduate_use_check=credit_check() if number[0] == "5" else None,
                            eligible=None, room=None, available_seats=None))
    require(len(out) == len({x["code"] for x in out}) == 21, "changed number population")
    return page["retrieved"], out


def minutes(clock):
    h, m = map(int, clock.split(":"))
    return 60*h + m


def pair_checks(rows):
    """Compare each distinct matched pair in its own ordinal position only."""
    result = []
    for left, right in combinations([r for r in rows if r["section"]], 2):
        if (left["year"], left["semester"]) != (right["year"], right["semester"]):
            continue
        require(left["section"] != right["section"], "one section listed twice")
        checks = []
        for a in left["meetings"]:
            for b in right["meetings"]:
                if set(a["days"]) & set(b["days"]):
                    checks.append(max(minutes(a["start"]) - minutes(b["end"]),
                                      minutes(b["start"]) - minutes(a["end"])))
        result.append(dict(year=left["year"], semester=left["semester"],
                           sections=sorted([left["section"], right["section"]]),
                           shortest_gap=min(checks) if checks else None))
    return result


def summary(rows):
    exact = [r for r in rows if r["section"]]
    checks = pair_checks(rows)
    require(len(exact) == len({r["section"] for r in exact}) == 8 and len(checks) == 4 and
            [r for r in checks if r["shortest_gap"] is not None] ==
            [dict(year=4, semester=1, sections=["11353", "11385"], shortest_gap=10)], "unexpected fall pairs")
    return dict(printed_architecture_numbers=len(rows), with_fall_display=len(exact),
                absent_exact_match=len(rows) - len(exact),
                graduate_band_matches=sum(r["label"].startswith("graduate_") for r in exact),
                same_column_pairs=len(checks), pairs_sharing_weekday=sum(r["shortest_gap"] is not None for r in checks),
                undergraduate_authorization=None, actual_transfer=None, available_seats=None,
                schedule_pass=None)


def csv(rows):
    headers = ("year", "semester", "code", "label", "section", "schedule", "clearance_icon", "undergraduate_use_check")
    return _csv(("sample_year", "sample_semester_ordinal", "printed_architecture_code", "number_band",
                 "fall_2026_section", "fall_displayed_time", "clearance_icon", "undergraduate_credit_for_500_check",
                 "fall_source"), ((*[r[key] for key in headers], SOURCE) for r in rows))


def table(stamp, rows):
    info = summary(rows)
    lines = [
        "# A ten-minute interval on the public fall display",
        "",
        "The [Architecture and Inventive Technologies BS example](" + usc.URL + ") lists ARCH 588 "
        "and ARCH 470A together in year four, semester one. The [USC fall 2026 listing](" + SOURCE + ") "
        "shows one weekly time for each. On Monday, one ends at 12:50 pm and the next begins at 1:00 pm.",
        "",
        "| Course | Fall section | Displayed time | Can an undergraduate count it? |",
        "|---|---|---|---|"]
    for code in ("ARCH 588", "ARCH 470A"):
        item, = [r for r in rows if r["code"] == code]
        check = "Graduate-level approvals unverified" if code.endswith("588") else "Clearance icon visible, eligibility unknown"
        lines.append(f"| {code} | {item['section']} | {item['schedule']} | {check} |")
    lines.extend([
        "",
        "If both classes meet on the same Monday, the display leaves **10 minutes** between them. "
        "The room locations require sign-in and no actual route was checked. A 15-minute transfer "
        "assumption would reject this pairing. No minimum transfer time is asserted for USC.",
        "",
        "## Why a graduate-level number matters",
        "",
        "USC [classifies 500-level offerings as graduate courses](" + usc_levels.SOURCE + "). Under the "
        "[2026–27 student handbook, page 69](" + HANDBOOK + "), an undergraduate needs the instructor’s "
        "permission and prior approval from the chair of the major for undergraduate credit. The major "
        "department sends written notice of the intended use to Registration. A cumulative USC GPA below "
        "2.0 bars enrollment for credit under this rule.",
        "",
        "This comparison does not apply the separate policy on reserving graduate credit. The school’s "
        "sample includes graduate-level numbers 521, 581 and 588. The project has no person-specific "
        "approval record for any of them. A clearance icon alone cannot establish all permissions. "
        "An absent icon cannot waive them.",
        "",
        "## Every linked architecture number",
        "",
        f"The eight semesters contain {info['printed_architecture_numbers']} architecture course links. "
        f"Exactly {info['with_fall_display']} printed numbers match a course heading in the "
        f"[frozen fall display](../../../policies/usc-fall/ARCH_ARCH.json), captured at {stamp}. "
        f"The other {info['absent_exact_match']} have no exact match on that page. "
        "No suffixes were dropped. In particular, 105AL stays distinct from 105A.",
        "",
        "| Sample year | Semester number | Exact matches | Without exact matches | Same-day gap |",
        "|---:|---:|---|---|---|"])
    pairs = {(p["year"], p["semester"]): p for p in pair_checks(rows)}
    for pos in range(8):
        y, s = pos//2 + 1, pos%2 + 1
        group = [r for r in rows if (r["year"], r["semester"]) == (y, s)]
        matches = ", ".join(r["code"].split()[1] for r in group if r["section"]) or "—"
        absent = ", ".join(r["code"].split()[1] for r in group if not r["section"]) or "—"
        pair = pairs.get((y, s))
        gap = ("No pair" if pair is None else "Different weekdays" if pair["shortest_gap"] is None
               else f"{pair['shortest_gap']} minutes")
        lines.append(f"| {y} | {s} | {matches} | {absent} | {gap} |")
    lines.extend([
        "", "All semester columns face the same fall snapshot as an explicit comparison. "
        "This cannot assign a season to a semester number. It also cannot determine spring availability, "
        "the actual terms for a single cohort, room access, seat availability, or complete schedules. "
        "Other requirements without an architecture course link stay outside the comparison.",
        "", "[Every match and gap](fall_checks.csv) · [Three plan checks](college.md) · "
        "[Fall census method](../../../policies/USC_CAMPUS.md) · [Replay code](fall.py)"])
    return "\n".join(lines) + "\n"
