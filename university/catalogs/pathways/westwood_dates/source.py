"""Parse public academic dates only. No student data, signup links, names, groups or assignments are retained."""
from __future__ import annotations

import argparse
from datetime import date, datetime, timezone
from decimal import Decimal
from html import unescape
from pathlib import Path
import re
from time import sleep
from urllib.request import urlopen

from ...model import digest, write_json
from ...verify import require
from ..westwood.proof import retry

ROOT = "https://web.cs.ucla.edu/classes/fall26/"
SCHOOL = "ucla.edu"
TERM = "2026-fall"
REVIEW = "2026-12-26"
VERSION = "westwood-dates-v1"
CODES = ("COM SCI 31", "COM SCI 35L", "COM SCI 111")
PAGES = {
    "31": "cs31/syllabus.html", "31n": "cs31/announcements.html",
    "35": "cs35L-2/assign.html", "35g": "cs35L-2/grading.html", "35n": "cs35L-2/news.html",
    "111": "cs111/syllabus.html", "111g": "cs111/grading.html",
}
GRADE = {
    "31": [("projects", "Projects"), ("text_tasks", "zyBook"), ("responsibility", "Responsibility"),
           ("midterm_1", "Midterm 1"), ("midterm_2", "Midterm 2"), ("final", "Final exam")],
    "35g": [("assignments", "assignments"), ("participation", "class participation"),
            ("feedback", "two feedback surveys"), ("evaluations", "course evaluations"),
            ("midterm", "midterm"), ("final", "final exam"), ("project", "project")],
    "111g": [("lab_0", "lab 0"), ("labs_1_4", "labs 1–4 (evenly weighted)"), ("report", "report"),
             ("participation", "class participation"), ("feedback", "two feedback surveys"),
             ("evaluations", "course evaluations"), ("midterm", "midterm"), ("final", "final exam")],
}
TASKS35 = [
    ("assignment_1", "1."), ("assignment_2", "2."), ("proposal", "proposals"), ("plan", "initial schedule"),
    ("assignment_3", "3."), ("midterm", "Midterm"), ("feedback_1", "feedback survey"),
    ("report_1", "weekly report 1"), ("assignment_4", "4."), ("report_2", "weekly report 2"),
    ("report_3", "weekly report 3"), ("assignment_5", "5."), ("report_4", "weekly report 4"),
    ("report_5", "weekly report 5"), ("feedback_2", "feedback survey"), ("assignment_6", "6."),
    ("source", "source code"), ("final_report", "final report"), ("evaluation", "course evaluations"),
]
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
DAYS = ("M", "T", "W", "R", "F", "Sa", "Su")


def text(x):
    return " ".join(unescape(x.text_content()).split())


def get_table(page, number):
    return page.xpath("//table")[number-1].xpath(".//tr")


def parse_day(md, day=None):
    value = date.fromisoformat("2026-" + md.replace("‑", "-"))
    require(9 <= value.month <= 12, "date outside term")
    if day:
        require(day in (WEEKDAYS[value.weekday()], DAYS[value.weekday()]), "weekday mismatch")
    return value.isoformat()


def due_date(label):
    day, tail = label.split(", ")
    month, num = tail.split(" ")
    return parse_day(f"{('September', 'October', 'November', 'December').index(month)+9:02d}-{int(num):02d}", day)


def weight(value):
    if not value:
        return None
    require(re.fullmatch(r"\d+(?:\.\d+)?%", value), "weight is not a percentage")
    w = 100*Decimal(value[:-1])
    require(w == int(w) and 0 < w <= 10_000, "unexpected grade precision")
    return int(w)


def grading(page, key):
    table = 5 if key == "31" else 1
    out = {}
    for j, (tr, (bucket, label)) in enumerate(zip(get_table(page, table), GRADE[key], strict=True), 1):
        a, b = map(text, tr.xpath("./td"))
        name, qty = (a, b) if key == "31" else (b, a)
        require(name.startswith(label), "grade category moved")
        out[bucket] = {"basis_points": weight(qty), "at": [key, table, j]}
    require(sum(v["basis_points"] for v in out.values()) == 10000, "grade categories do not total 100%")
    return out


