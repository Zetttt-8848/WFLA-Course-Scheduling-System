"""Optional verification of 38 public UC Berkeley table-44 section pages."""
from __future__ import annotations

import argparse
from datetime import datetime,timezone
from hashlib import sha256
import json
from pathlib import Path
import re
from time import sleep
from urllib.request import urlopen
from urllib.robotparser import RobotFileParser

from . import berkeley_load as load

ACTIVITIES = {
    "discussion":"DIS","lecture":"LEC","laboratory":"LAB","outside work":"outside",
    "instructor presentation":"LEC","instructional experiences":"LAB","the exchange":"DIS"
}


def hours(value):
    """Parse the institution's displayed order, including the inconsistent 8 to 7."""
    out = {}
    pattern = r"(\d+)(?: to (\d+))? hours? of ("+"|".join(ACTIVITIES)+r")\b"
    for a,b,label in re.findall(pattern,value):
        key = ACTIVITIES[label]
        if key in out:
            raise ValueError("Multiple workload versions need review")
        out[key] = (int(a),int(b or a))
    if not out:
        raise ValueError("No workload units found")
    return out


def verify():
    """Read public pages only. Report hashes and changed fields, never individuals or HTML."""
    from university.census.faculty_detail.extension import berkeley_sections as s
    policy = RobotFileParser()
    with urlopen(s.BASE+"robots.txt",timeout=18) as stream:
        policy.parse(stream.read().decode("utf8").splitlines())
    agents = ("*", "GPTBot", "ChatGPT-User", "OAI-SearchBot")
    for old in load.rechecks():
        url = old["source"]
        if not url.startswith(s.BASE+"content/2026-fall-") or not all(policy.can_fetch(a,url) for a in agents):
            raise ValueError("Public page unavailable")
        sleep(max(9,*(policy.crawl_delay(a) or 0 for a in agents)))
        record,raw,html = s.main_page(url)
        heading = next(x for x in html.select("section.collapsable")
                       if s.clean(x.select_one("h3"))=="Hours & Workload")
        note = s.clean(html.select_one("#section-class-notes"))
        (meeting,) = record["meetings"]
        if (record["class_number"]!=old["ccn"] or record["term"]!="Fall 2026"
                or record["course"]!=old["course"]):
            raise ValueError("Section ID changed")
        differences = {k for k,v in dict(limit=record["limit"],meeting_location=meeting["room"],
                       has_notes=bool(note)).items() if old[k]!=v}
        if hours(s.clean(heading))!=load.HOURS[old["course"]]:
            differences.add("hours")
        digest = sha256(raw).hexdigest()
        yield dict(ccn=old["ccn"],source=url,retrieved=datetime.now(timezone.utc).isoformat(),
                   changed=sorted(differences),sha256=digest,same_response=digest==old["sha256"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-online",type=Path,required=True,help="New local JSONL output")
    args = parser.parse_args()
    with args.verify_online.open("x",encoding="utf8",newline="\n") as stream:
        for item in verify():
            print(json.dumps(item),file=stream,flush=True)
