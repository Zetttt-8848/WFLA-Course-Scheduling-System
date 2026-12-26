"""Rule extraction restricted to official public undergraduate curriculum sections."""
from __future__ import annotations

import json
import re

from ...model import digest, packed
from ...verify import require


URLS = {
    "policy": "https://priceschool.usc.edu/academics/undergraduate/bachelor-of-science-in-public-policy/bs-in-public-policy-curriculum/",
    "urban": "https://priceschool.usc.edu/academics/undergraduate/bachelor-of-science-in-urban-studies-and-planning/bsusp-curriculum-2025-and-later/",
    "oldurban": "https://priceschool.usc.edu/academics/undergraduate/bachelor-of-science-in-urban-studies-and-planning/bs-in-urban-studies-and-planning-curriculum/",
    "red": "https://priceschool.usc.edu/academics/undergraduate/bachelor-of-science-in-real-estate-development/bs-in-real-estate-development-curriculum/",
    "data": "https://priceschool.usc.edu/academics/undergraduate/bachelor-of-science-in-public-policy/bs-in-public-policy-curriculum/public-policy-and-data-analytics-track/",
    "law": "https://priceschool.usc.edu/academics/undergraduate/bachelor-of-science-in-public-policy/bs-in-public-policy-curriculum/public-policy-and-law-track/",
    "health": "https://priceschool.usc.edu/academics/undergraduate/bachelor-of-science-in-public-policy/bs-in-public-policy-curriculum/health-policy-and-management-track/",
    "environment": "https://priceschool.usc.edu/academics/undergraduate/bachelor-of-science-in-public-policy/urban-environmental-and-sustainability-policy-track/",
    "nonprofit": "https://priceschool.usc.edu/academics/undergraduate/bachelor-of-science-in-public-policy/bs-in-public-policy-curriculum/philanthropy-nonprofits-and-social-innovation-track/",
}
TITLES = {"policy": "Public Policy (BS)", "urban": "Urban Studies and Planning (BS)",
          "red": "Real Estate Development (BS)"}
TRACKS = ("law", "data", "environment", "health", "nonprofit")
PATTERN = re.compile(r"\b([A-Z]{2,6}|Math) (\d{3}[A-Za-z]{0,2})\b")
FIELDS = {
    "policy": {"pre_major": (543, 544), "core": range(502, 509), "cross": range(523, 534)},
    "law": {"required": range(500, 505), "electives": range(506, 522)},
    "data": {"required": range(498, 502), "electives": range(503, 517)},
    "environment": {"required": range(499, 502), "choose_two": range(503, 508), "electives": (509,510,511,512,513,515)},
    "health": {"required": range(500, 505), "electives": range(506, 520)},
    "nonprofit": {"required": range(498, 503), "electives": range(504, 510), "topic": range(511, 518)},
    "oldurban": {"pre_major": (503, 504), "core": range(507, 512), "planning_core": range(514, 519),
                 "electives": range(522, 541)},
    "urban": {"pre_major": (503, 504), "core": range(508, 518),
              "transportation_required": (532,), "transportation_options": range(536, 539),
              "housing_required": (543,), "housing_options": range(547, 553), "climate_options": range(557, 561)},
    "red": {"pre_major": (503, 504), "foundation": range(507, 512), "core": range(514, 520),
            "career": (522, 523), "electives": range(532, 571)},
}


def codes(text):
    return [m[1].upper()+" "+m[2] for m in PATTERN.finditer(text)]


def parse(key, n, raw):
    before = []
    if "pre-requisite" in raw.lower():
        head, refs = re.split(r"\(pre-requisite[:,]? ?", raw, flags=re.I)
        if key == "law" and n == 500:
            refs, other = refs.split(") or ")
            head += " or "+other
        values = codes(refs)
        require(values, "unparsed prerequisite")
        if "equivalent" in refs:
            before = [values+["other_equivalent"]]
        elif "/" in refs:
            before = [[a] for a in values if a not in {"PPD 203", "ECON 203"}]+[["PPD 203", "ECON 203"]]
        else:
            before = [[a] for a in values]
    else:
        head = raw
    courses = codes(head)
    require(len(courses) == 1 or (len(courses) == 2 and re.search(r"\bor\b", head)), f"course choice {key} {n}")
    seasons = []
    if "irregular" in head.lower():
        cadence = "irregular"
    elif "every other fall" in head.lower():
        seasons = ["fall"]
        cadence = "alternate_fall"
    else:
        seasons = [s for s in ("fall", "spring", "summer") if re.search(r"\b"+s+r"\b", head, re.I)]
        cadence = "season_list" if seasons else None
    date = re.search(r"fall (20\d\d)", head, flags=re.I)
    printed = ([int(x) for x in re.findall(r"\(([1-6])(?:\.0)?(?: units?)?\)", head, re.I)] if key == "red"
               else [int(x) for x in re.findall(r"\b([1-6])[- ]units?\b", head, re.I)])
    if key == "urban" and n >= 532:
        printed = [int(x) for x in re.findall(r"Units:\s*([1-6])\b", head)]
    require(len(set(printed)) <= 1, "heterogeneous cell credits")
    conditional = len(courses) == 2 and key == "data" and n == 501
    topic = None
    if "PPD 499" in courses:
        topic = ("technology" if "Technological" in raw else "health_law" if "Health Policy" in raw else
                 "environment_conflict" if "Collaborative Environmental" in raw else None)
        require(topic, "additional PPD 499 topic")
    return {"line": n, "codes": courses, "topic": topic, "units": printed[0] if printed else None,
            "seasons": seasons, "cadence": cadence, "explicit_fall": int(date[1]) if date else None,
            "prerequisites_of_first": before, "season_scope": "second_or_shared_review" if conditional else
            "first_only" if key == "law" and n == 500 else "row", "travel": "Travel Experience" in raw}