def notices(page):
    announced = {}
    exams = {}
    restrictions = []
    for j, entry in enumerate(get_table(page, 1), 1):
        at, body = map(text, entry.xpath("./td"))
        m = re.fullmatch(r"(\d+)/(\d+)/26", at)
        if m is None:
            continue
        info = {"notice": parse_day(f"{int(m[1]):02d}-{int(m[2]):02d}"), "at": ["31n", 1, j]}
        if match := re.search(r"Project (\d) (spec|warmup) is now available", body):
            announced["project_" + match[1] + ("_warmup" if match[2] == "warmup" else "")] = info
        if "you can start on the Project 3 warmup" in body:
            announced["project_3_warmup"] = info
        if "Do not take both CS 31 and either Management 102A or Physiological Science 5" in body:
            require("midterm conflict" in body, "new restriction context")
            restrictions.extend({**info, "course": CODES[0], "other": code, "reason": "midterm_conflict_warning"}
                                for code in ("MGMT 102A", "PHYSCI 5"))
        matches = re.findall(r"(\d{1,2}):(\d\d) to (\d{1,2}):(\d\d)", body)
        if len(matches) != 3:
            continue
        if "select a midterm time" in body:
            label = "midterm_1" if "Tuesday, October 27" in body else "midterm_2"
            require("evening" in body and (label == "midterm_1" or "Tuesday, November 17" in body),
                    "exam date is unclear")
        elif "The final exam is Saturday, December 5" in body:
            label = "final"
        else:
            raise ValueError("unexpected assessment notice")
        intervals = []
        for a, b, c, d in matches:
            start = int(a) if label == "final" else int(a)+12
            end = int(c)+12
            require(start < end <= 23 and max(int(b), int(d)) < 60, "ambiguous time")
            intervals.append([f"{start:02d}:{b}", f"{end:02d}:{d}"])
        exams[label] = {**info, "intervals": intervals,
                        "policy": "assigned_group_no_free_choice" if label == "final" else "signup_availability_unknown",
                        "basis": "daytime_within_syllabus_window" if label == "final" else "printed_evening"}
    require(len(announced) == 9 and len(exams) == 3 and len(restrictions) == 2, "notice scope changed")
    return announced, exams, restrictions


def parse31(syllabus, news):
    require("CS 31 Fall 2026" in text(syllabus) and "Programming projects are due at 11 PM" in text(syllabus),
            "syllabus deadline changed")
    grade = grading(syllabus, "31")
    announced, exams, warnings = notices(news)
    events = []
    for j, tr in enumerate(get_table(syllabus, 4), 1):
        assignment, deadline = tr.xpath("./td")
        old = [due_date(text(x)) for x in deadline.xpath(".//s")]
        for struck in deadline.xpath(".//s"):
            struck.drop_tree()
        name = text(assignment).lower().replace(" ", "_")
        require(re.fullmatch(r"project_[1-7](?:_warmup|_part_[12])?", name), "unexpected project line")
        notice = announced[name.split("_part_")[0]]
        events.append({"key": name, "at": ["31", 4, j], "kind": "project", "date": due_date(text(deadline)),
                       "time": "23:00", "reference": "stated_due", "superseded": old,
                       "availability_notice": notice, "weight_bp": None})
    require(len(events) == 10 and sum(len(e["superseded"]) for e in events) == 3, "deadline changes")
    for j, label, pattern, md in ((11, "midterm_1", "Oct. 27 (Tue.)", "10-27"),
                                  (18, "midterm_2", "Nov. 17 (Tue.)", "11-17"),
                                  (24, "final", "Dec. 5 (Sat.)", "12-05")):
        _, when, detail = map(text, get_table(syllabus, 3)[j-1].xpath("./td"))
        require(when == pattern and detail.lower().startswith(label.replace("_", " ")), "exam label changed")
        if label == "final":
            require("11:30 am - 2:30 pm" in detail, "final window changed")
        events.append({"key": label, "at": ["31", 3, j], "kind": "exam", "date": parse_day(md),
                       "time": None, "reference": "see_notice_intervals", "notice": exams[label],
                       "weight_bp": grade[label]["basis_points"]})
    return {"course": CODES[0], "scope": "course_syllabus_and_later_exam_notices", "weights": grade,
            "events": events, "warnings": warnings}


