"""A&S website evidence. Never publish article prose or staff details."""
from __future__ import annotations

import re

from ...plans.collect import candidates
from ...plans.parse import text
from ...verify import require
from .locators import LOCATORS

SCHOOL = "vanderbilt.edu"
ROOT = "https://as.vanderbilt.edu/"
INDEX = ROOT + "undergraduate-programs/majors-minors/"
AXLE = ROOT + "resources/undergraduate/axle/"
BCB = "Biochemistry and Chemical Biology"
ECON = "Economics"
PPS = "Public Policy Studies"
TRACKS = {s: ROOT + "biochemistry-chemical-biology/" + s + "-track/"
          for s in ("biochemistry", "chemical-biology")}
LEGACY = {
    "biology": ROOT + "biological-sciences/major-minor-legacy/",
    "earth": ROOT + "earth-environmental-sciences/major-in-earth-and-environmental-sciences-declared-before-fall-2025/",
    "chemistry": ROOT + "chemistry/chemistry-major-declared-before-fall-2025/"}
REDIRECTS = {
    "https://www.vanderbilt.edu/arts/undergraduate-program-in-studio-art/": ROOT + "art/major-and-minor/",
    "https://www.vanderbilt.edu/chemistry/undergraduate.php": ROOT + "chemistry/major-minor/"}
LABEL = re.compile(r"\b([A-Z]{2,7}(?:-[A-Z]{2,5})?|Math|Chemistry|ChBE|Sociology)\s*(\d{4}[A-Z]{0,2})\b")
PREFIX = {"Chemistry": "CHEM", "Sociology": "SOC"}
ADMISSIONS = {"Biological Sciences": "BA", "Integrative Biology": "BS", "Molecular and Cellular Biology": "BS"}


def article(raw):
    from lxml import html

    result = html.fromstring(raw.decode("utf-8")).xpath('//article[contains(@class,"primary-content")]|//main')
    require(len(result) == 1, "inconsistent page scope")
    return result[0]


def indexed():
    return {p["name"].split(" (in partnership")[0]: p for p in candidates(SCHOOL)
            if p["name"].split(" (in partnership")[0] in LOCATORS}


def url(p):
    raw = p["url"].split("#")[0]
    target = REDIRECTS.get(raw, raw)
    require(target.startswith(ROOT), "external link")
    return target


def sections(root):
    """H2 regions in DOM order. Each top-level list item or paragraph contributes once."""
    n, grouped = 0, {}
    tags = ("p", "li", "h2", "h3", "h4", "h5", "h6", "td", "th", "a")
    for el in root.iter():
        if el.tag == "h2" and text(el) != "On this page":
            n += 1
            grouped[n] = []
        if n and el.tag in tags and not any(a.tag in tags[:-1] for a in el.iterancestors()):
            value = text(el)
            if value:
                grouped[n].append(value)
    return {k: " ".join(v) for k, v in grouped.items()}


def labels(raw):
    # These are references, not asserted offerings or compulsory courses.
    output = []
    for match in LABEL.finditer(raw):
        subject, number = match.groups()
        tail = raw[match.end():match.end() + 19].lower()
        before = raw[max(0, match.start() - 14):match.start()].lower()
        if (subject in {"FALL", "SPRING"} or re.match(r"[\s\-–]+level\b|\s*(?:\+|or above|and above)", tail)
                or re.search(r"(?:above|below|higher than)\s*$", before)):
            continue
        ref = PREFIX.get(subject, subject.upper()) + " " + number
        if ref not in output:
            output.append(ref)
    return output


def split(raw, markers):
    offsets = [raw.index(t) for t in markers] + [len(raw)]
    require(offsets == sorted(offsets), "variant order")
    return [raw[a:b] for a, b in zip(offsets, offsets[1:])]


def region(name, root):
    headings, _ = LOCATORS[name]
    chunks = sections(root)
    return " ".join(chunks[k] for k in headings)


