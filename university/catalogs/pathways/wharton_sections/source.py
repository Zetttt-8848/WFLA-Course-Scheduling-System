"""Read just the fields rendered by public undergraduate schedule pages. No identities."""
from __future__ import annotations

from datetime import datetime
import json
import re
import time
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.robotparser import RobotFileParser

from ...model import BASE, digest, read_json, write_json
from ...plans.collect import AGENT
from ...plans.parse import text
from ...verify import require
from ..fetch import fetch, file, load, read
from ..records import provenance

PAGES = {
    "accounting": "https://accounting.wharton.upenn.edu/programs/undergraduate/course-schedule/",
    "oid": "https://oid.wharton.upenn.edu/programs/undergraduate/undergraduate-course-schedule/",
    "bepp": "https://bepp.wharton.upenn.edu/programs/undergraduate/course-schedule/",
    "statistics": "https://statistics.wharton.upenn.edu/programs/undergraduate/undergraduate-course-schedule/",
    "mgmt": "https://mgmt.wharton.upenn.edu/programs/undergraduate/course-schedule/",
    "fnce": "https://fnce.wharton.upenn.edu/programs/undergraduate/course-schedule/",
    "hcmg": "https://hcmg.wharton.upenn.edu/undergraduate-course-schedule/",
    "marketing": "https://marketing.wharton.upenn.edu/programs/undergraduate/undergraduate-course-schedules/",
    "real-estate": "https://real-estate.wharton.upenn.edu/undergraduate-course-schedule/",
}
TERMS = {"202630": "Fall 2026", "202710": "Spring 2027", "202720": "Summer 2027"}
SPECIAL = "https://undergrad-inside.wharton.upenn.edu/wharton-courses-with-nonstandard-deadlines/"
POLICY = "https://catalog.upenn.edu/pennbook/policy-class-meeting-times/policy-class-meeting-times.pdf"
HOST = "faculty.wharton.upenn.edu"
ENDPOINT = "https://" + HOST + "/wp-json/wfp/v1/sections/"
PUBLIC_FIELDS = ("section_id", "credits", "building_code", "room_number", "days_code",
                 "start_date", "end_date", "start_time", "stop_time")


def document(raw):
    from lxml import html
    return html.fromstring(raw.decode("utf8"))


def query(dept, term):
    require(re.fullmatch("dept-[a-z-]+", dept) and term in TERMS, "public filter")
    return ENDPOINT + "?" + urlencode(dict(department=dept, term=term, program="wu", semester=""))


def parameters(raw):
    doc = document(raw)
    main, = doc.xpath("//main")
    require(text(main.xpath(".//h1")[0]) in {"Undergraduate Course Schedule", "Undergraduate Course Schedules"},
            "undergraduate scope")
    options = {o.get("value"): text(o) for o in
               main.xpath('.//select[@id="courseGrid_terms"]//option') if o.get("value") in TERMS}
    require(options == TERMS, "published term menu")
    require(main.xpath('.//select[@id="courseGrid_views"]//option[@value=""]')[0].text == "All Courses",
            "published all-courses option")
    cfg = re.findall(r"wispGrid\(\{(.*?)\}\)", text(main))
    require(len(cfg) == 1, "missing public course table")
    settings = dict(re.findall(r'(\w+): "([^"]+)"', cfg[0]))
    require(settings.get("endpoint") == ENDPOINT and settings.get("program") == "wu" and
            settings.get("term") in TERMS, "scope changed")
    return settings["department"]


def allowlist(raw):
    body = json.loads(raw)
    rows = body["results"]
    require(isinstance(rows, list) and int(body["count"]) == len(rows), "incomplete publication")
    clean = [{k: row[k] for k in PUBLIC_FIELDS} for row in rows]
    for r in clean:
        validate(r)
    return clean


def validate(r):
    patterns = (r"[A-Z]{2,6}[0-9]{7}", r"\d+(?:\.\d+)?", r"[A-Z0-9]{1,6}", r"[A-Z0-9]{1,7}",
                r"[MTWRFSU]*", r"\d{1,2}/\d{1,2}/20\d{2}", r"\d{1,2}/\d{1,2}/20\d{2}",
                r"TBA|\d{1,2}:\d{2}", r"TBA|\d{1,2}:\d{2}")
    require(set(r) == set(PUBLIC_FIELDS) and all(
        re.fullmatch(pattern, r[k]) for k, pattern in zip(PUBLIC_FIELDS, patterns, strict=True)),
        "unexpected section field or value")


