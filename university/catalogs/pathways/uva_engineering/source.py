"""Parse public university guidance fragments and field-check chart transcriptions."""
from __future__ import annotations

import re

from ...model import read_rows
from ...verify import require


URLS = {
    "ae2029": "https://engineering.virginia.edu/sites/default/files/_common/departments-programs/mae/curricula_policies/AE%20UG%20Curriculum%202029%202.pdf",
    "me2029": "https://engineering.virginia.edu/sites/default/files/_common/departments-programs/mae/ME_UG_Curriculum_2029.pdf",
    "ae": "https://engineering.virginia.edu/department/mechanical-and-aerospace-engineering/academics/aerospace-engineering-undergraduate-program/bs-aerospace-engineering",
    "me": "https://engineering.virginia.edu/department/mechanical-and-aerospace-engineering/academics/mechanical-engineering-undergraduate-program/bs-mechanical-engineering",
    "es": "https://engineering.virginia.edu/undergraduate-study/future-undergrads/special-academic-programs/engineering-science",
    "entry": "https://engineering.virginia.edu/undergraduate-study/current-undergrads/new-students/summer-advising-and-enrollment",
    "ce": "https://engineering.virginia.edu/department/civil-and-environmental-engineering/academics/undergraduate-programs/bs-civil-engineering",
    "mse": "https://engineering.virginia.edu/department/materials-science-and-engineering/academics/undergraduate-programs/bs-materials-science-and-engineering",
    "mselegacy": "https://engineering.virginia.edu/sites/default/files/MSE%20Curriculum%20Guide%20%28for%20web%29.pdf",
    "ee": "https://engineering.virginia.edu/department/electrical-and-computer-engineering/academics/undergraduate-programs/bs-electrical-engineering",
    "eechart": "https://engineering.virginia.edu/sites/default/files/_common/departments-programs/ece/EE_BS_Flowchart_with_course_names.pdf",
    "coe": "https://engineering.virginia.edu/offices-programs/computer-engineering-program/academics/undergraduate-program/bs-computer-engineering",
    "cs": "https://engineering.virginia.edu/department/computer-science/academics/undergraduate-programs/bs-computer-science",
    "bme": "https://engineering.virginia.edu/sites/default/files/users/user2031/B.S.%20BME%20Curriculum%20Map%20%28Fall%202025%20and%20beyond%29.pdf",
    "sys": "https://engineering.virginia.edu/sites/default/files/_common/departments-programs/sys/SE%20Plan%20of%20Study%20-%20Class%20of%202030_rev092226.pdf",
    "sysug": "https://engineering.virginia.edu/department/systems-and-information-engineering/academics/undergraduate-programs/current-undergrads/curriculum-class-2029-and"
}
NAMES = {"ae": "Aerospace Engineering", "me": "Mechanical Engineering", "es": "Engineering Science",
         "ce": "Civil Engineering", "mse": "Materials Science and Engineering", "ee": "Electrical Engineering",
         "coe": "Computer Engineering", "cs": "Computer Science", "bme": "Biomedical Engineering",
         "sys": "Systems Engineering"}
DOCS = {
    "ae2029": ("class_2029", "2025-04-02", "pp.1–2"),
    "me2029": ("class_2029", "2025-10-29", "pp.1–2"),
    "sys": ("class_2030_on", "2026-09-22", "p.1"),
    "sysug": ("class_2029_on", None, "Curriculum Structure, Overview of Focal Paths"),
    "mselegacy": ("historical", "2023-08", "pp.2–7"),
    "eechart": ("undated_conflicts_with_degree_page", None, "p.1"),
    "bme": ("from_fall_2025", None, "p.1"),
    "entry": ("undated", None, "First Year Courses"),
}
CODE = re.compile(r"\b([A-Z]{2,4})\s?(\d{3}[\dX])\b")
MAE = {"ae2029", "me2029"}
CREDITS = re.compile(r"Credits: (\d+)")


def read_index(raw):
    entries = read_rows(raw)
    require(len(entries) == len(URLS) and {k for k, _ in entries} == URLS.keys(), "source set")
    pages = {}
    for key, doc in entries:
        require(doc["url"] == URLS[key], "source redirect")
        lines = {i: " ".join(t.split()) for i, _, t in doc["rows"]}
        require(len(lines) == len(doc["rows"]), "duplicate source lines")
        pages[key] = lines
    return pages


def sources(pages, reviewed):
    for key, url in URLS.items():
        cohort, date, locator = DOCS.get(key, ("undated", None, NAMES.get(key)))
        yield {"key": key, "url": url, "cohort": cohort, "document_date": date,
               "locator": locator, "lines": [min(pages[key]), max(pages[key])],
               "reviewed": reviewed, "source_sha256": None, "reason": "public_index_no_original_bytes"}


