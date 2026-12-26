"""Date-aligned links from Brown CS teaching role notices to published undergraduate CS CRNs."""
from __future__ import annotations

from collections import Counter
import re
from time import sleep

from university.policies import brown
from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "brown_roles.json"
TERM = "2026-fall"
ROLES = {"uta": "UTAs", "hta": "HTAs", "joint": "joint UTA/STAs"}
BASE = "https://cs.brown.edu/courses/ta/hiring/"
URLS = {
    "uta": BASE + "courses-hiring-utas/",
    "hta": BASE + "courses-hiring-htas/",
    "joint": BASE + "courses-hiring-stas/",
    "eligibility": BASE,
    "joint_work": "https://responsible.cs.brown.edu/sta-program.html",
    "uta_work": "https://cs.brown.edu/courses/ta/pubs/uta-missive.html",
}


def unpack(label):
    check(re.fullmatch(r"cs[01]\d{3}[A-Z]?(?:/[01]\d{3}[A-Z]?)*", label), "Unsupported course key")
    return tuple("CSCI" + s[:4] + ("-" + s[4:] if len(s) > 4 else "") for s in label[2:].split("/"))


def extract(role, raw):
    from bs4 import BeautifulSoup

    page = BeautifulSoup(raw, "html.parser")
    text = " ".join(page.get_text(" ").split())
    if role == "joint_work":
        hit = re.search(r"Joint UTA-STAs can work up to (\d+) hours per week", text)
        check(hit and "about half their time on UTA work and half" in text, "Joint role changed")
        return {"term": None, "weekly_hours_up_to": int(hit[1]), "expected_uta_share": "about_half"}
    if role == "uta_work":
        hit = re.search(r"no more than (\d+) hours a week once the semester begins", text)
        check(hit and "Most UTAs hold two or more office hours a week" in text and
              "more than 10 hours and you are TAing for pay" in text, "UTA workload change")
        return {"term": None, "weekly_hours_guidance_max": int(hit[1]),
                "typical_min_office_hours": 2, "excess_actual_hours_possible": True}
    if role == "eligibility":
        check("All undergraduate and Masters students are eligible to apply" in text
              and "PhD students are not eligible for HTA / UTA / STA positions" in text, "Application scope")
        return {"term": None, "scope": "HTA / UTA / STA applications",
                "applicants": ["undergraduate", "masters"], "phd_eligible": False}
    check("courses hiring " + ROLES[role] + " for the Fall 2026 semester" in text,
          "Role or semester changed")
    items = []
    for li in page.select("li"):
        label = " ".join(li.get_text(" ").split())
        if not re.match(r"(?i)cs(?:ci)?\s*\d", label):
            continue
        m = re.match(r"(cs\d{4}[A-Z]?(?:/\d{4}[A-Z]?)*) - ", label)
        check(m, "Unrecognized recruitment notice")
        check(all(token[0] in "012" for token in m[1][2:].split("/")), "Unexpected course level")
        if m[1][2] == "2":
            check("/" not in m[1], "Inspect cross-listed graduate label")
        items.append(m[1])
    check(items and len(set(items)) == len(items), "Missing or duplicate notice")
    return {"term": TERM, "role": ROLES[role], "notice_count": len(items),
            "excluded_graduate_only": sum(label[2] == "2" for label in items),
            "labels": sorted(label for label in items if label[2] in "01")}


def current_lectures():
    out = {}
    for row in brown.meetings():
        check(row["term"] == TERM and row["school_id"] == "brown.edu", "Wrong catalog")
        if row["level_band"] == "graduate":
            continue
        check(row["course"] not in out, "Non-unique course, inspect sections before linking")
        out[row["course"]] = {k: row[k] for k in (
            "crn", "section_max", "level_band", "source", "retrieved", "days", "start", "end")}
    return out


def collect():
    facts, sources = {}, {}
    for role, url in URLS.items():
        if sources:
            sleep(2)
        raw = get(url)
        facts[role] = extract(role, raw)
        sources[role] = source_record(url, raw, facts[role])
    return {"school_id": "brown.edu", "term": TERM, "facts": facts, "sources": sources,
            "course_reference_sha256": digest(current_lectures())}


