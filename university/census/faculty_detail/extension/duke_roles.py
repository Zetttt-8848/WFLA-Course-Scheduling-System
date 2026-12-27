"""Duke CS UTA positions and Friday laboratory teaching commitments, kept term-specific."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime
import re
import time

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "duke_roles.json"
URLS = {
    "trinity": "https://trinity.duke.edu/undergraduate/academic-policies/undergrad-teaching-assistants",
    "roles": "https://cs.duke.edu/undergraduate/uta",
}
SYLLABUS = "https://courses.cs.duke.edu/fall26/compsci101/info.php"
CODES = "101 173 201 210D 216 230 250D 260 270 290 320D 330 334 342 345 350L 352 356 370 372 376 390".split()
SLOTS = [
    ("01L+02L", "10:05", "11:20", "French Sci 2237", 2),
    ("03L", "11:45", "13:00", "Bio Sci 155", 2),
    ("04L", "11:45", "13:00", "Bio Sci 154", 2),
    ("05L", "13:25", "14:40", "LSRC A156", 2),
    ("06L", "15:05", "16:20", "LSRC A156", 2),
]


def _clock(raw):
    return datetime.strptime(raw.lower(), "%I:%M%p").strftime("%H:%M")


def index_rows(text):
    """Read a redacted table: replace the fourth column by role counts before calling."""
    result = []
    for line in text.strip().splitlines():
        label, timing, room, n = (cell.strip() for cell in line.split("|"))
        check(re.fullmatch(r"\d\dL(?: and \d\dL)?", label) and n.isdigit(), "Label or count")
        hit = re.fullmatch(r"Fri (\d+:\d\d[ap]m)-(\d+:\d\d[ap]m)", timing)
        check(hit, "Timetable")
        result.append({"labels": label.split(" and "), "start": _clock(hit[1]), "end": _clock(hit[2]),
                       "day": "F", "room": room, "published_uta_assignments": int(n)})
    return result


def lab_index():
    return {"term": "Fall 2026", "course": "COMPSCI 101", "registered_lab_required": True,
            "timezone": "US Eastern", "lab_size": None, "actual_attendance": None,
            "meetings": index_rows(
                "01L and 02L | Fri 10:05am-11:20am | French Sci 2237 | 2\n"
                "03L | Fri 11:45am-1:00pm | Bio Sci 155 | 2\n"
                "04L | Fri 11:45am-1:00pm | Bio Sci 154 | 2\n"
                "05L | Fri 1:25pm-2:40pm | LSRC A156 | 2\n"
                "06L | Fri 3:05pm-4:20pm | LSRC A156 | 2")}


def extract(key, raw):
    from bs4 import BeautifulSoup

    page = BeautifulSoup(raw, "html.parser")
    text = " ".join(page.get_text(" ").split())
    if key == "trinity":
        check(all(t in text for t in (
            "Detailed UGTA Information", "Fall 2026",
            "Training is mandatory for all UGTAs", "at least once per semester",
            "Leading discussion sections during which no new material is presented",
            "Leading lab sections under the supervision of a lab manager/instructor of record",
            "Teach new content during unsupervised instruction",
            "Unacceptable Duties for Undergrad TAs",
        )), "Trinity role policy")
        return {"term": "Fall 2026", "training_required": True, "evaluations_min_per_semester": 1,
                "discussion_lead_new_material_permitted": False, "lab_lead_requires_supervision": True,
                "unsupervised_teaching_new_content_permitted": False}
    check(key == "roles" and "Courses that need UTAs for Spring 2027" in text, "Hiring term")
    records, ignored = [], 0
    for tr in page.select("table tr")[1:]:
        course, tasks, skills = [" ".join(c.get_text(" ").split()) for c in tr.select("td, th")]
        code = re.search(r"\b([1-9]\d\d[A-Z]?)\b", course)[1]
        if int(code[:3]) >= 500:
            ignored += 1
            continue
        tags = [k for k, pat in (
            ("office_hours", r"office hours"),
            ("recitation", r"\brecitations?\b"),
            ("discussion_section", r"discussion sections?"),
            ("teach_lab", r"teach a lab"),
            ("proctor", r"\bproctor"),
            ("weekly_meeting", r"weekly (staff )?meeting"),
        ) if re.search(pat, tasks, re.I)]
        row = {"code": code, "duties_published": tasks not in ("", "TBD"),
               "qualifications_published": skills not in ("", "TBD"),
               "selected_mentions": tags, "estimated_weekly_hours": None, "weekly_times": [],
               "staff_count": None}
        if code == "173":
            check("Wednesdays 6:30PM" in tasks and "or hold office hours" in tasks
                  and "Mon/Wed 4:40-5:55PM" in tasks and "a few times" in tasks, code)
            row["weekly_times"] = [
                {"kind": "screening_or_office_hours", "days": "W", "start": "18:30", "end": None},
                {"kind": "occasional_preferred_class", "days": "MW", "start": "16:40", "end": "17:55"},
            ]
        if code == "230":
            check("except for those enrolled in a class at the same time" in tasks, code)
            row["proctor_exception_for_class_conflict"] = True
        if code == "270":
            check("office hours (2 per week)" in tasks, code)
            row["office_hours_number_per_week"] = 2
        if code == "290":
            check("10:05-11:20 on Thursday" in tasks and "Evening office hours TBD" in tasks, code)
            row["weekly_times"] = [{"kind": "class_support", "days": "R", "start": "10:05",
                                    "end": "11:20", "meridiem": None}]
        if code == "390":
            hit = re.search(r"Estimated (\d+)-(\d+) hours/week", skills)
            check(hit and "necessary for new UTAs" in skills and "discussion section" in skills, code)
            row["new_uta_interview_required"] = True
            row["estimated_weekly_hours"] = list(map(int, hit.groups()))
        records.append(row)
    return {"term": "Spring 2027", "courses": records, "excluded_500_plus": ignored}


def collect():
    facts, sources = {}, {}
    for name, url in URLS.items():
        if sources:
            time.sleep(2)
        raw = get(url)
        facts[name] = extract(name, raw)
        sources[name] = source_record(url, raw, facts[name])
    facts["labs"] = lab_index()
    sources["labs"] = {"url": SYLLABUS, "source_type": "official_page_in_search_index",
                       "accessed_utc": "2026-12-26", "observed_sha256": None,
                       "selected_sha256": digest(facts["labs"])}
    return {"school_id": "duke.edu", "facts": facts, "sources": sources}

def _minutes(clock):
    t = datetime.strptime(clock, "%H:%M")
    return t.hour * 60 + t.minute


def _coverage(labs):
    labels, use, slots = set(), set(), defaultdict(int)
    role_minutes = contact_minutes = shifts = 0
    for item in labs["meetings"]:
        for code in item["labels"]:
            check(code not in labels, "Repeated lab label")
            labels.add(code)
        check(item["day"] == "F", "Day")
        start, end = map(_minutes, (item["start"], item["end"]))
        check(end > start, "Duration")
        q = item["published_uta_assignments"]
        check(type(q) is int and q > 0, "Missing assignment information")
        contact_minutes += end - start
        role_minutes += q * (end - start)
        shifts += q
        for minute in range(start, end):
            key = (item["room"], minute)
            check(key not in use, "Duplicate room or co-scheduled labels counted twice")
            use.add(key)
            slots[minute] += q
    return {"term": "Fall 2026 COMPSCI 101", "registration_labels": len(labels),
            "distinct_meetings": len(labs["meetings"]), "room_minutes": contact_minutes,
            "scheduled_uta_assignments": shifts, "scheduled_uta_minutes": role_minutes,
            "peak_simultaneous_uta_roles": max(slots.values())}


def validate(d):
    check(d["school_id"] == "duke.edu", "School")
    facts = d["facts"]
    check(set(facts) == set(d["sources"]) == {"labs", "roles", "trinity"}, "Scope")
    for name, url in {**URLS, "labs": SYLLABUS}.items():
        src = d["sources"][name]
        check(src["url"] == url and src["selected_sha256"] == digest(facts[name]), name)
    src = d["sources"]["labs"]
    check(src["observed_sha256"] is None and src["source_type"] == "official_page_in_search_index",
          "Indexed-only syllabus")
    labs = facts["labs"]
    check(labs == lab_index() and [
        ("+".join(t["labels"]), t["start"], t["end"], t["room"], t["published_uta_assignments"])
        for t in labs["meetings"]] == SLOTS, "101 source rows")
    report = _coverage(labs)
    check(report["scheduled_uta_minutes"] == 750 and report["peak_simultaneous_uta_roles"] == 4,
          "Scheduled workloads")
    p = facts["trinity"]
    check(p["term"] == "Fall 2026" and p["training_required"] and p["evaluations_min_per_semester"] == 1
          and p["lab_lead_requires_supervision"] and not p["unsupervised_teaching_new_content_permitted"]
          and not p["discussion_lead_new_material_permitted"], "Role bounds")
    roles = facts["roles"]
    rows = roles["courses"]
    check(roles["term"] == "Spring 2027" and roles["excluded_500_plus"] == 5
          and [r["code"] for r in rows] == CODES, "Hiring scope")
    by = {r["code"]: r for r in rows}
    check([r["code"] for r in rows if not r["duties_published"]] == ["320D", "350L", "376"],
          "Unknown duty descriptions")
    check([r["code"] for r in rows if r["weekly_times"]] == ["173", "290"]
          and by["290"]["weekly_times"][0]["meridiem"] is None
          and by["173"]["weekly_times"][0]["end"] is None, "Timing scope")
    check([r["code"] for r in rows if r["estimated_weekly_hours"]] == ["390"]
          and by["390"]["estimated_weekly_hours"] == [6, 8] and by["390"]["new_uta_interview_required"]
          and by["230"]["proctor_exception_for_class_conflict"]
          and all(r["staff_count"] is None for r in rows), "Do not infer positions or load")
    return [report, {"term": "Spring 2027 COMPSCI UTA notices", "course_rows": len(rows),
                     "duties_published": sum(r["duties_published"] for r in rows),
                     "with_specific_times": 2, "with_total_weekly_hours": 1}]


def lab_rows():
    d = read(FILE)
    validate(d)
    labels = d["facts"]["labs"]
    for item in labels["meetings"]:
        yield {"school_id": "duke.edu", "term": labels["term"], "course": labels["course"],
               "registration_requires_one_lab": True, "source": SYLLABUS,
               "evidence": "official_page_in_search_index", **item}


def recruitment_rows():
    d = read(FILE)
    validate(d)
    for item in d["facts"]["roles"]["courses"]:
        yield {"school_id": "duke.edu", "term": d["facts"]["roles"]["term"],
               "source": URLS["roles"], **item}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "duke_cs_uta_assignments", FILE,
                        "秋季实验时刻据校方公开索引，岗位人次未经人员去重。春季仅招聘条件，未证实到岗人数和实际工时。")


if __name__ == "__main__":
    cli(FILE, validate, collect)
