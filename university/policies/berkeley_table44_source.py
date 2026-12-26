"""Optional public-link verification of Berkeley table 44. No web calls on import."""
from __future__ import annotations

import argparse
from datetime import datetime,timezone
from hashlib import sha256
import json
from pathlib import Path
from time import sleep
from urllib.request import urlopen
from urllib.robotparser import RobotFileParser

from . import berkeley_physics_links as links, berkeley_table44 as table
from .berkeley_discussions_source import FIELDS


def verify(*,selection="all",delay_seconds=8):
    """Read official linked pages, retain only changed field names and response digests."""
    from university.census.faculty_detail.extension import berkeley_sections as s
    if selection not in ("all","cs","exams"):
        raise ValueError("Choose all, cs or exams")
    policy = RobotFileParser()
    with urlopen(s.BASE+"robots.txt",timeout=20) as page:
        policy.parse(page.read().decode("utf8").splitlines())
    agents = ("*", "GPTBot", "ChatGPT-User", "OAI-SearchBot")

    def wait(url):
        if not url.startswith(s.BASE) or not all(policy.can_fetch(agent,url) for agent in agents):
            raise ValueError("Stop per robots policy")
        sleep(max(8,delay_seconds,*(policy.crawl_delay(k) or 0 for k in agents)))

    final = links._load()
    check = {}
    if selection in ("cs","all"):
        check.update({r["row"]["class_number"]:r for r in table._load()})
    if selection in ("exams","all"):
        check.update({r["row"]["class_number"]:r for r in final["finals"]})
    for key,observed in check.items():
        row = observed["row"]
        wait(row["url"])
        fresh,raw,html = s.main_page(row["url"])
        changed = [k for k in FIELDS if row.get(k)!=fresh.get(k)]
        if key!=fresh["class_number"]:
            raise ValueError("Class ID differs")
        if observed.get("final"):
            if s.clean(html.select_one(".section-content.final-exam"))!=observed["final"]:
                changed.append("final")
            if observed.get("tentative_room_labels"):
                notes = s.clean(html.select_one("#section-class-notes"))
                if not all(label in notes for labels in observed["tentative_room_labels"] for label in labels):
                    changed.append("tentative_room_labels")
        digest = sha256(raw).hexdigest()
        yield dict(ccn=key,kind="class",source=row["url"],retrieved=datetime.now(timezone.utc).isoformat(),
                   changed=changed,sha256=digest,same_response=digest==observed["sha256"])
    if selection in ("exams","all"):
        labs = links._rows()
        for ccn,observed in final["reverse_panels"].items():
            row = labs[ccn]
            if row["associated_url"]!=observed["source"]:
                raise ValueError("New panel address")
            wait(row["associated_url"])
            fresh,meta = s.associated(row)
            changed = sorted(r["class_number"] for r in fresh)!=sorted(observed["linked_ccns"])
            digest = meta["observed_sha256"]
            yield dict(ccn=ccn,kind="panel",source=row["associated_url"],
                       retrieved=datetime.now(timezone.utc).isoformat(),
                       changed=["linked_ccns"] if changed else [],
                       sha256=digest,same_response=digest==observed["sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-online",choices=("all","cs","exams"),required=True)
    parser.add_argument("--output",type=Path,required=True)
    args = parser.parse_args()
    with args.output.open("x",encoding="utf8",newline="\n") as stream:
        for row in verify(selection=args.verify_online):
            print(json.dumps(row),file=stream,flush=True)
