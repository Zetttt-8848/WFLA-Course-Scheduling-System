"""Duke first-year FOCUS options, automatic seminar enrollment and weekly linked discussion."""
from __future__ import annotations

from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
import re
from urllib.parse import urljoin

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "duke_focus.json"
BASE = "https://focus.duke.edu/"
INDEX = BASE + "clusters-courses"
STUDENT = BASE + "for-students/prospective-students/"
URLS = {
    "catalog": INDEX, "program": BASE + "focus-glance", "schedule": STUDENT + "your-schedule",
    "registration": STUDENT + "registration-process", "faq": STUDENT + "faq", "idc": BASE + "for-faculty/idc",
    "2017": "https://www.today.duke.edu/2017/09/two-decades-later-focus-remains-staple-dukes-first-year-program",
    "2018": "https://today.duke.edu/2018/09/interdisciplinary-units-find-focus-gateway-first-year-students",
}
META = {
    "school_id": "duke.edu", "program": "First-year FOCUS", "edition": "2026–2027",
    "unit": "One catalog heading within one cluster. Not a class number, unique title or necessarily a separate section.",
    "heading_hash": "SHA-256 of canonical JSON title after whitespace normalization, lowercasing and removing terminal (WR).",
    "options": "Raw two-seminar candidates only. Neither observed pairs nor certified compatible choices.",
    "rules": "Annual scope from dated glance and directory. Generic rules from undated student and faculty pages.",
    "history": "Published historical participation and applications only. Kept separate from the current rules.",
    "unknown": ["observed per-pair registrations", "actual section times", "student assignments", "eligibility exceptions",
                "live capacity", "room assignment", "individual teaching load", "whether duplicate headings share sections"],
}


def clean(el):
    return " ".join(el.get_text(" ").split())


def index(html):
    check("2026 Clusters & Courses" in clean(html), "Edition")
    slugs = []
    for link in html.select("a[href]"):
        path = link["href"]
        if path.startswith("/clusters-courses/"):
            check(re.fullmatch(r"/clusters-courses/[a-z0-9-]+", path), "Cluster path")
            key = path.split("/")[-1]
            if key not in slugs:
                slugs.append(key)
    return slugs


def profile(key, html):
    text = clean(html)
    if key == "catalog":
        return index(html)
    if key == "program":
        counts = re.search(r"(\d+) clusters in the 2026 - 2027 academic year (\d+) seminars "
                           r"\(max enrollment (\d+) students\) selected from clusters of (\d+)-(\d+) courses "
                           r"in the fall, (\d+) Writing 120 course in the spring", text)
        faculty = re.search(r"(\d+)-(\d+) faculty per cluster for up to (\d+) students per cluster", text)
        n, required, cap, low, high, writing = map(int, counts.groups())
        small, large, limit = map(int, faculty.groups())
        check("weekly IDC dinner with the cluster faculty [0.5 half S/U credit]" in text and
              "maximum enrollment in each course is 18 students" in text, "Seats or dinner")
        return {"clusters": n, "fall_seminars": required, "max_per_seminar": cap,
                "usual_seminar_options": [low, high], "spring_writing": writing,
                "faculty_per_cluster": [small, large], "max_students_per_cluster": limit,
                "weekly_idc_credit": 0.5, "idc_grading": "S/U"}
    if key == "schedule":
        check("two seminars one interdisciplinary discussion course (IDC), and two additional courses" in text and
              "Writing 120 course in their FOCUS cluster and three additional courses" in text and
              "automatically enrolled in the FOCUS courses" in text and
              "receive permission from the Focus Program to change" in text, "Linked schedule")
        return {"fall_outside_courses": 2, "fall_idc": 1, "spring_outside_courses": 3,
                "spring_course_in_same_cluster": "Writing 120", "focus_enrollment": "automatic"}
    if key == "registration":
        check("You cannot drop or add the Focus Program courses through the DukeHub system" in text and
              "meet with the program coordinator for approval" in text, "Administrative changes")
        return {"student_self_change": False, "administrative_approval_required": True}
    if key == "faq":
        check("first-year, first-semester students only" in text and "FOCUS courses do not have prerequisites" in text
              and "cannot guarantee that all students will be placed into the courses they marked as their preference" in text,
              "First-year and preferences")
        return {"entry": "first-year, first-semester", "focus_prerequisites": False,
                "preferred_courses_guaranteed": False}
    if key == "idc":
        check("dinner (first half-hour) and discussion (final hour)" in text and
              "regular-rank faculty member, visiting faculty, or staff member" in text and
              "co-led by a graduate student with a faculty mentor" in text and
              "undergraduate student cannot lead the course" in text, "IDC time and roles")
        return {"dinner_minutes": 30, "discussion_minutes": 60, "lead": ["regular faculty", "visiting faculty", "staff"],
                "graduate_co_lead_with_faculty_mentor": True, "undergraduate_lead": False}
    if key in ("2017", "2018"):
        published = html.select_one("time[datetime]")["datetime"].split(" ")[0]
        check(published == key + "-09-28", "Historical source date")
        if key == "2017":
            enrollment, n = map(int, re.search(r"this fall with (\d+) students enrolled in (\d+) clusters", text).groups())
            return {"published": published, "enrolled": enrollment, "clusters": n}
        check("Global Energy, offered for the first time this year" in text, "2018 energy cluster")
        energy = int(re.search(r"About half of the (\d+) students enrolled in the energy cluster are Pratt", text)[1])
        minimum, n = map(int, re.search(r"more than (\d+) applications for the (\d+) clusters", text).groups())
        return {"published": published, "application_count_strictly_above": minimum, "clusters": n,
                "global_energy_enrolled": energy, "pratt_share_in_global_energy": "about half", "pratt_count": None}
    return headings(html)


