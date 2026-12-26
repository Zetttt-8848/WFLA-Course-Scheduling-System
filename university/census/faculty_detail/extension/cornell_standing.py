"""Cornell registrar archive, Fall 1990-2011. Standing, college and separate entry margins."""
from __future__ import annotations

import re
import time

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "cornell_standing.json"
ROOT = "https://irp.cornell.edu/wp-content/uploads/2024/04/"
YEARS = tuple(range(1990, 2012))
LEVELS = ("Freshman", "Sophomore", "Junior", "Senior", "Special")
UNITS = {
    "178": "Total University",
    "180": "Endowed Division",
    "181": "Architecture, Art and Planning",
    "182": "Arts and Sciences",
    "183": "Engineering",
    "184": "Hotel Administration",
    "185": "Internal Transfer Division",
    "186": "Contract Division",
    "187": "Agriculture and Life Sciences",
    "188": "Human Ecology",
    "189": "Industrial and Labor Relations",
}
PANELS = {"175": ("180", "186", "178"), "176": ("181", "182", "183", "184", "180"),
          "177": ("187", "188", "189", "186")}
HEADERS = {
    "175": "TOTAL TOTAL ENDOWED CONTRACT GRAND DIVISION DIVISION TOTAL",
    "176": ("- Endowed Division Architecture, TOTAL Art & Arts & Hotel ENDOWED Planning Sciences Engineering "
            "Admin. DIVISION"),
    "177": "- Contract Division Agriculture Industrial TOTAL & Life Human & Labor CONTRACT Sciences Ecology Relations DIVISION",
}
ROWS = ("Undergraduate Headcount", "Lower Division", "Upper Division", "Special, Non-degree",
        "New External Transfers", "Internal Transfers", "Rejoins/Readmits", "Off-Campus Participants",
        "Employee Degree Participants", "First-time Freshmen")
IDS = (*PANELS, *UNITS)


def _url(key):
    return ROOT+"1000"+key+".pdf"


def _panel(s, key):
    n = len(PANELS[key])
    check(s.startswith("CORNELL UNIVERSITY FALL 2011 Undergraduate Enrollment "+HEADERS[key]+" Undergraduate Headcount")
          and "In absentia excluded" in s and
          "Source: University Registrar, Registration and SIS Reports as of 6th week of classes [Oct 7, 2011]" in s,
          "2011 registrar scope")
    rows = {}
    for label in ROWS:
        token = re.escape(label)+r" ((?:(?:[\d,]+|-) ){"+str(n)+r"})(?![\d,-])"
        m = re.findall(token, s)
        check(len(m) == 1, "Panel columns "+label)
        rows[label] = [None if x == "-" else int(x.replace(",", "")) for x in m[0].split()]
    match = re.search(r"IRP:cja Oct (\d{4}) Enrollment at a Glance", s)
    check(match, "Panel footer")
    return {"columns": list(PANELS[key]), "date": "2011-10-07", "footer_year": int(match[1]), "rows": rows}


def _history(s, key):
    end = 2009 if key == "185" else 2011
    head = ("UNDERGRADUATE ENROLLMENT "+UNITS[key].upper()+" Fall 1990 through Fall "+str(end)+
            " First-time Total Fall Student Freshman + Sophomore + Junior + Senior + Special = Registration ")
    check(head in s and "students registered in-absentia" in s and
          "SOURCE: University Registrar, Registration and SIS Reports" in s and
          "Prior to Fall 2001 data are as of third week of classes" in s and
          "Beginning Fall 2001 data are as of sixth week of classes" in s, "Time series "+key)
    fifth = '"Senior" includes fifth year students in Architecture' in s
    moved = "Starting Fall 2010 students are registered in sponsoring college, not Internal Transfer Division" in s
    block = s.split(head)[1].split(" NOTE", 1)[0]
    v = list(map(int, block.replace(",", "").split()))
    check(len(v) == (end-1989)*8 and v[::8] == list(range(1990, end+1)), "Year order")
    return {"unit": UNITS[key], "includes_fifth_in_senior": fifth,
            "sponsoring_college_from_2010": moved,
            "series": {str(v[j]): v[j+1:j+8] for j in range(0, len(v), 8)}}


def collect():
    import pymupdf
    d = {"school_id": "cornell.edu", "series_columns": ["First-time Student", *LEVELS, "Registration"],
         "facts": {}, "sources": {}}
    for k in IDS:
        if d["facts"]:
            time.sleep(.8)
        url = _url(k)
        raw = get(url, maximum=500_000)
        with pymupdf.open(stream=raw, filetype="pdf") as doc:
            check(len(doc) == 1, "One page per table")
            s = " ".join(doc[0].get_text().split())
        f = _panel(s, k) if k in PANELS else _history(s, k)
        d["facts"][k] = f
        d["sources"][k] = source_record(url, raw, f)
    return d


def _groups(y):
    endowed = (*PANELS["176"][:-1], *(("185",) if y < 2010 else ()))
    return {"178": ("180", "186"), "180": endowed, "186": PANELS["177"][:-1]}


