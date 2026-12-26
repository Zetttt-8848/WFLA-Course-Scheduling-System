"""Read independently whitelisted official page fragments."""
from __future__ import annotations

from ...model import read_rows
from ...verify import require
from . import curriculum, schedule

URLS = {
    "snapshot": "https://math.virginia.edu/schedule/",
    "schedule": "https://hooslist.virginia.edu/1272/Group/Mathematics",
    "guide": "https://math.virginia.edu/undergraduate/docs/MathMajorCourseGuide_Fall25_version.html",
    "policy": "https://math.virginia.edu/undergraduate/policies/",
    "dmp": "https://math.virginia.edu/content/distinguished-major-program-dmp/",
    "fall": "https://hooslist.virginia.edu/1268/Group/Mathematics",
    "level": "https://registrar.virginia.edu/faculty-staff/course-numbering-scheme"
}
TERMS = {"fall": "2026_fall", "schedule": "2027_spring"}
LOCATORS = {
    "snapshot": ("2027_spring", "Mathematics class schedule and evening special sessions"),
    "schedule": ("2027_spring", "Spring 2027 Mathematics Class Schedule"),
    "fall": ("2026_fall", "Fall 2026 Mathematics Class Schedule"),
    "guide": ("fall25_filename", "Tables 1–2 and notes on preparation"),
    "policy": (None, "Policies FAQ"),
    "dmp": (None, "Application process, courses and distinguished major thesis"),
    "level": (None, "Course numbering scheme")}


def read_index(paths):
    records = [row for path in paths for row in read_rows(path)]
    require(len(records) == len(URLS) and {k for k, _ in records} == URLS.keys(), "incomplete index")
    pages = {}
    for key, doc in records:
        require(doc["url"] == URLS[key], "source redirect")
        pages[key] = {n: " ".join(t.split()) for n, _, t in doc["rows"]}
        require(len(pages[key]) == len(doc["rows"]), "duplicate locator")
    require("below 5000 are undergraduate" in pages["level"][9], "undergraduate level")
    return pages


def extract(paths, reviewed):
    pages = read_index(paths)
    docs = [{"key": k, "url": url, "term": LOCATORS[k][0], "locator": LOCATORS[k][1],
             "line_range": [min(pages[k]), max(pages[k])], "reviewed": reviewed,
             "source_sha256": None, "reason": "public_index_no_original_bytes"} for k, url in URLS.items()]
    rows, independent = [], {}
    for key, term in TERMS.items():
        sections, counts = schedule.roster(pages[key], key, term)
        rows.extend(sections)
        independent[term] = counts
    spring = [r for r in rows if r["term"] == "2027_spring"]
    detailed, nights = schedule.snapshot(pages["snapshot"])
    brief = {"regular_and_night_counts": schedule.crosscheck(spring, detailed, nights),
             "as_of": "2026-12-21T15:07:00-05:00", "source": "snapshot", "special_sessions": nights}
    guide = {"policy": curriculum.policies(pages), "courses": list(curriculum.courses(pages["guide"]))}
    return docs, rows, guide, {"independent_counts": independent, "department_reconciliation": brief}