def headings(html):
    seminars, writing = [], []
    for tag in html.select("main h3"):
        title = clean(tag)
        if title.startswith("SPRING SEMESTER | WRITING 120:"):
            writing.append({"position": len(writing) + 1, "code": "WRITING 120",
                            "heading_hash": digest(title.lower().removesuffix(" (wr)"))})
            continue
        if not re.search(r"\d\s?FS\b", title):
            continue
        check(not writing, "Fall heading after spring")
        first = re.split(r"\s*[—–:-]\s*", title, maxsplit=1)[0]
        aliases = []
        incomplete = []
        for label in first.split("/"):
            item = re.fullmatch(r"(.+?)\s+(\d+)\s?FS(.*)", label.strip())
            if not item:
                incomplete.append(label.strip())
                continue
            subject, digits, leftover = item.groups()
            aliases.append(subject + " " + digits + "FS")
            if leftover.strip():
                incomplete.append(leftover.strip())
        check(aliases, "FS codes")
        seminars.append({"position": len(seminars) + 1, "aliases": aliases, "unresolved_subjects": incomplete,
                         "heading_hash": digest(title.lower())})
    check(len(seminars) >= 2 and len(writing) >= 1, "Cluster headings")
    return {"fall": seminars, "spring": writing}


def extract(task):
    from bs4 import BeautifulSoup
    key, url = task
    raw = get(url)
    values = profile(key, BeautifulSoup(raw, "html.parser"))
    return key, values, source_record(url, raw, values)


