"""Rebuild non-identifying overlap candidates from authorized public course displays.

Only weekly timed rows are compared. This module never fetches URLs or saves raw
source material. Teaching-credit strings live in memory for a single comparison.
"""
from __future__ import annotations

from collections import defaultdict
import argparse
import json
from pathlib import Path
import re

from . import berkeley as b, berkeley_econ as e, berkeley_econ_source as es
from . import berkeley_math as m, berkeley_extract as bx

FILE = Path(__file__).with_name("berkeley-staff.json")
PLACEHOLDER = re.compile(r"(?i)\b(staff|various|faculty|tbd|tba|tbh|pending|to be|see|arranged|unassigned|"
                         r"unknown|instructor|instructors|and|reserved|not listed)\b")


def normalize(value):
    text = " ".join(value.split())
    if PLACEHOLDER.search(text) or not 2 <= len(text.split()) <= 5:
        return None
    if any(not c.isalpha() and c not in " -.'’" for c in text):
        return None
    if not all(any(c.isalpha() for c in word) for word in text.split()):
        return None
    return text


def timetable(key):
    """Strict projected clock/calendar baseline, independent of the credit column."""
    if key in bx.SCHEDULE:
        return json.loads((b.DATA/(key+".json")).read_text("utf8"))["records"]
    if key=="math":
        return m._load()["offerings"]
    if re.fullmatch(r"econ[1-4]",key):
        return [r for r in e._load()["offerings"] if r["page"]==int(key[-1])]
    raise ValueError("Unknown source")


def timed(key,row):
    if key in bx.SCHEDULE:
        return bool(row["meetings"]) and not row["section"].startswith("999")
    return bool(row.get("start"))


def project(key,raw):
    from bs4 import BeautifulSoup
    if key in bx.SCHEDULE:
        facts = list(bx.parse(key,raw))
        credits = [bx._lines(t.find_all(["th","td"])[5])
                   for t in BeautifulSoup(raw,"html.parser").select("tr")[1:]]
    elif key=="math":
        facts = m.extract(raw)
        credits = [[es.clean(t.select("td")[4])]
                   for t in BeautifulSoup(raw,"html.parser").select("tbody tr")]
    else:
        rows = list(es.table_rows(raw,int(key[-1])))
        facts = [r for r,_ in rows]
        # A comma inside a single ECON cell could separate multiple credits.
        # Do not infer that it does, or split the cell into presumed individuals.
        credits = [[es.clean(cell)] for _,cell in rows]
    if facts!=timetable(key) or len(facts)!=len(credits):
        raise ValueError("Timetable drift: verify every CCN and meeting first")
    return [(row["ccn"],lines) for row,lines in zip(facts,credits) if timed(key,row)]


def compare(entries):
    """Only CCN sets leave this function. Sorted sets give deterministic opaque indices."""
    seen = set()
    members = defaultdict(set)
    statuses = defaultdict(list)
    for ccn,lines in entries:
        if ccn in seen or not re.fullmatch(r"[0-9]{5}",ccn):
            raise ValueError("Duplicate or invalid CCN")
        seen.add(ccn)
        lines = [v for v in lines if v.strip()]
        if not lines:
            statuses["blank"].append(ccn)
            continue
        clean = [normalize(v) for v in lines]
        if any(v is None for v in clean) or len(set(clean))!=len(clean):
            statuses["unresolved"].append(ccn)
            continue
        for item in clean:
            members[item].add(ccn)
    return dict(groups=sorted(sorted(ids) for ids in members.values()),
                blank=sorted(statuses["blank"]),unresolved=sorted(statuses["unresolved"]))


def urls():
    return {**bx.SCHEDULE,"math":m.SOURCE,
            **{f"econ{i}":p["url"] for i,p in enumerate(e._load()["pages"],1)}}


def groups_for(pages):
    """Do not merge exact displays across the three incompatible reporting conventions."""
    pools = {"eecs":list(bx.SCHEDULE),"math":["math"],"econ":[f"econ{i}" for i in range(1,5)]}
    if set(pages)!=set(urls()):
        raise ValueError("Supply all seven official Fall 2026 displays")
    return {pool:compare(pair for key in keys for pair in project(key,pages[key]))
            for pool,keys in pools.items()}


def compare_local(paths):
    if len(paths)!=len(urls()):
        raise ValueError("Supply seven source pages")
    rows = groups_for({key:Path(path).read_bytes() for key,path in zip(urls(),paths)})
    reference = json.loads(FILE.read_text("utf8"))["pools"]
    return {k:dict(membership_equal=v==reference[k], labels=len(v["groups"])) for k,v in rows.items()}


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files",nargs=7,type=Path,help="Local HTML in order: CS EE math econ1 econ2 econ3 econ4")
    print(json.dumps(compare_local(parser.parse_args().files),indent=2))