def parse35(assignment, grading_page, news):
    require("lecture 2, fall 2026" in text(assignment) and "Assignments are due before 23:55:00" in text(assignment),
            "lecture or cutoff changed")
    require("Assignment 4" in text(news) and "11-05" in text(news), "check change notice")
    grade = grading(grading_page, "35g")
    entries = get_table(assignment, 1)[1:]
    events = []
    for j, (tr, (name, pattern)) in enumerate(zip(entries, TASKS35, strict=True), 2):
        when, w, task = map(text, tr.xpath("./td"))
        require(pattern in task, "assignment type changed")
        kind = ("exam" if name == "midterm" else "assignment" if name.startswith("assignment") else
                "feedback" if name.startswith(("feedback", "evaluation")) else "project")
        events.append({"key": name, "at": ["35", 1, j], "kind": kind, "date": parse_day(when),
                       "time": "23:55" if kind == "assignment" else None,
                       "reference": "strictly_before" if kind == "assignment" else
                                    "in_class" if kind == "exam" else "date_only",
                       "weight_bp": weight(w)})
    require(events[8]["date"] == "2026-11-05" and events[8]["key"] == "assignment_4", "date update")
    return {"course": CODES[1], "scope": "tentative_lecture_2_only", "weights": grade, "events": events,
            "check_notice": {"key": "assignment_4", "source": "35n", "current": "2026-11-05"}}


def parse111(syllabus, grading_page):
    require("Computer Science 111, fall 2026" in text(syllabus) and "schedule is tentative" in text(syllabus),
            "edition or schedule status changed")
    grade = grading(grading_page, "111g")
    events, cutoff = [], None
    points, remainder = divmod(grade["labs_1_4"]["basis_points"], 4)
    require(not remainder, "nonintegral weight")
    for j, tr in enumerate(get_table(syllabus, 1)[1:], 2):
        day, due, reading, plan = map(text, tr.xpath("./td"))
        md, wd = day.split()
        current = parse_day(md, wd)
        if "Last day for all assignment submissions" in reading:
            cutoff = {"date": current, "at": ["111", 1, j]}
        if due:
            name = due.lower().replace(" ", "_")
            require(re.fullmatch("lab_[0-4]|report", name), "unknown lab or report")
            kind = "report" if name == "report" else "lab"
        elif "midterm, in lecture" in plan:
            name, kind = "midterm", "exam"
        else:
            continue
        events.append({"key": name, "at": ["111", 1, j], "kind": kind, "date": current, "time": None,
                       "reference": "in_class" if kind == "exam" else "date_only",
                       "weight_bp": points if name not in grade else grade[name]["basis_points"]})
    require(len(events) == 7 and cutoff, "deadline count or cutoff changed")
    return {"course": CODES[2], "scope": "tentative_syllabus_only", "weights": grade,
            "events": events, "last_submission_day": cutoff}


def _get(url):
    require(url in [ROOT + v for v in PAGES.values()], "unexpected page")
    with urlopen(url, timeout=25) as response:
        require(response.url == url, "unexpected redirect")
        raw = response.read(1_000_001)
    require(len(raw) <= 1_000_000, "unexpectedly large page")
    return raw


def download():
    from lxml import html

    meta, pages = {}, {}
    for key, suffix in PAGES.items():
        if meta:
            sleep(1.5)
        url = ROOT + suffix
        raw = retry(_get, url)
        meta[key] = {"url": url, "sha256": digest(raw), "retrieved": datetime.now(timezone.utc).isoformat()}
        pages[key] = html.fromstring(raw)
    return {"sources": meta, "courses": [parse31(pages["31"], pages["31n"]),
            parse35(pages["35"], pages["35g"], pages["35n"]), parse111(pages["111"], pages["111g"])]}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--fetch", action="store_true", required=True)
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    require(not args.out.exists(), "use a new directory")
    observed = download()
    args.out.mkdir(parents=True)
    write_json(args.out / "events.json", observed)
    print({row["course"]: len(row["events"]) for row in observed["courses"]})