def controls(f):
    program = f["program"]
    clusters = f["catalog"]
    check(len(clusters) == len(set(clusters)) == program["clusters"] == 16, "Cluster count")
    check(set(f) == {*URLS, *clusters}, "All pages present")
    check((program["fall_seminars"], program["spring_writing"]) == (2, 1), "Sequence")
    check(f["2018"]["pratt_count"] is None, "Approximate share only")
    by_topic, by_code = defaultdict(list), defaultdict(list)
    n_sem, n_wr, pairs = 0, 0, 0
    unresolved, outside = [], []
    for slug in clusters:
        fall, spring = f[slug]["fall"], f[slug]["spring"]
        for term, group in [("fall", fall), ("spring", spring)]:
            check([row["position"] for row in group] == list(range(1, len(group)+1)), "Heading order")
            check(len(group) >= (2 if term == "fall" else 1), "Number of candidates")
            for row in group:
                check(re.fullmatch("[0-9a-f]{64}", row["heading_hash"]), "Heading fingerprint")
                loc = [slug, term, row["position"]]
                by_topic[row["heading_hash"]].append(loc)
                if term == "fall":
                    for alias in row["aliases"]:
                        check(re.fullmatch(r".+ \d+FS", alias), "Incomplete label")
                        by_code[alias.upper()].append(loc)
                    if row["unresolved_subjects"]:
                        unresolved.append(loc)
                else:
                    check(row["code"] == "WRITING 120", "Spring writing")
        n_sem += len(fall)
        n_wr += len(spring)
        pairs += len(fall)*(len(fall)-1)//2
        if len(fall) not in range(program["usual_seminar_options"][0], program["usual_seminar_options"][1]+1):
            outside.append(slug)
    return {"fall_seminar_headings": n_sem, "spring_writing_headings": n_wr,
            "fall_two_heading_candidates": pairs, "fall_headings_per_cluster": dict(sorted(Counter(
                str(len(f[slug]["fall"])) for slug in clusters).items())),
            "outside_advertised_size": outside, "unresolved_headers": unresolved,
            "repeating_headings": [locs for locs in by_topic.values() if len(locs) > 1],
            "repeating_fall_labels": {code: locs for code, locs in by_code.items() if len(locs) > 1},
            "weekly_linked_minutes": f["idc"]["dinner_minutes"] + f["idc"]["discussion_minutes"]}


def urls(slugs):
    return {**URLS, **{slug: urljoin(INDEX + "/", slug) for slug in slugs}}


def collect():
    _, slugs, source = extract(("catalog", INDEX))
    facts, sources = {"catalog": slugs}, {"catalog": source}
    rest = urls(slugs)
    del rest["catalog"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        for key, data, src in pool.map(extract, rest.items()):
            facts[key], sources[key] = data, src
    d = {**META, "facts": facts, "sources": sources, "controls": controls(facts)}
    validate(d)
    return d


def validate(d):
    f = d["facts"]
    check(all(d[k] == v for k, v in META.items()) and d["controls"] == controls(f), "FOCUS scope")
    check(set(f) == set(d["sources"]), "Source coverage")
    for key, url in urls(f["catalog"]).items():
        src = d["sources"][key]
        check(src["url"] == url and src["selected_sha256"] == digest(f[key]), "Source " + key)
    c = d["controls"]
    return [{"term": "Fall 2017", "cluster_count": f["2017"]["clusters"], "focus_enrolled": f["2017"]["enrolled"]},
            {"term": "September 2018 report", "cluster_count": f["2018"]["clusters"],
             "global_energy_enrolled": f["2018"]["global_energy_enrolled"], "focus_enrolled": None},
            {"term": "2026–2027", "cluster_count": len(f["catalog"]), "fall_options": c["fall_seminar_headings"],
             "spring_options": c["spring_writing_headings"], "weekly_idc_minutes": c["weekly_linked_minutes"],
             "focus_enrolled": None}]


def templates():
    d = read(FILE)
    validate(d)
    f = d["facts"]
    for slug in f["catalog"]:
        yield {"cluster": slug, "school_id": "duke.edu", "edition": d["edition"],
               "source": d["sources"][slug]["url"], "enrolled": None,
               "rules": {k: f[k] for k in ("program", "schedule", "registration", "faq", "idc")}, **f[slug]}


def candidate_rows():
    for cluster in templates():
        for left, right in combinations(cluster["fall"], 2):
            yield {"school_id": "duke.edu", "term": "Fall 2026", "cluster": cluster["cluster"],
                   "source": cluster["source"], "left": left, "right": right, "requires_idc": True,
                   "compatibility_verified": None, "observed_joint_enrollment": None}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "duke_first_year_focus", FILE,
                        "historical_counts_and_current_menu_only_no_per_pair_enrollments_or_verified_section_times")


if __name__ == "__main__":
    cli(FILE, validate, collect)
