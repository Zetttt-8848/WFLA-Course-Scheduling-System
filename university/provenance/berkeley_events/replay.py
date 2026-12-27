"""Re-extract numeric margins from two public conference papers. No private logs."""

from __future__ import annotations

from hashlib import sha256
from html import unescape
from pathlib import Path
import re
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .review import load, require


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("Review the changed publisher URL separately")


def _public_paper(url):
    # The caller supplies the frozen publisher URL. Never request a login or a data release.
    req = Request(url, headers={"User-Agent": "WFLA educational study source review"})
    with build_opener(_NoRedirect()).open(req, timeout=25) as response:
        require(response.geturl() == url and response.headers.get_content_type() == "text/html",
                "Unexpected publication format")
        content = response.read(500001)
        require(len(content) <= 500000, "Check paper size")
        return content


def _text(cell):
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", cell)).split())


def _table(html, position):
    body = re.findall(r"<table\b[^>]*>(.*?)</table>", html, re.S)[position]
    rows = re.findall(r"<tr\b[^>]*>(.*?)</tr>", body, re.S)
    return [[_text(x) for x in re.findall(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", r, re.S)] for r in rows]


def _int(s):
    require(re.fullmatch(r"\d{1,3}(,\d{3})*|\d+", s), "Expected a published integer")
    return int(s.replace(",", ""))


def extract23(html):
    data = _table(html, 0)
    require(len(data) == 6 and all(len(r) == 3 for r in data)
            and "original" in data[1][0] and "affects status" in data[2][0], "Check table 1")
    keys = ["all", "student_and_flag", "E", "ED", "EDW"]
    for key, r in zip(keys[2:], data[3:]):
        require(re.sub(r"[\s,)]", "", r[0].split("=")[-1]) == key, "Status definitions changed")
    rows = {k: [_int(r[1]), _int(r[2])] for k, r in zip(keys, data[1:])}
    samples = _table(html, 2)
    require(len(samples) == 4 and all(len(r) == 6 for r in samples), "Check table 3")
    stem = {}
    for key, r in zip(("Enrolled", "Waitlisted", "Dropped"), samples[1:]):
        require(key in r[0], "Sample labels changed")
        m = re.fullmatch(r"(\d+)% STEM,\s*(\d+)% non-STEM", r[3])
        require(m, "Check STEM percentages")
        stem[key[0]] = [int(n) for n in m.groups()]
    paper = _text(html)
    require("2016 Fall — 2022 Summer" in paper, "Check first time period")
    top = re.search(r"top (\d+) courses to analyze", paper)
    removed = re.search(r"removing (\d+)% of the rows", paper)
    require(top and removed, "Sample and filtering text changed")
    return dict(rows_and_distinct_courses=rows, top_courses=int(top[1]), stem_split_percent=stem,
                declared_removal_percent=int(removed[1]))


def extract24(html):
    r = _table(html, 0)
    require(len(r) == 10 and all(len(v) == 2 for v in r), "Check later table 1")
    m = re.fullmatch(r"Fall 2016 - Spring 2022 \((\d+) semesters\)", r[0][1])
    require(m, "Check later time period")
    out = dict(semesters=int(m[1]), total=_int(r[1][1]), students=_int(r[5][1]),
               student_terms=_int(r[6][1]), mean_hundredths={}, percent_tenths={})
    for i, token in enumerate(("transactions", "affect", "initiated", "affect", "students",
                               "student-semester", "add", "drop", "unique"), 1):
        require(token in r[i][0], "Later table labels changed")
    for key, v in zip(("flag", "student", "both"), r[2:5]):
        m = re.fullmatch(r"([\d,]+) \((\d+)\.(\d)%\)", v[1])
        require(m, "Later percentages changed")
        out[key], out["percent_tenths"][key] = _int(m[1]), int(m[2] + m[3])
    for key, v in zip(("add", "drop", "unique"), r[7:]):
        require(re.fullmatch(r"\d+\.\d\d", v[1]), "Study mean precision changed")
        out["mean_hundredths"][key] = int(v[1].replace(".", ""))
    return out


def replay(folder=None):
    d = load()
    for key, extract in [("edm23", extract23), ("edm24", extract24)]:
        ref = d["sources"][key]
        raw = (_public_paper(ref["url"]) if folder is None else
               (Path(folder) / ("20" + key[-2:] + ".html")).read_bytes())
        require(sha256(raw).hexdigest() == ref["sha256"], "Paper changed. Re-check before use.")
        require(extract(raw.decode("utf8")) == d[key], "Re-extracted margins differ")
