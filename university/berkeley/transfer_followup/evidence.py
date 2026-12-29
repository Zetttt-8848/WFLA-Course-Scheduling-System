"""Recheck a small aggregate projection. Never archive HTML, named credits or individual records."""
from __future__ import annotations

from argparse import ArgumentParser
from functools import lru_cache
import re
from time import sleep

from ...campus.protocol import digest
from ...census.faculty_detail.extension import berkeley_sections as website
from ...policies import berkeley_booking as book, berkeley_machine_structures as places
from ..linked_followup.source import exams, require, sources

ROOT = "https://classes.berkeley.edu/content/2026-fall-econ-"
ODAC = "https://odac.berkeley.edu/wayfinding/campus-buildings/"
CHECKED = "2026-12-29"
PAGES = {
    "21966": ("375", "23:05:24", "9aba8b77e61e7e67f7f152981dc43442ce36bc45bd72e1709c85ed0da86a3dcf"),
    "21898": ("100a", "23:07:11", "41c15effc7cf3cf5887ce3b2146ca90f3abfa5db42ffb43219c21b98afdccce9"),
    "21852": ("140", "23:08:04", "52f4528823e76175666d072305b1b88d837f4d8ca8132e2dd9cd8a782032d310"),
}
EVANS = {
    "02": 28, "03": 36, "04": 28, "05": 24, "06": 28, "07": 22, "09": 36, "10": 237,
    "31": 20, "35": 20, "39": 20, "41": 20, "45": 20, "47": 20, "51": 20,
    "55": 20, "60": 102, "61": 20, "65": 15, "70": 35, "71": 28, "72": 20, "75": 28,
    "81": 28, "85": 28, "87": 28,
}
WHEELER = {"maximum": 744, "standard": 741}
FIELDS = ("course", "class_number", "mode", "meetings", "limit", "enrolled",
          "consent_required", "units", "open", "waitlisted", "url", "term")


def url(k):
    return ROOT + PAGES[k][0] + "-001-lec-001"


def expected():
    data, _, outside, _, _, _ = sources()
    other, = [h for h in outside if h.key == "21966/1"]
    result = {}
    for k, (code, _, _) in PAGES.items():
        if k == "21966":
            fields = ("room", "start", "end", "days", "first", "last")
            meeting = {f: getattr(other, f) for f in fields}
            counts = dict(limit=50, enrolled=24, open=26, waitlisted=0)
            exam = []
        else:
            meeting, = data[k]["meetings"]
            counts = {n: data[k]["displayed"][n] for n in ("limit", "enrolled", "open", "waitlisted")}
            exam = [{"21898": "FRI, DECEMBER 18TH 03:00 pm - 06:00 pm RSF Fieldhouse Dwinelle 145",
                     "21852": "MON, DECEMBER 14TH 03:00 pm - 06:00 pm Pimentel 1"}[k]]
        result[k] = dict(term="Fall 2026", course="ECON " + code.upper(), class_number=k,
                         mode="In-Person Instruction", meetings=[meeting], url=url(k),
                         consent_required=False, units=2.0 if k == "21966" else 4.0,
                         exam=exam, **counts)
    return result, EVANS, WHEELER


def fetch():
    from bs4 import BeautifulSoup
    from ...census.faculty_detail.common import get
    item = {}
    for k in PAGES:
        if item:
            sleep(4)
        row, _, h = website.main_page(url(k))
        item[k] = {f: row[f] for f in FIELDS}
        item[k]["exam"] = [website.clean(x) for x in h.select(".section-content.final-exam")]

    def text(key):
        page = BeautifulSoup(get(ODAC + key + "-hall"), "html.parser")
        return " ".join((page.find("main") or page).stripped_strings)

    rooms = re.findall(r"(\d+) Evans Maximum Capacity (\d+)", text("evans"))
    require(len(rooms) == len(set(k for k, _ in rooms)), "Duplicate room")
    row, = re.findall(r"Wheeler 150 \(Auditorium\) Maximum Capacity (\d+) Standard Capacity (\d+)",
                      text("wheeler"))
    return item, {k: int(v) for k, v in rooms}, dict(maximum=int(row[0]), standard=int(row[1]))


@lru_cache(maxsize=1)
def additional():
    """Add all previously out-of-scope uses of Evans 648. Unknown dates reserve the full term."""
    covered = {h.key for h in sources()[2]}
    rows = []
    for item in places.enhanced():
        code = item["key"] + "/" + str(item["occurrence"])
        if item["physical_room"] == "Evans 648" and code not in covered:
            require(not item.get("first") and len(item.get("historical_dates") or []) <= 1,
                    "Recheck split outside meeting")
            rows.append((code, item["days"], item["start"], item["end"]))
    require(("21932/1", "M", "15:30", "17:29") in rows, "Review ECON 271 booking")
    return tuple(sorted(rows))


def check(data):
    pages, evans, wheeler = data
    require(set(pages) == set(PAGES) and all(digest(pages[k]) == PAGES[k][2] for k in PAGES)
            and evans == EVANS and wheeler == WHEELER, "Page projection changed")
    need = pages["21898"]["limit"]
    require(len(evans) == 26 and max(evans.values()) < need == 510 <= min(wheeler.values())
            and "648" not in evans, "Review room limits")
    guides = {}
    for r in exams.course_rows():
        key = r["ccn"]
        if key in ("21898", "21852"):
            posted = r["posted"]
            require(posted == exams._posted(pages[key]["exam"]) and r["guide_time_matches"],
                    "Review final")
            guides[key] = r["guide"]["group"]
            require(all(exams.guide_group(r["course"], "MW", t) == guides[key] for t in book.ANY[90]),
                    "Unresolved final group")
    require(guides == {"21898": 19, "21852": 3}, "Changed exam basis")
    return dict(checked=CHECKED, class_projection=digest(pages), evans_rooms=len(evans),
                evans_max=max(evans.values()), wheeler=wheeler, additional_evans=len(additional()),
                extra_sha256=digest(additional()), external_enrolled=pages["21966"]["enrolled"],
                deadlines=book.deadlines(), confirmed_permits=None, guides=guides)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true")
    print(check(fetch() if parser.parse_args().fetch else expected()))
