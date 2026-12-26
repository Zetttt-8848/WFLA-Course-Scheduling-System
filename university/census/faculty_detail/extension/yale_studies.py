"""Yale Directed Studies. Same-term bundles, seminar staffing lower bounds, dated workload."""
from __future__ import annotations

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import re
from unicodedata import normalize

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "yale_studies.json"
YCPS = "https://catalog.yale.edu/"
DS = "https://directedstudies.yale.edu/"
PDF = DS + "sites/default/files/files/"
EDITIONS = {"2024–2025": YCPS + "archive/2024-2025/ycps/", "2026–2027": YCPS + "ycps/"}
TRACKS = {"Lit": "Literature", "Phil": "Philosophy", "H&P": "Historical and Political Thought"}
FALL = "Fall 2024"
SPRING = "Spring 2025"
PRIOR = ["Fall 2022", "Spring 2023", "Spring 2024"]
LINKS = {
    "Fall 2022": "Fall%202022%20schedule%20in%20DS%20for%20website.pdf",
    "Spring 2023": "Spring%202023%20schedule%20in%20DS%20-%20for%20students.pdf",
    "Spring 2024": "Spring%202024%20schedule%20in%20DS%20for%20students.docx.pdf",
    "Fall 2024 Lit": "DS%20Fall%202024%20Literature%20syllabus.pdf",
    "Fall 2024 Phil": "Directed%20Studies%20Philosophy%20syllabus%20fall%202024.pdf",
    "Fall 2024 H&P": "hp%20syllabus%20fall%202024.pdf",
    "Spring 2025 Lit": "DS%20Spring%202025%20Literature%20syllabus%20new.pdf",
    "Spring 2025 Phil": "DS%20Philosophy%20Spring%2025%20Syllabus.pdf",
    "Spring 2025 H&P": "DS%20HP%20Shared%20Syllabus%20Spring%202025%20with%20reading%20assignments.pdf",
}
URLS = {**{y + " rules": u + "subjects-of-instruction/directed-studies/" for y, u in EDITIONS.items()},
        **{y + " courses": u + "courses/drst/" for y, u in EDITIONS.items()},
        **{k: PDF + p for k, p in LINKS.items()}}
META = {
    "school_id": "yale.edu", "program": "Yale College Directed Studies", "tracks": TRACKS,
    "scope": "Admitted first-year cohort. Full package in each term. Not the entire undergraduate population.",
    "calendar_index": DS + "syllabi/schedule-papers-colloquia-and-gallery-talks-0",
    "syllabus_index": DS + "ds-syllabi",
    "units": "Published course labels, weekly meetings, paper due dates, seminar section counts and policy upper limits.",
    "semantics": "Each track requires one seminar group meeting twice weekly, not two independent seats per student.",
    "chronology": "Both YCPS editions read independently. Times and exceptional meetings belong to their own syllabi only.",
    "timing": "Local printed clock strings. Unknown meridians remain unspecified. Special dates take precedence over usual patterns.",
    "unknown": ["real cohort headcounts", "per-course registered intersections", "actual room capacities",
                "individual faculty assignments or availability", "section seats available", "student paper hours",
                "historical completion", "personal schedules", "current dates and times"],
}
MONTHS = {"Jan": 1, "Feb": 2, "March": 3, "April": 4, "Sept": 9, "Oct": 10, "Dec": 12}


def parse_html(key, raw):
    from bs4 import BeautifulSoup
    text = " ".join(BeautifulSoup(raw, "html.parser").get_text(" ").split())
    year, part = key.split()
    check("Yale College Programs of Study " + year in text, "YCPS edition")
    if part == "courses":
        rows = re.findall(r"DRST (\d+a), Directed Studies: (Literature|Philosophy|Historical and Political Thought)", text)
        check(len(rows) == 3 and text.count("HTBA") == 3 and {v for _, v in rows} == set(TRACKS.values()), "Fall labels")
        return {k: {"code": "DRST " + next(n for n, topic in rows if topic == title), "time": "HTBA"}
                for k, title in TRACKS.items()}
    for fragment in ("selective program for first-year students", "Directed Studies has no prerequisites",
                     "must enroll in the full slate of Directed Studies courses in both semesters",
                     "students must have completed the first term's courses", "must enroll in all three courses",
                     "weekly for two seminars and one lecture", "Seminars have a maximum of fifteen students",
                     "three papers each semester and take one final examination",
                     "only one paper is due in any given week"):
        check(fragment in text, "YCPS rule " + fragment)
    return {"terms": 2, "tracks_required": 3, "selection_required": True, "requires_first_term_completion": True,
            "lectures_per_track_week": 1, "seminars_per_track_week": 2, "seminar_maximum": 15,
            "papers_per_track_term": 3, "finals_per_track_term": 1, "max_papers_due_per_week_total": 1}