def course(s):
    match = CODE.fullmatch(s.upper())
    require(match, f"unexpected label {s}")
    return " ".join(match.groups())


def term(ordinal, items, *, year=None, season=None, units=None, physical=None):
    require(items, "missing items")
    return {"ordinal": ordinal, "year": year, "season": season, "physical_column": physical,
            "printed_units": units, "items": [{"slot": i, **s} for i, s in enumerate(items, 1)]}


def slot(lines, *codes, units=None, category=None, labels=None, choices=None):
    """A choice is an OR of bundles. Codes in the same bundle must stay together."""
    require(not (codes and choices), "either choice or codes")
    options = choices or ([list(codes)] if codes else [])
    labels = labels or []
    kinds = ("course" if len(codes) == 1 else "bundle") if codes else (
        "one_of" if choices else "family" if labels else "open")
    return {"lines": [lines] if isinstance(lines, int) else lines, "kind": kinds,
            "codes": list(dict.fromkeys(c for group in options for c in group)),
            "choices": options, "labels": labels, "category": category,
            "units": [units, units] if units is not None else None}


def _mse_cell(n, text):
    cell = text.removeprefix("o ").split(":")[0].split("(")[0].strip()
    if cell.lower() == "cs 111x":
        return slot(n, labels=["CS 111X"])
    if " & " in cell:
        first, second = cell.split(" & ")
        return slot(n, course(first), course(first.split()[0]+second))
    if CODE.fullmatch(cell):
        return slot(n, course(cell))
    require(re.fullmatch(r"(?:Math/Science|Engineering|MSE|Technical|HSS|Unrestricted) (?:Elective|Capstone)(?: [1-5])?", cell),
            f"unparsed MSE cell {cell}")
    return slot(n, category=cell.lower().replace("/", "_").replace(" ", "_"))


def mse_plans(page):
    """Columns are read separately. A 5th/7th or 6th/8th pair is one movable position."""
    require("August 2023" in page[243] and "Transfer Majors" in page[240], "MSE guide version")
    for start, end, route, physical_page in ((70, 120, "later_2090", 3), (123, 173, "early_2090", 4),
                                            (176, 203, "transfer", 5)):
        terms = []
        for n in range(start, end+1):
            txt = page[n]
            m = re.search(r"(Fall|Spring)/(\d)(?:st|nd|rd|th) semester \((\d+) credits\)", txt)
            if m:
                terms.append({"ordinal": int(m[2]), "season": m[1].lower(), "units": int(m[3]), "items": []})
            elif txt.startswith("o "):
                cell = _mse_cell(n, txt)
                if n in (180, 186, 193, 200):
                    cell["shared_slot"] = "mse_1" if n in (180, 193) else "mse_3"
                    cell["phase"] = "initial" if n in (180, 186) else "if_deferred"
                terms[-1]["items"].append(cell)
        require([t["ordinal"] for t in terms] == list(range(5 if route == "transfer" else 1, 9)), "MSE terms")
        yield {"key": "mse", "source": "mselegacy", "route": route, "page": physical_page,
               "basis": "ordinal_season", "unit_scope": "printed_term_only",
               "terms": [term(**t) for t in terms]}


def courses(page, start, end):
    return [" ".join(match) for i in range(start, end+1) if i in page for match in CODE.findall(page[i])]


def credited(page, start, end):
    found = {}
    for n in range(start, end+1):
        s = page[n]
        c = courses(page, n, n)
        units = CREDITS.search(s)
        require(c and units, f"review credits L{n}")
        found[c[0]] = int(units[1])
    return found


def verify_labels(page, table):
    """Check the code against the line(s) assigned by visual inspection of each PDF cell."""
    for t in table["terms"]:
        for item in t["items"]:
            text = " ".join(page[n] for n in item["lines"]).upper().replace(" ", "")
            for code in item["codes"]+item["labels"]:
                if code.replace(" ", "") not in text:
                    require((code == "CHEM 1411" and "1410/11" in text)
                            or (code == "PHYS 2419" and "2415AND2419" in text)
                            or (code == "APMA 3110" and "APMA3100OR3110" in text)
                            or (code.startswith("MAE ") and code[-4:] in text and 65 in item["lines"]),
                            f"check {code} in {table['source']} {item['lines']}")


def extract(raw):
    from . import charts, requirements

    pages = read_index(raw)
    plans = [*charts.numeric(pages), charts.ee(pages["eechart"]), charts.bme(pages["bme"]),
             *mse_plans(pages["mselegacy"])]
    return plans, requirements.rules(pages), pages
