"""Distinguish required study, preparation recommendations and dated rotation labels."""
from __future__ import annotations

import re
from collections import defaultdict

from ...verify import require

TABLES = (
    ("algebra", 16, 24, 84, 94),
    ("analysis_probability", 30, 39, 97, 108),
    ("geometry_topology", 45, 50, 111, 117),
    ("other", 56, 62, 120, 123),
)
MARKS = {"2": "prerequisite", "2-": "strongly_recommended", "1": "recommended"}
SEASONS = {
    "FS": ["fall", "spring"], "F": ["fall"], "S": ["spring"], "TBD": [],
    "F26": ["2026_fall"], "S26": ["2026_spring"], "F26/S27": ["2026_fall", "2027_spring"],
}


def _columns(cell):
    return [s.strip() for s in cell.split("|")]


def _code(number):
    require(re.fullmatch(r"\d{4}", number), "course number")
    return "MATH "+number


def courses(page):
    """The two topics under 4559 have different matrix coverage."""
    for subject, first, last, header, end in TABLES:
        rows = {}
        for n in range(first, last+1):
            code, title, mark = _columns(page[n])
            require(mark in SEASONS, "rotation notation changed")
            topic = None
            if code == "4559":
                topic = "sequence_analysis" if "Sequence Analysis" in title else "topological_data_analysis"
            rows[code] = {"course": _code(code), "topic": topic, "subject_group": subject,
                          "rotation_line": n, "notation": mark, "rotation": SEASONS[mark],
                          "rule_line": None, "edges": None, "proof_background": None}
        fields = _columns(page[header])[1:]
        for n in range(header+2, end+1):
            label, *values = _columns(page[n])
            code = label.split()[0]
            target = rows[code]
            require(target["rule_line"] is None, "duplicate prerequisite row")
            if code == "4559":
                require(target["topic"] == "sequence_analysis" and "Sequence Analysis" in label, "topic scope")
            edges = []
            for key, value in zip(fields, values, strict=True):
                if key == "PB":
                    require(value in {"*", ""}, "unexpected PB mark")
                    if value:
                        target["proof_background"] = True
                    continue
                if value:
                    require(value in MARKS, "unknown prerequisite mark")
                    edges.append({"course": _code(key), "kind": MARKS[value]})
            target.update(rule_line=n, edges=edges)
        yield from rows.values()


def prior_courses(rows, course, *, topic=None):
    """Follow only required matrix edges. PB is a predicate, not a forced course number."""
    lookup = defaultdict(list)
    for row in rows:
        lookup[row["course"]].append(row)
    seen, required, unlisted = set(), set(), set()
    proof = False

    def visit(label, selected=None):
        nonlocal proof
        choices = lookup[label]
        if selected is not None:
            choices = [p for p in choices if p["topic"] == selected]
            require(choices, "unknown topic")
        if not choices:
            unlisted.add(label)
            return
        require(len(choices) == 1, "select one topic")
        node = choices[0]
        if node["edges"] is None:
            unlisted.add(label)
            return
        if label in seen:
            return
        seen.add(label)
        proof |= node["proof_background"] is True
        for edge in node["edges"]:
            if edge["kind"] == "prerequisite":
                required.add(edge["course"])
                visit(edge["course"])
    require(course in lookup, "unknown target")
    visit(course, topic)
    require(course not in required, "unexpected cycle")
    return {"prior": sorted(required), "unlisted_rows": sorted(unlisted),
            "explicit_proof_flag_on_chain": proof}


def policies(pages):
    p, d, g = pages["policy"], pages["dmp"], pages["guide"]
    require("nine MATH courses" in p[22] and "At least 6" in p[30] and "up to two" in p[34].lower(), "policy")
    substitutions = dict(re.findall(r"(APMA \d{4}) for ((?:MATH|STAT) \d{4})", p[32]))
    require(len(substitutions) == 4, "APMA list")
    require("3.4" in d[20] and "B-" in d[20] and "4th year" in d[40] and "3 credits" in d[40], "DMP")
    require("at least two" in d[14] and "third year" in d[14], "DMP stage")
    require("comparable experience" in g[78] and "strongly recommended" in g[71], "preparation")
    return {
        "policy": {"lines": [22, 30, 32, 34], "major_gpa_course_count": 9, "math_prefix_minimum": 6,
                   "apma_for": substitutions, "apma_counts_toward_prefix": False,
                   "double_count_other_college_major_max": 2, "interdisciplinary_possible": 3},
        "dmp": {"status": "optional_track", "application": {"line": 14, "by_year": 3, "by_season": "spring",
                "declare_and_choose_concentration": True, "recommended_required_courses_done": 2,
                "letters": 2}, "courses": {"lines": [20, 34], "gpa_min": 3.4, "grade_min": "B-",
                "required": [re.search(r"MATH \d{4}", d[n])[0] for n in range(22, 31, 2)],
                "one_of": re.findall(r"MATH \d{4}", d[32]), "additional_electives_min": 2,
                "elective_level_min": 4000, "research": "MATH 4840", "approved_substitution_possible": True},
                "thesis": {"line": 40, "year": 4, "terms": [
                    {"season": "fall", "course": "MATH 4900", "units": 3},
                    {"season": "spring", "course": "MATH 4901", "units": 3}]}},
        "guide": {"lines": [10, 68, 70, 71, 72, 74, 78, 79, 127],
                  "proof_background": {"options": ["MATH 3000", "MATH 3310", "MATH 3354"],
                                       "or_comparable_experience": True, "explicit_flag_partial": True},
                  "preparation": {"recommended_without_proofs": "MATH 3000",
                                  "suggested_before": ["MATH 3310", "MATH 3354", "MATH 4000+"],
                                  "with_or_just_after": "MATH 2310", "formal_dependency": False},
                  "advanced_sequence": ["MATH 2315", "MATH 3315"],
                  "covers_much_of_not_equivalent_to": ["MATH 2310", "MATH 3250", "MATH 3351"]}}
