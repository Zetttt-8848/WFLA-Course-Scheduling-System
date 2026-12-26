"""Cornell Duffield Earth and Climate Sciences B.S. overview. Advisory screening only."""
from itertools import combinations
from pathlib import Path

from .parse import LABEL
from ...model import read_json
from ...verify import require

URL = "https://www.duffield.cornell.edu/eas/degree/earth-climate-sciences-bs-requirements/"
ENGINEERING = "cornell.edu/p/bd4e137278f17fd3480b"
AGRICULTURE = "cornell.edu/p/d52a604b7f0ece1082f5"
FILE = Path(__file__).with_name("earth.json")
OVERVIEW = {
    "source": URL, "term": "undated", "locator": "Eligibility and Academic Standards through Concentrations",
    "scope": "department_overview_consult_college_handbook",
    "affiliation": {"all_cornell_min": "C-", "cumulative_gpa": ">=2.3", "retake": "higher"},
    "good_standing": {"min_passing_credits_per_semester": 12, "cumulative_gpa": ">2.3", "min_grade": "C-"},
    "foundations": [
        [["MATH 1910"]], [["MATH 1920"]], [["PHYS 2207"], ["PHYS 1112"]], [["PHYS 2208"], ["PHYS 2213"]],
        [["CHEM 2070", "CHEM 2071"], ["CHEM 2090"]],
        [["CHEM 2080", "CHEM 2081"], ["CHEM 1570"], ["PHYS 2214"]],
    ],
    "introduction": {"codes": ["EAS 2250", "ENGRD 2250"], "second_requires_extra_approved_elective": True},
    "recommended": {"code": "EAS 1400", "credits": 1, "stage": "major_start"},
    "biology_one_of": ["BIOG 1140", "BIOG 1440", "BIOEE 1610", "BIOEE 1780", "BIOMG 1350",
                       "BIOSM 1610", "BIOSM 1780"],
    "other_approved_course": {"general": ["math", "statistics", "computer_science", "natural_science"],
                              "CALS": ["biology"]},
    "field_credit_floor": 3, "field_options_incomplete": True,
    "printed_counts": {"core": 3, "concentration": 5, "field": 1},
    "printed_level_floor": 3000, "detailed_core_cells_per_track": 4,
}


def tracks():
    """Reconcile each detailed menu with the common guidance, without correcting discrepancies."""
    seen = set()
    for t in read_json(FILE):
        require(t["name"] not in seen, "duplicate concentration")
        seen.add(t["name"])
        required = {c for _, codes in t["required"] for c in codes}
        observed, held, available = set(), [], []
        for line, codes in t["required"] + t["menu"] + t["field_examples"]:
            require(type(line) is int and line >= 430 and all(LABEL.fullmatch(c) for c in codes), "Earth list")
        require(len(required) == OVERVIEW["detailed_core_cells_per_track"] and "EAS 2250" in required,
                "core positions")
        for line, codes in t["menu"]:
            reasons = []
            if len(codes) != 1:
                reasons.append("shared_heading")
            if required.intersection(codes):
                reasons.append("also_core")
            if observed.intersection(codes):
                reasons.append("duplicate")
            if any(int(c.split()[1]) < OVERVIEW["printed_level_floor"] for c in codes):
                reasons.append("below_printed_floor")
            observed.update(codes)
            if reasons:
                held.append([line, codes, reasons])
            else:
                available.append(codes[0])
        yield {**t, "url": URL, "held": held, "screened": available}


def menu_options(track):
    """Possible five-label subsets under a conservative screen. No department approval is implied."""
    by_name = {t["name"]: t for t in tracks()}
    require(track in by_name, "concentration")
    yield from combinations(by_name[track]["screened"], OVERVIEW["printed_counts"]["concentration"])