def _links(d, lookup):
    for role in ROLES:
        for label in d["facts"][role]["labels"]:
            yield {"school_id": "brown.edu", "term": TERM, "role": role,
                   "label": label, "source": URLS[role], "staff_count": None,
                   "course_links": [{"course": c, "lecture": lookup.get(c)} for c in unpack(label)]}

def validate(d):
    check(d["school_id"] == "brown.edu" and d["term"] == TERM, "School or term")
    catalog = current_lectures()
    check(len(catalog) == len({r["crn"] for r in catalog.values()}) == 42 and
          digest(catalog) == d["course_reference_sha256"], "Changed published timetable")
    facts = d["facts"]
    check(set(d["sources"]) == set(facts) == set(URLS), "Page list")
    for name, url in URLS.items():
        src = d["sources"][name]
        check(src["url"] == url and src["selected_sha256"] == digest(facts[name]), name)
    check(facts["eligibility"] == {"term": None, "scope": "HTA / UTA / STA applications",
                                  "applicants": ["undergraduate", "masters"], "phd_eligible": False},
          "Application scope")
    check(facts["uta_work"] == {"term": None, "weekly_hours_guidance_max": 10,
                              "typical_min_office_hours": 2, "excess_actual_hours_possible": True},
          "UTA guidance")
    check(facts["joint_work"] == {"term": None, "weekly_hours_up_to": 15, "expected_uta_share": "about_half"},
          "Joint guidance")
    active = {}
    stats = []
    for key, counts in (("uta", (37, 4, 33, 35, 10)), ("hta", (41, 5, 36, 39, 10)),
                        ("joint", (9, 0, 9, 9, 7))):
        r = facts[key]
        labels = r["labels"]
        check(r["term"] == TERM and r["role"] == ROLES[key] and labels == sorted(set(labels)), key)
        codes = [code for label in labels for code in unpack(label)]
        check(len(codes) == len(set(codes)) and set(codes) <= set(catalog), key)
        ug = sum(catalog[c]["level_band"] == "undergraduate" for c in codes)
        check((r["notice_count"], r["excluded_graduate_only"], len(labels), len(codes), ug) == counts, key)
        check(r["notice_count"] - r["excluded_graduate_only"] == len(labels), "Lost notices")
        active[key] = set(codes)
        stats.append({"term": "Fall 2026 " + ROLES[key], "notices_in_scope": len(labels),
                      "linked_course_codes": len(codes), "undergraduate_codes": ug,
                      "mixed_level_codes": len(codes) - ug, "unlisted_codes": len(catalog) - len(codes)})
    check(active["joint"] < active["uta"] < active["hta"] and
          set(catalog) - active["hta"] == {"CSCI0111-E", "CSCI1690", "CSCI1953-C"}, "Unexpected coverage")
    return stats


def notices():
    """One row per course label and recruitment stream, including shared labels."""
    d = read(FILE)
    validate(d)
    yield from _links(d, current_lectures())


def by_crn():
    """One row per in-scope timetable entry. None denotes no explicit code match."""
    d = read(FILE)
    validate(d)
    lookup = current_lectures()
    links = {key: {} for key in lookup}
    for item in _links(d, lookup):
        for row in item["course_links"]:
            links[row["course"]][item["role"]] = item["label"]
    for course, row in sorted(lookup.items()):
        yield {"school_id": "brown.edu", "term": TERM, "course": course, **row,
               "hiring_labels": {k: links[course].get(k) for k in ROLES},
               "confirmed_assignments": None, "available_hours": None}


def coverage():
    """Mutually exclusive counts without double counting slash-paired notices."""
    return dict(Counter("+".join(k for k, v in r["hiring_labels"].items() if v) or "unknown"
                        for r in by_crn()))


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "brown_cs_role_announcements", FILE,
                        "系级职位发布。包含本科与本研混合，联列课号不拆分岗位，未核实际到岗、人数、时段与负荷。")


if __name__ == "__main__":
    cli(FILE, validate, collect)