def deadline(when, course, no, page):
    return {"date": when.isoformat(), "track": course, "number": no, "pdf_page": page}


def grid(key, pages):
    check("DIRECTED STUDIES " + key.upper() + " SCHEDULE" in pages[0], "Grid " + key)
    items = []
    for n, text in enumerate(pages, 1):
        for month, day, track, seq in re.findall(r"Paper due (\d+)/(\d+): (H&P|Lit|Phil)(?: #(\d))?", text):
            # The first literature number is absent from the extracted 2024 row.
            items.append(deadline(date(int(key[-4:]), int(month), int(day)), track, int(seq) if seq else None, n))
    check(len(items) == 9 and [r["track"] for r in items if r["number"] is None] ==
          (["Lit"] if key == "Spring 2024" else []), "Calendar completeness")
    return {"paper_deadlines": items, "scope": "Published paper calendar"}


def syllabus(key, pages):
    term, track = key.rsplit(" ", 1)
    text = " ".join(pages)
    check(term.upper() in pages[0].upper() and TRACKS[track].upper() in pages[0].upper(), "Syllabus heading")
    result = {"paper_deadlines": [], "regular_lecture": None}
    if track == "Lit":
        match = re.search(r"(?:Lectures: W|lectures meet on Wednesdays at) 11[:.]35am-12[:.]25pm", text)
        check(match, "Literature lecture")
        result["regular_lecture"] = ["W", "11:35am", "12:25pm", "HQ L02" if term == SPRING else None]
        if term == SPRING:
            check("11.35am-12.25pm in HQL02" in text, "Room")
        else:
            check("OUR CLASS MEETS ON FRIDAY INSTEAD OF WEDNESDAY FIRST WEEK ONLY" in text, "Opening week")
            result["first_week_lecture"] = "Friday instead of Wednesday, replacement time not separately stated"
        for pg, page in enumerate(pages, 1):
            for seq, month, day in re.findall(r"Paper (\d) due Fri, (\w+) (\d+)", page):
                result["paper_deadlines"].append(deadline(date(int(term[-4:]), MONTHS[month], int(day)), track, int(seq), pg))
        check(len(result["paper_deadlines"]) == 3, key)
        result["lecture_pdf_page"] = 1 if term == FALL else 2
    elif track == "Phil":
        result["lecture_pdf_page"] = 1
        result["regular_lecture"] = ["F", "11:35", "12:25", "HQ L02" if term == FALL else None]
        if term == FALL:
            check("Friday 11:35-12:25 in HQ L02 (except 1st lecture: 29 August at 4:00)" in text
                  and "Three graded essays (due TBA)" in text, "Philosophy fall")
            result["special_lecture"] = ["2024-08-29", "4:00", None]
        else:
            check("All lectures are Fridays 11:35-12:25 except in Week 2" in text and
                  "This lecture to be held at a special time: Thursday at 4 p.m." in text, "Philosophy spring")
            dated = re.findall(r"Week (\d+) \(.{1,45}?\) (\d+)/(\d+)", text)
            check([int(n) for n, _, _ in dated] == list(range(1, 14)), "Spring lecture dates")
            result["lecture_dates"] = [date(2025, int(m), int(d)).isoformat() for _, m, d in dated]
            result["special_lecture"] = [result["lecture_dates"][1], "4 pm", None]
    else:
        check(re.search(r"Lectures(?::| are on) Mondays,? 11:35-12:25 in HQ L02", text), "H&P")
        result["regular_lecture"] = ["M", "11:35", "12:25", "HQ L02"]
        result["lecture_pdf_page"] = 1
        if term == SPRING:
            due = re.search(r"3 papers, each five pages long, due (Jan)\. (\d+), (Feb)\. (\d+), and (April) (\d+)", pages[0])
            check(due and "January 24*" in text and "will take place on a Friday" in text, "Spring meetings")
            result["paper_pages_each"] = 5
            for i in range(3):
                result["paper_deadlines"].append(deadline(date(2025, MONTHS[due[i*2+1]], int(due[i*2+2])), track, i+1, 1))
            result["second_lecture_date"] = "2025-01-24"
        else:
            block = pages[0].split("Discussion Sections", 1)[1].split("Texts for Purchase", 1)[0]
            sections = re.findall(r": (MW|TTh) (\d+(?::\d+)?)-(\d+:\d+)", block)
            check(len(sections) == 8 and block.count("•") == len(sections), "Discussion section rows")
            counts = Counter(sections)
            result["section_patterns"] = [{"days": "TR" if days == "TTh" else days, "start": a, "end": b, "groups": n}
                                          for (days, a, b), n in sorted(counts.items())]
            check("Monday classes meet on Friday, August 30" in text and "no meetings on Monday, September 2" in text
                  and "will meet twice in Week 1 and once in Week 2" in text and
                  "sections will meet once in Week 1 and twice in Week 2" in text, "Calendar exceptions")
            check("Friday, August 30, 11:35-12:25" in text and "Thursday, September 5, 4:00-4:50" in text, "Lecture changes")
            result["special_lectures"] = [["2024-08-30", "11:35", "12:25"], ["2024-09-05", "4:00", "4:50"]]
            result["first_two_weeks_seminars"] = {"MW": [2, 1], "TR": [1, 2]}
    return result