def robot():
    bot = RobotFileParser()
    try:
        bot.parse(read("https://" + HOST + "/robots.txt", HOST).decode("utf8").splitlines())
    except HTTPError as exc:
        if exc.code != 404:
            raise
        bot.parse([])
    return bot


def collect(cache, filtered, refresh, old):
    """Cache only selected anonymous JSON columns. Discard the source response immediately."""
    if refresh:
        fetch([*PAGES.values(), SPECIAL], cache)
    require(not filtered.resolve().is_relative_to(BASE), "use a temporary directory")
    source, codes = [], {}
    for url in [*PAGES.values(), SPECIAL]:
        raw = load(cache, url)
        source.append(provenance(url, raw, file(cache, url), old.get(url)))
        if url != SPECIAL:
            codes[url] = parameters(raw)
    bot = None
    for term in TERMS:
        for dept, page in PAGES.items():
            target = filtered / (dept + "-" + term + ".json")
            url = query(codes[page], term)
            if refresh and not target.is_file():
                if bot is None:
                    bot = robot()
                require(bot.can_fetch(AGENT, url), "public access restrictions")
                time.sleep(max(3, bot.crawl_delay(AGENT) or 0))
                raw = read(url, HOST)
                accessed = datetime.now().date().isoformat()
                if url in old and old[url]["sha256"] == digest(raw):
                    accessed = old[url]["accessed"]
                record = {"url": url, "sha256": digest(raw), "accessed": accessed}
                record.update(page=page, term=term, rows=allowlist(raw))
                filtered.mkdir(exist_ok=True, parents=True)
                write_json(target, record)
            data = read_json(target)
            require((data["page"], data["term"], data["url"]) == (page, term, url), "wrong source")
            for row in data["rows"]:
                validate(row)
            source.append({**data, "department": codes[page], "count": len(data["rows"])})
    return source


def iso_date(value):
    return datetime.strptime(value, "%m/%d/%Y").date().isoformat()


def deadlines(raw):
    doc = document(raw)
    tables = doc.xpath("//main//table")
    require(len(tables) == 6 and "Fall 2026" in [text(t) for t in doc.xpath("//main//h2|//main//h3")],
            "deadlines edition")
    rules, special = [], []
    for n, table in enumerate(tables[:3], 1):
        trs = table.xpath(".//tr")
        head = [text(t) for t in trs[0].xpath("./*")]
        require(head[:4] == ["Part of Term", "Add", "Drop", "Change Grade Mode"] and
                head[4] in ("Withdraw", "UG Withdraw"), "deadline header")
        for i, tr in enumerate(trs[1:], 1):
            part, *dates = [text(t) for t in tr.xpath("./td")]
            require(part in {"Q1", "Q2", "Full Semester"} and len(dates) == 4, "deadline row")
            keys = ("add", "drop", "grade_mode", "ug_withdraw")
            data = {k: datetime.strptime(t + " 2026", "%b %d %Y").date().isoformat()
                    for k, t in zip(keys, dates)}
            rules.append({"table": n, "row": i, "part": part, **data})
    for n, table in enumerate(tables[3:], 4):
        trs = table.xpath(".//tr")
        require([text(t) for t in trs[0].xpath("./*")] ==
                ["Start Date", "End Date", "Course/Section", "Title", "Days", "Begin", "End"], "field drift")
        rows = [[text(t) for j, t in enumerate(tr.xpath("./td")) if j != 3] for tr in trs[1:]]
        windows = sorted({(iso_date(row[0]), iso_date(row[1])) for row in rows})
        require(len(windows) == (1 if n == 6 else 2) and
                (n == 6 or windows[0][1] < windows[1][0]), "deadline window matching")
        for i, (first, last, section, days, begin, end) in enumerate(rows, 1):
            require(re.fullmatch(r"[A-Z]{2,6} \d{4}-\d{3}", section), "deadline section")
            candidate = 1 + windows.index((iso_date(first), iso_date(last)))
            special.append({"table": n, "row": i, "section_id": section.replace(" ", "").replace("-", ""),
                            "days": days, "first": iso_date(first), "last": iso_date(last),
                            "start": datetime.strptime(begin, "%I:%M %p").strftime("%H:%M"),
                            "end": datetime.strptime(end, "%I:%M %p").strftime("%H:%M"),
                            "deadline_table": n - 3, "deadline_row_candidate": candidate})
    return {"rules": rules, "special": special}