def _leaves(y):
    g = _groups(y)
    return (*g["180"], *g["186"])


def _check_panels(f):
    for k, columns in PANELS.items():
        p = f[k]
        check(p["columns"] == list(columns) and p["date"] == "2011-10-07" and
              p["footer_year"] == (2010 if k == "176" else 2011) and set(p["rows"]) == set(ROWS),
              "Panel metadata")
        for label in ROWS:
            v = p["rows"][label]
            check(len(v) == len(columns) and all(n is None or type(n) is int and n >= 0 for n in v),
                  "Panel values")
            dashes = {"Special, Non-degree": [3], "Employee Degree Participants": [0, 2]}
            check([i for i, x in enumerate(v) if x is None] == (dashes.get(label, []) if k == "176" else []),
                  "Printed dashes")
            check(sum(x for x in v[:-1] if x is not None) == v[-1], "Panel subtotals")
            if k != "175":
                check(v[-1] == f["175"]["rows"][label][PANELS["175"].index(columns[-1])], "Division counts")
        for j, unit in enumerate(columns):
            first, a, b, c, e, special, total = f[unit]["series"]["2011"]
            expected = [total, a+b, c+e, special, first]
            listed = [p["rows"][label][j] for label in (*ROWS[:4], ROWS[-1])]
            if unit == "184":
                check(special == 0, "Hotel administration Special in series")
                expected[3] = None
            check(listed == expected, "History vs enrollment at a glance")
    check([f["175"]["rows"][label][-1] for label in ROWS] ==
          [14167, 6876, 7232, 59, 516, 185, 247, 372, 18, 3307], "2011 control")


def validate(d):
    check(d["school_id"] == "cornell.edu" and d["series_columns"] == ["First-time Student", *LEVELS, "Registration"]
          and set(d["facts"]) == set(d["sources"]) == set(IDS), "Cornell archive")
    f = d["facts"]
    for k in IDS:
        src = d["sources"][k]
        check(src["url"] == _url(k) and src["selected_sha256"] == digest(f[k]), "Source "+k)
    for k, name in UNITS.items():
        item = f[k]
        check(item["unit"] == name and item["includes_fifth_in_senior"] is (k in ("178", "180", "181")) and
              item["sponsoring_college_from_2010"] is (k == "185"), "College notes")
        check(set(item["series"]) == {str(y) for y in YEARS if y < 2010 or k != "185"}, "History coverage")
    _check_panels(f)
    results, exceptions = [], {}
    for y in YEARS:
        table = {k: f[k]["series"][str(y)] for k in UNITS if k != "185" or y < 2010}
        for k, v in table.items():
            check(len(v) == 7 and all(type(x) is int and x >= 0 for x in v) and sum(v[1:6]) == v[-1],
                  "First-time counts excluded from class sum")
            if v[0] > v[1]:
                exceptions[(k, y)] = v[0]-v[1]
        for unit, members in _groups(y).items():
            check(table[unit] == [sum(table[m][i] for m in members) for i in range(7)], "College and division totals")
        total = table["178"]
        results.append({"term": f"Fall {y}", "week": 3 if y < 2001 else 6,
                        "ug_registered": total[-1], "four_levels_incl_fifth": sum(total[1:5]), "special": total[5],
                        "first_time": total[0], "unit_level_cells": 5*len(_leaves(y)),
                        "cross_unit_internal_transfers": f["175"]["rows"]["Internal Transfers"][-1] if y == 2011 else None,
                        "separate_internal_transfer_division_students": table["185"][-1] if y < 2010 else None,
                        "course_overlap": None})
    check(exceptions == {("189", 2003): 2, ("189", 2004): 5}, "Entry and standing margins")
    return results


def _read(year):
    check(type(year) is int and year in YEARS, "Cornell registrar history limited to 1990-2011")
    d = read(FILE)
    validate(d)
    return d["facts"]


def rows(year=2011):
    """(unit, standing or Special, count). First-time students do not form an extra standing."""
    f = _read(year)
    return [(UNITS[k], label, n) for k in _leaves(year)
            for label, n in zip(LEVELS, f[k]["series"][str(year)][1:6])]


def entry(year=2011):
    """First-time counts. 2011 additional margins overlap and must not be added to registration."""
    f = _read(year)
    result = []
    for unit in _leaves(year):
        item = {"unit": UNITS[unit], "first_time": f[unit]["series"][str(year)][0],
                "other_margins": None}
        if year == 2011:
            panel = "176" if unit in PANELS["176"] else "177"
            i = PANELS[panel].index(unit)
            item["other_margins"] = {label: f[panel]["rows"][label][i] for label in ROWS[4:9]}
        result.append(item)
    return result


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "cornell_archive_college_class", FILE,
                        "historical_only_architecture_fifth_and_special_retained_entry_and_overlap_separate")


if __name__ == "__main__":
    cli(FILE, validate, collect)