def download(url):
    return get(url, maximum=6_000_000)


def extract(key, url, raw):
    if key in LINKS:
        import pymupdf
        with pymupdf.open(stream=raw, filetype="pdf") as doc:
            pages = [" ".join(normalize("NFKC", page.get_text()).split()) for page in doc]
        data = grid(key, pages) if key in PRIOR else syllabus(key, pages)
    else:
        data = parse_html(key, raw)
    return key, data, source_record(url, raw, data)

def paper_conflicts(deadlines, weekly_limit):
    """Count published deadline collisions across subjects, grouped by ISO calendar week."""
    check(type(weekly_limit) is int and weekly_limit > 0, "Positive integer paper limit")
    per_week = Counter()
    for value in deadlines:
        check(type(value) is str and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value), "ISO date required")
        stamp = date.fromisoformat(value).isocalendar()
        per_week[f"{stamp.year}-W{stamp.week:02d}"] += 1
    return {week: n for week, n in sorted(per_week.items()) if n > weekly_limit}


def seminar_bounds(headcount, rules):
    """Lower bounds for an explicitly supplied cohort size. Not an institutional headcount."""
    check(type(headcount) is int and headcount >= 0, "Nonnegative integer cohort size")
    cap = rules["seminar_maximum"]
    groups = (headcount + cap - 1) // cap
    return {"input_size": headcount, "groups_per_track_at_least": groups,
            "seminar_groups_at_least": groups * rules["tracks_required"],
            "weekly_seminar_meetings_at_least": groups * rules["tracks_required"] * rules["seminars_per_track_week"]}


def by_term(f, term):
    if term in PRIOR:
        return f[term]["paper_deadlines"]
    return sorted([row for t in TRACKS for row in f[term + " " + t]["paper_deadlines"]], key=lambda r: r["date"])