def capstone(key, doc):
    lines = {"red": [527, 528], "policy": [537, 539, 540], "urban": [568], "oldurban": [548]}[key]
    text = " ".join(doc[n] for n in lines)
    require(all(s in text for s in ("PPD 431", "PPD 497a", "3.7", "3.5")), "capstone alternatives")
    if key == "policy":
        require("96 units" in text, "capstone eligibility")
    time = key in {"red", "policy"}
    return {"lines": lines, "choose": 1, "min_units_to_start": 96 if key == "policy" else None,
            "year": 4 if key in {"urban", "oldurban"} else None, "units": 4,
            "options": [{"codes": ["PPD 431"], "units": [4]},
                        {"codes": ["PPD 497ab"] if key == "red" else ["PPD 497a", "PPD 497b"],
                         "units_by_part": [2, 2], "seasons": ["fall", "spring"] if time else None,
                         "senior_required": key in {"urban", "oldurban", "red"} or None,
                         "gpa": {"scope": "price" if key == "red" else "ppd", "scope_min": 3.7, "overall_min": 3.5}}]}


def details(k, d):
    if k in TRACKS:
        if k == "data":
            require("12 units" in d[502] and "substituted" in d[517], "data track")
            return {"elective_units": 12, "unused_alternative_can_substitute": ["PPD 427L", "DSCI 250"],
                    "note": "track_specific_credits_differ_from_overview", "lines": [502, 517]}
        if k == "nonprofit":
            require("one topic" in d[510].lower() and "gateway" in d[499], "topic group")
            return {"choose": 2, "topic_slot": 1, "topic_inclusion": "optional_or_required_review",
                    "gateway": "PPD 371", "lines": [499, 503, 510]}
        require("28 units" in d[498], "track credits")
        return {"required_units": 20, "elective_units": 8, "choose": 2,
                "core_choice_count": 2 if k == "environment" else None, "lines": [498, 508 if k == "environment" else 505]}
    result = {"capstone": capstone(k, d)}
    if k == "red":
        require("11 units" in d[529] and "3 or 4" in d[529], "elective menu")
        return {**result, "pre_major_units": 8, "foundation_units": 20, "core_units": 24,
                "career_units": 3, "elective_units": [11, 12], "choose": [3, 4], "lines": [501,505,512,520,529,531],
                "ge": [32, 40], "writing": 8, "minor_or_free": [10, 18], "off_menu_by_consultation": True}
    internship = {"policy": 555, "oldurban": 552, "urban": 572}[k]
    require("Public Policy majors" in d[internship] and "140 hours" in d[internship] and
            "D-clearance" in d[internship], "internship wording")
    result["internship_eligibility"] = {"applies_to_text": "public_policy",
        "applies_to_program_confirmed": True if k == "policy" else None, "line": internship, "hours": 140,
        "order": ["secure_placement", "submit_request", "staff_approval", "d_clearance", "PPD 301"]}
    cross = {"policy": 522, "urban": 565, "oldurban": 545}[k]
    require("junior year" in d[cross] and "4 units" in d[cross], "cross-cutting recommendation")
    result["cross_cutting"] = {"units": 4, "line": cross, "preferred_year": 3, "after_core_preferred": True,
                               "only_code": "PPD 400" if k != "policy" else None}
    if k == "policy":
        require("20 units" in d[511] and "8 units" in d[511] and "double" in d[522], "track/cross policy")
        return {**result, "pre_major_units": 8, "core_including_capstone_units": 30,
                "ge_since_fall_2015": [32, 40], "writing": 8, "choose_tracks": 1, "tracks": list(TRACKS),
                "overview_track_units": [20, 8], "cross_distinct_from_track": True,
                "lines": [499, 501, 511, 513, 522, 541, 546, 550]}
    require("letter grade" in d[501] and "2.0" in d[501], "pre-major grades")
    result.update(pre_major={"grade_min": "C", "grade_points": 2.0, "letter_required": True, "line": 501,
                             "finish_before_declaration_required": False if k == "urban" else None})
    if k == "oldurban":
        require("16 units" in d[521], "old urban electives")
        return {**result, "planning_core_units": 20, "elective_units": 16, "off_menu_petition": True,
                "lines": [512, 519, 521]}
    require("16 units" in d[520] and "two additional" in d[527], "new urban options")
    return {**result, "core_units": 36, "specialization_units": 16, "additional_price_elective_units": 4,
            "choose_specializations": 1, "specializations": ["transportation", "housing", "climate"],
            "transportation_and_housing": {"required": 1, "additional": 2}, "advising": True,
            "heading_differs_policy_vs_planning": True, "lines": [496, 505, 518, 520, 527, 555]}


def extract(raw):
    docs = {}
    for line in raw.read_text(encoding="utf-8").splitlines():
        key, view = json.loads(line)
        require(key in URLS and key not in docs and view["url"] == URLS[key], "source key")
        d = {n: value for n, _, value in view["rows"]}
        doc = {"key": key, "url": view["url"], "raw_sha256": None, "projection_sha256": digest(packed(view).encode()),
               "reviewed_lines": [min(d), max(d)], "section": d[496] if key != "red" else d[495],
               "edition": {"urban": "2025_and_later", "oldurban": "fall_2024_and_prior"}.get(key, "undated"),
               "groups": {label: [parse(key, n, d[n]) for n in lines] for label, lines in FIELDS[key].items()},
               "conditions": details(key, d)}
        docs[key] = doc
    require(docs.keys() == URLS.keys(), "missing pages")
    return [docs[k] for k in sorted(docs)]
