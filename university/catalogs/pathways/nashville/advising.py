"""Public guidance, including a forward-looking degree and an older non-degree comparison."""
from __future__ import annotations

import re

from ...verify import require
from . import source
from .peabody import expand


def ai(raw):
    from lxml import html
    doc = html.fromstring(raw)
    text = [" ".join(s.split()) for s in doc.xpath("//text()")]
    require("B.A. in AI Design and Practice" in text and "College of Connected Computing" in text, "program title")
    require(any(s.endswith("not available for enrollment until Fall 2027") for s in text), "changed enrollment")
    require("Calculus I, Statistics, Applied Linear Algebra" in text, "changed mathematics")
    blocks = {}
    for name in ("Mathematics", "AI Core", "Electives", "Capstone"):
        found = [m for t in text if (m := re.fullmatch(name+r" \((\d+) hours\)", t))]
        require(len(found) == 1, f"missing {name}")
        blocks[name] = int(found[0][1])
    return {"degree": "BA", "unit": "College of Connected Computing", "first_available": "fall_2027",
            "future_only": True, "calculated_total": sum(blocks.values()), "credits": blocks,
            "mathematics": ["calculus_I", "statistics", "applied_linear_algebra"], "url": source.AI}


def sequence(subject, *groups):
    return [expand(subject, g) for g in groups]


def premed():
    """Each option contains year bands, then each band offers alternative bundles of semester groups."""
    return {
        "url": source.PDFS["premed"], "page": 1, "edition": "2021-08-20",
        "advising_only": True, "program_id": None,
        "blocks": {
            "general": [sequence("CHEM", "1601 1601L", "1602 1602L")],
            "organic": [sequence("CHEM", "2221 2221L", "2222 2222L")],
            "organic_ap": [sequence("CHEM", "2211 2221L", "2212 2222L")],
            "biology": [sequence("BSCI", "1510 1510L", "1511 "+lab) for lab in ("1511L", "1512L")],
            "calculus": [[[code]] for code in expand("MATH", "1100 1200 1201 1300 1301 2200 2300")],
            "statistics": [[[code]] for code in ("MATH 1011", "MATH 2810", "BSCI 3270", "ECON 1500",
                           "PSY 2100", "PSY-PC 2110", "PSY-PC 2120", "SOC 2100", "BME 2400")],
            "biochemistry": [[["BSCI 2520"]]],
            "physics": [sequence("PHYS", "1501 1601L", "1502 1602L"),
                        sequence("PHYS", "1601 1601L", "1602 1602L"), sequence("PHYS", "1911", "1912")],
            "social": [[["PSY 1200"], [soc]] for soc in expand("SOC", "1010 1020 3301 3303 3304")]},
        "context": {"physics_options": ["life_science", "engineering", "physics_major"],
                    "MATH 2810": "engineering", "calculus": "ap_possible", "social_course_order_fixed": False,
                    "writing_terms_unplaced": 2, "additional_advanced_science_suggested_column": 3},
        "columns": [
            {"ap_retained": [], "y1": ["general"], "y2": ["organic", "calculus", "biology"],
             "y3": ["biochemistry", "physics"], "unplaced": ["social", "statistics"]},
            {"ap_retained": ["calculus"], "y1": ["general"], "y2": ["organic", "statistics", "biology"],
             "y3": ["biochemistry", "physics"], "unplaced": ["social"]},
            {"ap_retained": ["chemistry", "calculus"], "y1": ["organic_ap"], "y2": ["statistics", "biology"],
             "y3": ["biochemistry", "physics"], "unplaced": ["social"]}],
    }


def check_premed(page):
    data = premed()
    require("08/20/2021" in page.get_text(), "premed edition")
    grid = {}
    for x, y, _, _, s, *_ in page.get_text("blocks"):
        col = 0 if x < 260 else 1 if x < 510 else 2
        grid.setdefault((col, round(y)), []).append(s)
    for i, path in enumerate(data["columns"]):
        for k, y in (("general", 144), ("organic" if i < 2 else "organic_ap", 188),
                     ("calculus" if i == 0 else "statistics", 231), ("biology", 277),
                     ("biochemistry", 322), ("physics", 354), ("social", 425), ("statistics", 459)):
            if y == 144 and i == 2 or y == 459 and i != 0:
                continue
            text = " ".join(s for (col, top), rows in grid.items() if col == i and y <= top <= y+16 for s in rows)
            nums = set(re.findall(r"\d{4}L?", text))
            expected = {label.split()[1] for option in data["blocks"][k] for group in option for label in group}
            require(expected == nums, f"premed column {i+1} at {y}")
            if y < 400:
                year = next(t[1] for t in ("y1", "y2", "y3") if k in path[t])
                require(re.match(year+r"\s*(?:st|nd|rd) year", text), "premed band")
    return data