def controls(f):
    check(set(f) == set(URLS), "Sources")
    rules = f["2024–2025 rules"]
    for year in EDITIONS:
        check(f[year + " rules"] == rules, "Edition mismatch")
        check(set(f[year + " courses"]) == set(TRACKS) and
              len({v["code"] for v in f[year + " courses"].values()}) == 3, "Fall codes")
        check(all(v["time"] == "HTBA" for v in f[year + " courses"].values()), "No clock substitution")
    assigned = {}
    for term in [*PRIOR, FALL, SPRING]:
        rows = by_term(f, term)
        counts = Counter(r["track"] for r in rows)
        check(set(counts) <= set(TRACKS) and all(n == 3 for n in counts.values()), "Paper series " + term)
        check(len(rows) == {FALL: 3, SPRING: 6}.get(term, 9), "Observed count")
        for t in counts:
            seq = [r["number"] for r in rows if r["track"] == t]
            check(seq == ([None, 2, 3] if t == "Lit" and term == "Spring 2024" else [1, 2, 3]), "Paper order")
        dates = [r["date"] for r in rows]
        check(dates == sorted(dates) and all(d.startswith(term[-4:]) and date.fromisoformat(d).weekday() == 4
                                           for d in dates), "Published Fridays")
        conflicts = paper_conflicts(dates, 1)
        check(not conflicts, "Overlapping deadlines")
        assigned[term] = {"published_dates": len(rows), "by_track": {k: counts.get(k) for k in TRACKS},
                          "iso_weeks_with_multiple_due": conflicts}
    hp = f[FALL + " H&P"]
    by_day = Counter()
    for row in hp["section_patterns"]:
        check(type(row["groups"]) is int and row["groups"] > 0, "Section count")
        by_day[row["days"]] += row["groups"]
    check(set(by_day) == {"MW", "TR"} and sum(by_day.values()) == 8, "Number of seminars")
    move = hp["first_two_weeks_seminars"]
    lectures = f[SPRING + " Phil"]
    exceptions = [when for when in lectures["lecture_dates"]
                  if date.fromisoformat(when).weekday() != 4 and when != lectures["special_lecture"][0]]
    return {
        "papers": assigned, "full_bundle_meetings_per_ordinary_week": rules["tracks_required"] *
        (rules["lectures_per_track_week"] + rules["seminars_per_track_week"]),
        "fall_2024_hp": {"discussion_groups_by_days": dict(by_day),
                         "published_seminar_max_places": sum(by_day.values()) * rules["seminar_maximum"],
                         "seminar_meetings_normal_week": sum(by_day.values()) * rules["seminars_per_track_week"],
                         "seminar_meetings_opening_two_weeks": [sum(n * move[x][i] for x, n in by_day.items()) for i in range(2)]},
        "spring_2025_phil_date_weekday_disagreements": exceptions,
    }


def collect():
    facts, sources = {}, {}
    # Only the HTTP transfers overlap. PyMuPDF runs sequentially.
    with ThreadPoolExecutor(max_workers=2) as pool:
        for key, raw in zip(URLS, pool.map(download, URLS.values()), strict=True):
            _, data, src = extract(key, URLS[key], raw)
            facts[key], sources[key] = data, src
    d = {**META, "facts": facts, "sources": sources, "controls": controls(facts)}
    validate(d)
    return d


def validate(d):
    f, c = d["facts"], d["controls"]
    check(all(d[k] == v for k, v in META.items()) and set(d["sources"]) == set(URLS), "Scope")
    for key, url in URLS.items():
        src = d["sources"][key]
        check(src["url"] == url and src["selected_sha256"] == digest(f[key]), "Source " + key)
    check(c == controls(f), "Consistency")
    result = []
    for term in [*PRIOR, FALL, SPRING]:
        row = {"term": term, "published_paper_dates": c["papers"][term]["published_dates"],
               "deadline_tracks_observed": sum(n is not None for n in c["papers"][term]["by_track"].values())}
        if term == FALL:
            hp = c["fall_2024_hp"]
            row.update(hp_seminar_groups=sum(hp["discussion_groups_by_days"].values()),
                       hp_maximum_places=hp["published_seminar_max_places"])
        result.append(row)
    result.append({"term": "Fall 2026", "required_catalog_courses": len(f["2026–2027 courses"]),
                   "ordinary_weekly_meetings": c["full_bundle_meetings_per_ordinary_week"],
                   "real_students_and_paired_counts": None})
    return result


def bundles():
    d = read(FILE)
    validate(d)
    f = d["facts"]
    for year in EDITIONS:
        codes = f[year + " courses"]
        yield {"school_id": "yale.edu", "term": "Fall " + year[:4], "entry": "admitted Directed Studies students",
               "required": [codes[t]["code"] for t in TRACKS], "rules": f[year + " rules"],
               "catalog_clock": "HTBA", "enrollment": None, "catalog": URLS[year + " courses"],
               "source": URLS[year + " rules"]}


def paper_rows():
    d = read(FILE)
    validate(d)
    for term in [*PRIOR, FALL, SPRING]:
        for row in by_term(d["facts"], term):
            key = term if term in PRIOR else term + " " + row["track"]
            yield {"school_id": "yale.edu", "term": term, **row, "source": URLS[key]}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "yale_directed_studies_workload", FILE,
                        "required_program_and_published_deadlines_only_no_paired_counts_or_individual_hours")


if __name__ == "__main__":
    cli(FILE, validate, collect)
