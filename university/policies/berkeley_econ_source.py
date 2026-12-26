"""Verify four approved local Economics pages without retaining titles or staff fields."""
from __future__ import annotations

import argparse
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re

BASE = "https://econ.berkeley.edu"
ROOT = BASE+"/courses/courses"
FILE = Path(__file__).with_name("berkeley-econ.json")
COLUMNS = ["Course Title","Number","CCN","Level","Location","Term","Times","Units","Section","Instructor(s)"]
_COMPONENTS = {"Discussion":"DIS","Lecture":"LEC","Seminar":"SEM","Independent Study":"IND","Group Study":"GRP"}
_DAYS = dict(zip(("Mo","Tu","We","Th","Fr"),"MTWRF"))
_CLOCK = re.compile(r"((?:Mo|Tu|We|Th|Fr)+) (\d{1,2}:\d\d[ap]m) - (\d{1,2}:\d\d[ap]m)")
_LINK = re.compile(re.escape(BASE)+r"/course/2026-fall-econ-([a-z0-9]+)-([a-z0-9]+)-([a-z]{3})-\2")


def normalize(page,index,code,ccn,level,room,clock,units,component,details):
    link = _LINK.fullmatch(details or "")
    if not link or link[1].upper()!=code or _COMPONENTS.get(component)!=link[3].upper():
        raise ValueError("Course link and display disagree")
    if not re.fullmatch("[0-9]{5}",ccn) or level not in ("Undergraduate","Graduate"):
        raise ValueError("Review CCN or academic level")
    if not re.fullmatch(r"[1-5]?",units) or not re.fullmatch(r"[A-Za-z0-9 /]{0,55}",room):
        raise ValueError("Check units and room")
    days = start = end = None
    if clock:
        t = _CLOCK.fullmatch(clock)
        if not t:
            raise ValueError("Review meeting pattern")
        days = "".join(_DAYS[d] for d in re.findall("..",t[1]))
        start,end = (datetime.strptime(v.upper(),"%I:%M%p").strftime("%H:%M") for v in (t[2],t[3]))
        if start>=end or len(set(days))!=len(days):
            raise ValueError("Invalid time")
    elif room:
        raise ValueError("Room without an associated clock")
    return dict(page=page,row=index,ccn=ccn,course="ECON "+code,section=link[2].upper(),component=_COMPONENTS[component],
                level=level,room=room or None,days=days,start=start,end=end,units=int(units) if units else None)


def detail(row):
    token = row["course"].split()[1].lower()
    section = row["section"].lower()
    kind = row["component"].lower()
    return f"{BASE}/course/2026-fall-econ-{token}-{section}-{kind}-{section}"


def clean(element):
    return " ".join(element.get_text(" ",strip=True).split())


def table_rows(raw,page):
    """Caller must discard all raw HTML and optional teaching-credit cells in memory."""
    from bs4 import BeautifulSoup
    doc = BeautifulSoup(raw,"html.parser")
    tables = doc.select("table")
    if len(tables)!=1 or [clean(x) for x in tables[0].select("thead th")]!=COLUMNS:
        raise ValueError("Check schedule headers")
    for index,tr in enumerate(tables[0].select("tbody tr"),1):
        cells=tr.select("td")
        if len(cells)!=len(COLUMNS) or clean(cells[5])!="2026 Fall" or not cells[0].a:
            raise ValueError("Review term or fields")
        fact = normalize(page,index,*(clean(cells[n]) for n in (1,2,3,4,6,7,8)),cells[0].a.get("href"))
        yield fact,cells[9]


def verify(rows,pages):
    if len(pages)!=4 or any(p["url"]!=ROOT+f"?term_reference=29&page={i}" for i,p in enumerate(pages)):
        raise ValueError("Review Fall 2026 pagination")
    if len({r["ccn"] for r in rows})!=len(rows):
        raise ValueError("Duplicate CCN on source pages")
    expected = [(i,j) for i,p in enumerate(pages,1) for j in range(1,p["rows"]+1)]
    if [(r["page"],r["row"]) for r in rows]!=expected:
        raise ValueError("Page mismatch")


def compare(paths):
    if len(paths)!=4:
        raise ValueError("Supply four full HTML pages in displayed order")
    data = json.loads(FILE.read_text("utf8"))
    results,rows = [],[]
    for i,path in enumerate(paths,1):
        raw = Path(path).read_bytes()
        facts = [f for f,_ in table_rows(raw,i)]
        results.append(dict(page=i,rows=len(facts),sha256_equal=sha256(raw).hexdigest()==data["pages"][i-1]["sha256"]))
        rows.extend(facts)
    verify(rows,data["pages"])
    return dict(pages=results,normalized_equal=rows==data["offerings"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files",nargs=4,type=Path)
    print(json.dumps(compare(parser.parse_args().files),indent=2))
