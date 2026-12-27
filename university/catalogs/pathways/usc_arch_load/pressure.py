"""Contrast standard USC planning references with elapsed public meeting windows."""
from __future__ import annotations

from collections import Counter
from decimal import Decimal
from time import sleep
from urllib.request import build_opener

from ...model import digest
from ...verify import require
from ..reach15 import ordinal, fall, usc

POLICY = "https://arr.usc.edu/wp-content/uploads/USC-ContactHourPolicy.pdf"
SCHEDULING = "https://arr.usc.edu/section-scheduling/"
REFERENCE = "https://arr.usc.edu/wp-content/uploads/2025/11/USC-ContactHoursReference.pdf"
POLICY_DOCUMENTS = {
    POLICY: (40557, "bea69544dab4e17affca33c5cfae22f2784a1f5914c4c3332a09606535317497"),
    REFERENCE: (560100, "0dffb7d509ce9ba3e10083b08c548b681e14edff538d9b2a80bd26dde46aefa8"),
}


def confirm_policies():
    """Optionally compare the two public PDFs by digest and the scheduling page by visible rule markers."""
    for url in [*POLICY_DOCUMENTS, SCHEDULING]:
        if url != POLICY:
            sleep(3)
        with build_opener(usc.SamePage).open(url, timeout=25) as response:
            require(response.status == 200 and response.geturl() == url, "unexpected policy URL")
            raw = response.read(1_000_001)
            require(len(raw) <= 1_000_000, "policy page too large")
            if url in POLICY_DOCUMENTS:
                require(raw.startswith(b"%PDF") and (len(raw), digest(raw)) == POLICY_DOCUMENTS[url],
                        "policy document changed")
            else:
                visible = usc.visible(raw.decode("utf-8")).casefold()
                require(all(x in visible for x in ("12.5 hours of contact", "three (3) hours or more once a week",
                        "must start at 2:00 pm or later", "4:50 pm", "10 minutes before the hour or half-hour")),
                        "review scheduling rules again")


def standard_reference(units, component):
    """USC policy §§1, 3–5. The standard 15-week example does not establish a session length."""
    require(type(units) is int and 1 <= units <= 4 and component in {"Lecture", "Lecture/Lab"},
            "unsupported reference comparison")
    lecture = component == "Lecture"
    return {
        "assumed_weeks": 15,
        "unit_basis_minutes_per_week": 50 * units,
        "unit_basis_minutes_per_term": 750 * units,
        "lecture_outside_hours_per_week": 2 * units if lecture else None,
        "four_unit_floor_with_rationale": 150 if units == 4 else None,
        "approved_reduction": None,
        "session_weeks": None,
        "actual_instruction_minutes": None,
        "actual_study_time": None,
    }


def window(meetings):
    """The section listing has start and end times but no instructional break lengths."""
    intervals = []
    for item in meetings:
        start, end = (fall.minutes(item[k]) for k in ("start", "end"))
        require(isinstance(item["days"], str) and item["days"] and set(item["days"]) <= set("MTWRF")
                and len(set(item["days"])) == len(item["days"]) and 0 <= start < end < 1440,
                "unsupported weekday or clock")
        intervals.extend((day, start, end) for day in item["days"])
    require(intervals, "empty meeting evidence")
    intervals.sort()
    for a, b in zip(intervals, intervals[1:]):
        require(a[0] != b[0] or a[2] <= b[1], "overlapping components")
    longest = max(end - start for _, start, end in intervals)
    # The Registrar gives 14:00–16:50 as a three-hour example. Flag the same
    # 170-minute pattern for review. Do not classify other lengths by rounding.
    review = len(intervals) == 1 and longest == 170 and intervals[0][1] < 14 * 60
    return dict(meetings=len(intervals), elapsed_minutes=sum(b-a for _, a, b in intervals),
                longest_window=longest, early_single_170=review, policy_application=None)


def compare(snapshot):
    """Retain unmatched numbers. A matching link is insufficient to change a course suffix."""
    stamp, prior = fall.matches()
    _, codes = fall.archive()
    result = []
    for item, match in zip(snapshot["courses"], prior, strict=True):
        code = "ARCH " + item["printed"]
        require((item["year"], item["semester"], code) == (match["year"], match["semester"], match["code"]),
                "release 15 semester or ID changed")
        same_number = item["printed"] == item["index_number"].upper()
        other = codes.get("ARCH " + item["index_number"].upper(), {}).get("rows", [])
        row = dict(**item, same_number=same_number, same_units=item["plan_units"] == item["index_units"],
                   index_sections=[r["section"] for r in other],
                   graduate_band=match["label"] == "graduate_first", approval=None,
                   seats=None, student_load=None, eligible=None, teaching=None)
        if match["section"]:
            section, = codes[code]["rows"]
            require(section["section"] == match["section"] and section["schedule"] == match["schedule"],
                    "ambiguous section")
            amount = Decimal(section["units"])
            require(amount.is_finite() and amount == int(amount), "noninteger fall units")
            units = int(amount)
            component = section["component"]
            row["teaching"] = dict(section=section["section"], component=component, units=units,
                                   time=section["schedule"], plan_units_agree=units == item["plan_units"],
                                   **window(match["meetings"]), **standard_reference(units, component))
        result.append(row)
    return stamp, result


def degree_loads():
    """USC's three-hour convention is a credit reference. Lab and studio effort need separate study."""
    out = []
    for plan in ordinal.verify():
        for item in plan["terms"]:
            checked = ordinal.classify(item)
            values = {k: checked[k] for k in ("printed", "minimum", "maximum")}
            refs = {k+"_reference": 3*v for k,v in values.items()}
            out.append(dict(degree=plan["degree"], year=item["year"], semester=item["semester"],
                            **values, **refs, check=checked["check"], source=plan["source"],
                            actual_workload=None, named_season=None))
    return out


def summary(rows):
    matched = [x["teaching"] for x in rows if x["teaching"]]
    return dict(
        linked_lines=len(rows), direct_example_requests=sum(r["example"] for r in rows),
        suffix_differences=sum(not r["same_number"] for r in rows),
        index_unit_differences=sum(not r["same_units"] for r in rows),
        course_seasons_only=sum(any(r["index_seasons"]) for r in rows),
        blank_season_values=sum(r["index_seasons"] == [""] for r in rows),
        displayed=len(matched), matched_using_index_number=sum(bool(r["index_sections"]) for r in rows),
        match_both_numbers=sum(bool(r["teaching"]) and r["teaching"]["section"] in r["index_sections"] for r in rows),
        displayed_unit_differences=sum(not r["plan_units_agree"] for r in matched),
        components=dict(sorted(Counter(t["component"] for t in matched).items())),
        single_170_before_1400=sum(t["early_single_170"] for t in matched),
        actual_instruction_minutes=None, confirmed_violations=None, actual_demand=None, pass_95=None)