def variants(name, content):
    result = []

    def add(track, s, hours, *, degree=None, cohort=None, scope="major", note=None):
        if hours is not None:
            qty = list(hours) if isinstance(hours, tuple) else [hours, hours]
            require(all(re.search(rf"\b{n}\b", s) for n in qty), "missing quantity " + name)
        else:
            qty = None
        result.append({"track": track, "degree": degree, "cohort": cohort, "hour_scope": scope,
                       "hours": qty, "labels": labels(s), "note": note})

    if name == BCB:
        early, late = split(content, ["Requirements-BA", "Requirements-BS"])
        require("prior to Fall 2025" in early and "Fall 2025 or later" in late, "BCB date")
        add("biochemistry_or_chemical_biology", early, 32, degree="BA", cohort="declared_before_2025_fall",
            scope="beyond_basic_science_math")
        add("single_bs", late, 40, degree="BS", cohort="declared_from_2025_fall", scope="beyond_basic_science_math")
    elif name in ADMISSIONS:
        add(None, content, 30, degree=ADMISSIONS[name], scope="bsci_only", note="pre_2025_options_separate")
    elif name == "Chemistry":
        require("declared Fall 2025 or after" in content, "chemistry date")
        add(None, content, 40, degree="BA/BS", cohort="declared_from_2025_fall", scope="excluding_27_prereq",
            note="BA_allows_6_approved_non_department")
    elif name == "Climate and Environmental Studies":
        one, two = split(content, ["Major in Climate Studies", "Major in Climate and"])
        require("prior to Fall 2026" in one and "Fall 2026 and later" in two, "climate date")
        add("climate_studies", one, 30, cohort="declared_before_2026_fall")
        add("climate_environment", two, 30, cohort="declared_from_2026_fall")
    elif name == PPS:
        one, two = split(content, ["Major in Public Policy Studies (prior", "Major in Public Policy Studies (after"])
        require("prior to Fall 2026" in one and "Beginning in Fall 2026" in two, "policy date")
        add("prior", one, None, cohort="before_2026_fall")
        add("revised", two, 30, cohort="2026_fall_boundary_review", scope="excluding_12_prereq",
            note="heading_after_fall_2026_body_beginning_fall_2026")
    elif name in {"Physics", "Earth and Environmental Sciences", "Psychology"}:
        bounds = {"Physics": ((31, 32), (40, 41)), "Earth and Environmental Sciences": (36, 37),
                  "Psychology": (30, 33)}
        marks = {"Physics": ["B.A. in Physics", "B.S. in Physics"],
                 "Earth and Environmental Sciences": ["B.A. in Earth", "B.S in Earth"],
                 "Psychology": ["1. Bachelor of Arts", "2. Bachelor of Science"]}
        for s, hours, degree in zip(split(content, marks[name]), bounds[name], ("BA", "BS")):
            add(None, s, hours, degree=degree,
                note="pre_2025_options_separate" if name.startswith("Earth") else None)
    elif name == "English":
        names = ["Literary Studies", "Creative Writing", "Specialized Critical Studies"]
        for track, s in zip(names, split(content, ["Program " + ("I" * j) + ":" for j in (1, 2, 3)])):
            add(track, s, None)
    elif name == "Mathematics":
        tracks = split(content, [f"Program {n} (" for n in ("I", "II", "III", "IV")])
        for s, track, degree, amt in zip(tracks, ("standard", "applied", "science", "honors"),
                                        ("BA", "BA", "BS", "BA/BS"), (32, 29, 35, 38)):
            add(track, s, amt, degree=degree, scope="mathematics_only")
    elif name == "Sociology":
        require("Total Hours 33 36 18" in content, "major table order")
        for track, h in (("standard", 33), ("honors", 36)):
            add(track, content, h, note="shared_reference_table")
    elif name == ECON:
        major = content.split("Economics and History Major Requirements")[0]
        require("Total Hours 33 21" in major, "economics table")
        add(None, major, 33, degree="BS", note="aligned_to_major_column")
    else:
        hours = LOCATORS[name][1]
        add(None, content, hours, degree="BS" if name == "Neuroscience" else None)
    return result


def profile(name, program, raw):
    root = article(raw)
    grouped = variants(name, region(name, root))
    return {"program_id": program["program_id"], "name": name, "url": url(program),
            "directory_url": program["url"], "h2": LOCATORS[name][0], "variants": grouped}


def listed(page):
    return any(len(v["labels"]) >= 2 for v in page["variants"])


def historical(key, root):
    require("Fall 2025" in text(root), "missing date")
    rows = sections(root)
    if key == "earth":
        require("after Fall 2023 and before Fall 2025" in rows[1] and "before Fall 2023" in rows[2],
                "historical headings")
        return [{"h2": [1], "declared": "after_2023_fall_before_2025_fall", "labels": labels(rows[1])},
                {"h2": [2], "declared": "before_2023_fall", "labels": labels(rows[2])}]
    return [{"h2": list(rows), "declared": "before_2025_fall",
             "labels": labels(" ".join(rows.values())), "joint_page": key == "biology"}]
