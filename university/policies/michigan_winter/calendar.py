"""Read Winter CSP patterns without attaching Fall times, seats or approved links."""
from __future__ import annotations

import csv
from datetime import date
from io import StringIO
import json
from pathlib import Path
import re

from ...catalogs.model import digest
from ...catalogs.verify import require
from .. import _clock, _days, michigan

ROOT = Path(__file__).resolve().parent
SCHOOL, TERM = "umich.edu","2027-winter"
SEAL = {
    "winter.csv": "0fd3bc4636fa182c9f625896e7950dd523614af73c31d47d11d1bb72423da0a8",
    "exam_facts.csv": "c95104d1affccf52628dadfb4f8e4996033bac0846b64c722045bed977581412",
    "sources.json": "dd8b3a0f846af28bd420cc6650449e0a6457f89be864d254d2b3f673f821e4f9",
}
DAYS = ("Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday")
ALIAS = {"BIOPHYS 150":"BIOPHYSICS 150"}


def read(name,root=ROOT):
    raw = (root / name).read_bytes().replace(b"\r\n",b"\n")
    require(digest(raw) == SEAL[name], f"Changed local facts in {name}")
    return raw.decode("utf-8")


def source():
    item = json.loads(read("sources.json"))
    require((item["school_id"],item["term"],item["campus"]) == (SCHOOL,TERM,"Ann Arbor"), "Term or campus")
    return item


def key(row):
    return row["school_id"],row["term"],row["class_id"]


def sections():
    info = source()
    grouped = {}
    for item in csv.DictReader(StringIO(read("winter.csv"))):
        require(re.fullmatch(r"[A-Z]+ \d{3}",item["course"]) and re.fullmatch(r"\d{5}",item["class_id"])
                and re.fullmatch(r"\d{3}",item["section"]), "Malformed course, class or section")
        require(item["mode_code"] in ("P","MC") and item["component"] in ("LEC","REC","SEM","DIS","LAB"),
                "Unrecognized mode or component")
        when = {field:item.pop(field) for field in ("days","start","end")}
        _clock(when["start"],when["end"])
        _days(when["days"])
        item["page"] = int(item["page"])
        item.update(school_id=SCHOOL,term=TERM)
        group = grouped.setdefault(key(item),dict(item,intervals=[]))
        require(all(group[k] == v for k,v in item.items()) and when not in group["intervals"], "Inconsistent class")
        group["intervals"].append(when)
    require(len(grouped) == 56 and sum(len(r["intervals"]) for r in grouped.values()) == 57, "Section inventory")
    for row in grouped.values():
        yield dict(row,source=info["sources"]["list"],updated=info["pdf_updated"],retrieved=info["checked"],
                   first=None,last=None,room=None,section_max=None,seat_available=None,verified_eligibility=None,
                   linked_class_id=None,reserved_group_ids=None,instructor_id=None,section_credits=None)


def links(rows):
    for row in rows:
        if row["legend"] != "auto_from_linked_discussion":
            continue
        require(row["component"] == "LEC" and row["term"] == TERM, "Unexpected automatic component")
        options = sorted(x["class_id"] for x in rows if x["component"] == "DIS" and
                         x["course"] == row["course"] and key(x)[:2] == key(row)[:2])
        yield dict(course=row["course"],lecture=row["class_id"],same_course_discussions=options,
                   verified_links=None, eligible_seats=None)


def exam_tables():
    data = {"regular":{},"special":{},"alternate":{}}
    for r in csv.DictReader(StringIO(read("exam_facts.csv"))):
        dt = date.fromisoformat(r["date"])
        require(dt.year == 2027 and (dt.month,dt.day) in ((4,29),(4,30),(5,3),(5,4),(5,5),(5,6))
                and DAYS[dt.weekday()] == r["weekday"], "Final period or weekday mismatch")
        _clock(r["starts"],r["ends"])
        group = data[r["basis"]]
        require(r["key"] not in group, "Repeated exam rule")
        group[r["key"]] = (r["date"],r["starts"],r["ends"])
    require(tuple(len(v) for v in data.values()) == (38,14,1), "Exam inventory")
    return data


def exam(row, rules):
    require(key(row)[:2] == (SCHOOL,TERM), "Refusing a cross-term exam lookup")
    code = ALIAS.get(row["course"],row["course"])
    possibility, alternative = rules["special"].get(code),rules["alternate"].get(code)
    if possibility:
        basis = "special" if row["course"] == code else "special_department_label"
    elif row["component"] in ("LEC","SEM","REC"):
        eligible = [("MT".index(d),x["start"]) for x in row["intervals"] for d in x["days"] if d in "MT"]
        if eligible:
            day, begins = min(eligible)
            possibility = rules["regular"].get("MT"[day]+" "+begins)
        basis = "regular" if possibility else "individual_arrangement"
    else:
        basis = "no_exam_anchor"
    date_value,start,end = possibility or (None,None,None)
    return dict(class_id=row["class_id"],course=row["course"],section=row["section"],basis=basis,
                date=date_value,start=start,end=end,conflict_period=" ".join(alternative) if alternative else None,
                permission=None,actual_exam=None)


def compare(rows):
    """Two term-specific populations. Matching numbers never establish stable identity."""
    previous = list(michigan.sections())
    require(all(key(r)[:2] == (SCHOOL,"2026-fall") for r in previous), "Fall baseline")
    require(all(key(r)[:2] == (SCHOOL,TERM) for r in rows), "Winter scope")
    same = {r["class_id"] for r in previous} & {r["class_id"] for r in rows}
    duplicate_names = {r["course"] for r in previous} & {r["course"] for r in rows}
    require(not ({key(r) for r in previous} & {key(r) for r in rows}), "Overlapping periods")
    return dict(fall_sections=len(previous), winter_sections=len(rows), shared_course_numbers=len(duplicate_names),
                reused_numeric_class_ids=sorted(same), shared_term_scoped_ids=0,
                reused_resources=None, actual_cancellations=None)
