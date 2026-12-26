"""Optional replay of official, public Berkeley Mathematics section links.

No login, no search endpoint. Writes only course, section and resource fields.
This module is not used by the offline readers or their default tests.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
from time import sleep
from urllib.request import urlopen
from urllib.robotparser import RobotFileParser

from . import berkeley_math

FIELDS = ("term", "course", "section", "kind", "class_number", "mode", "meetings", "url",
          "units", "associated_url", "limit", "waitlist_limit")
COURSES = ("MATH 53", "MATH 54")
BASE = "https://classes.berkeley.edu/"


def project(row):
    if row["term"] != "Fall 2026" or row["course"] not in COURSES or row["kind"] not in ("LEC", "DIS"):
        raise ValueError("Unexpected semester or course")
    if not all(re.fullmatch(r"[A-Za-z &0-9]+", m["room"]) for m in row["meetings"]):
        raise ValueError("Review location format before export")
    return {k: row[k] for k in FIELDS if k in row}


def final_text(html, clean):
    """Retain only a reviewed final date, time and public room labels."""
    value = clean(html.select_one(".section-content.final-exam"))
    room = r"(?:Dwinelle 155|Wheeler 150|Pimentel 1|Birge 50)"
    if not re.fullmatch(r"[A-Z]{3}, DECEMBER \d\d(?:ST|ND|RD|TH) \d\d:\d\d [ap]m - "
                        r"\d\d:\d\d [ap]m " + room + "(?: " + room + ")?", value):
        raise ValueError("Review changed exam format")
    return value


def collect(directory, *, dates=False):
    """Use the same public panel parser as the independent EECS and physics ledgers."""
    from university.census.faculty_detail.extension import berkeley_sections as s

    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    policy = RobotFileParser()
    with urlopen(BASE+"robots.txt",timeout=20) as req:
        policy.parse(req.read().decode("utf8").splitlines())
    agents = ("*", "GPTBot", "ChatGPT-User", "OAI-SearchBot")

    def delay(url):
        if not re.fullmatch(re.escape(BASE)+r"(?:content/2026-fall-math-(?:53|54)-[\da-z-]+|sections/associated/\d+)",url):
            raise ValueError("Unrecognized public link")
        if not all(policy.can_fetch(k,url) for k in agents):
            raise ValueError("Stop per robots policy")
        sleep(max(6, *(policy.crawl_delay(k) or 0 for k in agents)))

    def read(row):
        delay(row["url"])
        parent, raw, html = s.main_page(row["url"])
        if parent["class_number"] != row["class_number"] or parent["course"] != row["course"]:
            raise ValueError("Class ID changed")
        return dict(row=project(parent),retrieved=datetime.now(timezone.utc).isoformat(),
                    sha256=sha256(raw).hexdigest()),html

    for rec in berkeley_math.sections():
        if rec["course"] not in COURSES:
            continue
        path = directory / ("math69-"+rec["ccn"]+".json")
        if dates:
            with path.open(encoding="utf8") as stream:
                saved = json.load(stream)
            for child in saved["children"]:
                out = directory / ("math70-"+child["class_number"]+".json")
                if out.exists():
                    continue
                data,_ = read(child)
                with out.open("x",encoding="utf8") as stream:
                    json.dump(data,stream,ensure_ascii=False)
        else:
            if path.exists():
                raise FileExistsError("Use a new directory for a new dated snapshot")
            main, page = read(dict(url=rec["link"],class_number=rec["ccn"],course=rec["course"]))
            parent = main["row"]
            final = final_text(page, s.clean)
            delay(parent["associated_url"])
            children,meta = s.associated(parent)
            data = dict(main=parent,main_sha=main["sha256"],retrieved=main["retrieved"],final=final,
                        children=list(map(project,children)),panel_sha=meta["observed_sha256"],
                        panel_retrieved=datetime.now(timezone.utc).isoformat())
            with path.open("x",encoding="utf8") as stream:
                json.dump(data,stream,ensure_ascii=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch-dir",type=Path,required=True,
                        help="New local directory for public links only, no HTML retained.")
    parser.add_argument("--child-dates",action="store_true",
                        help="Optional second pass on child links from the first pass.")
    args = parser.parse_args()
    collect(args.fetch_dir,dates=args.child_dates)
