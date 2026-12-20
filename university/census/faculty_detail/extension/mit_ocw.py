"""MIT OpenCourseWare historical residential class profiles. Published counts, never platform traffic."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
import re

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "mit_ocw.json"
SLUGS = {
    "14.12": "14-12-economic-applications-of-game-theory-fall-2025",
    "21M.011": "21m-011-introduction-to-western-music-fall-2024",
    "21H.151": "21h-151-dynastic-china-fall-2024",
    "14.03": "14-03-microeconomic-theory-and-public-policy-fall-2025",
    "SP.248": "sp-248-the-neet-experience-fall-2025",
    "CMS.621": "cms-621-fans-and-fan-cultures-fall-2024",
    "21L.434": "21l-434-the-science-fiction-of-freedom-fall-2024",
    "21G.111": "21g-111-chinese-calligraphy-spring-2024",
    "24.220": "24-220-moral-psychology-spring-2024"
}
URLS = {k: "https://ocw.mit.edu/courses/" + slug + "/pages/instructor-insights/" for k, slug in SLUGS.items()}
URLS.update({k + "/syllabus": url.replace("/instructor-insights/", "/syllabus/") for k, url in URLS.items()
             if k not in {"SP.248", "21G.111"}})
MUSIC = "21M.011"
BOTH = {"14.03", "CMS.621"}
LEVEL = {k: "Undergraduate, Graduate" if k in BOTH else "Undergraduate" for k in SLUGS}
TERM = {k: " ".join(v.split("-")[-2:]).title() for k, v in SLUGS.items()}
# Descriptive cohort evidence only. No conversion of "mostly" to numeric enrollment by year.
SCOPE = {
    "14.12": ("second-, third-, and fourth-year", "本科二至四年级混合"),
    MUSIC: ("Mostly first- and second-year", "以一、二年级为主，另含三、四年级"),
    "21H.151": ("Mostly juniors and seniors", "以三、四年级为主，注册人数另有旁听"),
    "14.03": ("undergraduates and master", "本科与硕士混合"),
    "SP.248": ("All first-year", "一年级，人数为范围"),
    "CMS.621": ("MIT, Harvard, and Wellesley", "三校混合，高年级本科"),
    "21L.434": ("Mostly juniors and seniors", "以三、四年级为主"),
    "21G.111": ("Primarily third- and fourth-year", "以本科三、四年级为主"),
    "24.220": ("Mostly second- and third-year", "以本科二、三年级为主"),
}
META = {
    "school_id": "mit.edu", "course_terms": TERM, "course_levels": LEVEL,
    "scope": {k: v for k, (_, v) in SCOPE.items()},
    "unit": "Published enrollment for a campus offering, not necessarily degree-seeking MIT undergraduates only.",
    "enrollment_fields": ["exact", "lower_inclusive", "upper_inclusive", "upper_exclusive"],
    "weekly_fields": ["sessions_per_week", "minutes_per_session", "sessions_in_term"],
    "time": "Instructor estimates of typical total weekly hours include work outside class.",
    "not_observed": ["student-level schedules", "year-specific counts within a mixed offering",
                     "same-term co-enrollment across subjects", "Fall 2026 enrollment", "teacher availability"],
}


def minutes(hours):
    x = Decimal(hours) * 60
    check(x == int(x), "Whole minutes")
    return int(x)


def enrollment(phrase):
    exact = re.fullmatch(r"(\d+)(?: students\.?| registered students, in addition to some listeners)?", phrase)
    if exact:
        return [int(exact[1]), None, None, None]
    interval = re.fullmatch(r"(\d+) to (\d+) students\.", phrase)
    if interval:
        return [None, int(interval[1]), int(interval[2]), None]
    censored = re.fullmatch(r"Fewer than (\d+) students", phrase)
    check(censored, "Unrecognized enrollment qualifier")
    return [None, None, None, int(censored[1])]


def extract(raw, key):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(raw, "html.parser")
    for tag in soup.select("script, style, header, footer, nav"):
        tag.decompose()
    text = " ".join(soup.get_text(" ").split())
    code = key.split("/")[0]
    check(code + " | " + TERM[code] + " | " + LEVEL[code] + " " in text, "OCW code, term or level " + key)
    if key.endswith("/syllabus"):
        fragment = text.split("Course Meeting Times ", 1)[1][:130]
        cells = re.findall(r"(\d+) sessions? */ *week[,;] (\d+(?:\.\d+)?) hours? */ *session", fragment)
        if code == MUSIC:
            check("Attendance in lecture and recitation is mandatory" in text and "Two parallel tracks" in text,
                  "Music syllabus")
        return [[int(n), minutes(h)] for n, h in cells]
    part = text.split("Student Information Enrollment ", 1)[1]
    label, details = part.split(" Breakdown by Year ", 1)
    check(SCOPE[code][0] in details.split("How Student Time Was Spent")[0], "Cohort " + code)
    schedule = details.split("How Student Time Was Spent ", 1)[1]
    total = re.search(r"expected to spend (\d+) hours on the course", schedule)
    frequency = re.findall(r"Met (\d+) times? per week for (\d+(?:\.\d+)?) hours? per session; (\d+) sessions total",
                           schedule)
    components = [[int(n), minutes(h), int(sessions)] for n, h, sessions in frequency]
    contact = None
    if code == "21G.111":
        check(not components and total is None and
              "Met once per week for three hours per session; 13 sessions total" in schedule, key)
        components = [[1, 180, 13]]
    elif code == "SP.248":
        check(not components and "In Class (1 hour)" in schedule and "Out of Class (2 hours)" in schedule, key)
        contact = 60
    else:
        check(components and total, "Meeting fields missing")
    record = {"enrollment": enrollment(label), "weekly_components": components,
              "expected_week_hours": int(total[1]) if total else None, "contact_only_minutes": contact}
    if code == MUSIC:
        check("three recitation sections" in text and "groups capped at 18" in text and
              "fall 2024 semester, I led two recitation sections" in text and
              "led the lecture and the third recitation section" in text, "Fall 2024 sections")
        record["recitation"] = {"section_count": 3, "cap_each": 18, "taught_by_lecture_instructor": 1,
                                "taught_by_other_instructor": 2}
    return record


def reconcile(facts):
    result = {}
    for code in SLUGS:
        d = facts[code]
        exact, lo, hi, limit = d["enrollment"]
        check(all(n is None or type(n) is int and n > 0 for n in d["enrollment"]), code)
        if code == "SP.248":
            check(lo < hi and exact is limit is None, code)
        elif code in {"CMS.621", "21L.434"}:
            check(exact is lo is hi is None and limit, code)
        else:
            check(exact and lo is hi is limit is None, code)
        blocks = d["weekly_components"]
        if code == "SP.248":
            check(blocks == [] and d["contact_only_minutes"] == 60, "No session count")
            contact, term = 60, None
        else:
            check(len(blocks) == (2 if code in {"14.12", MUSIC, "14.03"} else 1) and
                  all(len(r) == 3 and all(type(x) is int and x > 0 for x in r) for r in blocks), code)
            check(d["contact_only_minutes"] is None, code)
            contact = sum(n * mins for n, mins, _ in blocks)
            term = sum(mins * total for _, mins, total in blocks)
        if code == "21G.111":
            check(d["expected_week_hours"] is None, code)
        else:
            check(type(d["expected_week_hours"]) is int and contact <= 60 * d["expected_week_hours"], code)
        syllabus = code + "/syllabus"
        if syllabus in URLS:
            check([r[:2] for r in blocks] == facts[syllabus], "OCW syllabus differs " + code)
        result[code] = {"weekly_class_minutes": contact, "term_class_minutes": term,
                        "syllabus_meeting_match": True if syllabus in URLS else None}
    music = facts[MUSIC]
    r = music["recitation"]
    check(r["section_count"] == r["taught_by_lecture_instructor"] + r["taught_by_other_instructor"] == 3, MUSIC)
    places = r["section_count"] * r["cap_each"]
    check(places >= music["enrollment"][0], MUSIC)
    (a, b, _), (c, d, _) = music["weekly_components"]
    lecture, recitation = a*b, c*d
    roles = [lecture + recitation * r["taught_by_lecture_instructor"], recitation * r["taught_by_other_instructor"]]
    check(sum(roles) == lecture + recitation * r["section_count"], MUSIC)
    result[MUSIC]["recitation"] = {
        "combined_historical_ceiling": places,
        "ceiling_minus_course_count": places - music["enrollment"][0],
        "weekly_scheduled_minutes_for_two_teaching_roles": roles,
        "section_minutes_in_all_meetings_per_week": sum(roles),
    }
    return result


def collect():
    facts, sources = {}, {}
    with ThreadPoolExecutor(max_workers=2) as pool:
        for (key, url), raw in zip(URLS.items(), pool.map(get, URLS.values()), strict=True):
            facts[key] = extract(raw, key)
            sources[key] = source_record(url, raw, facts[key])
    data = {**META, "facts": facts, "sources": sources, "controls": reconcile(facts)}
    validate(data)
    return data


def validate(data):
    check(all(data[k] == v for k, v in META.items()), "OCW scope")
    facts = data["facts"]
    check(set(facts) == set(data["sources"]) == set(URLS), "OCW source set")
    for key, url in URLS.items():
        src = data["sources"][key]
        check(src["url"] == url and src["selected_sha256"] == digest(facts[key]), key)
    check(data["controls"] == reconcile(facts), "OCW controls")
    return [{"term": TERM[code], "subject": code, "level": LEVEL[code],
             "exact_enrollment": facts[code]["enrollment"][0], **data["controls"][code]} for code in SLUGS]


def progress_rows():
    data = read(FILE)
    for row in validate(data):
        yield from progress(data, [row], "mit_ocw_offering_" + row["subject"], FILE,
                            "selected_prior_terms_no_2026_demand_or_instructor_availability")


if __name__ == "__main__":
    cli(FILE, validate, collect)
