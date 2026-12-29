"""Optional, post-run class-page cross-check. Retain no instructor text, identifiers or links."""
from __future__ import annotations

from argparse import ArgumentParser
from datetime import datetime, timezone
import json
from time import sleep
import unicodedata

from ...census.faculty_detail.common import get
from ...census.faculty_detail.extension import berkeley_sections as website
from ..linked_followup.source import require
from .evidence import url as registration_url

BASE = "https://econ.berkeley.edu/course/"
ROWS = {
    "21966": ("375", "LEC", "We 3:00pm - 4:59pm", "Evans 648"),
    "21898": ("100A", "LEC", "MoWe 5:00pm - 6:29pm", "Wheeler 150"),
    "19262": ("301", "SEM", "Fr 6:00pm - 6:59pm", None),
    "21923": ("1", "LEC", "MoWe 1:00pm - 1:59pm", "Wheeler 150"),
    "21852": ("140", "LEC", "MoWe 6:30pm - 7:59pm", "Wheeler 150"),
    "21868": ("101A", "LEC", "We 5:00pm - 7:59pm", "Valley Life Sciences 2060"),
}
PAIR = ("21966", "21898")
MEETINGS = {
    "21966": ("W", 900, 1019),
    "21898": ("MW", 1020, 1109),
}
CHECKED = "2026-12-29"


def title(k):
    number, kind, _, _ = ROWS[k]
    return f"2026 Fall ECON {number} 001 {kind} 001"


def department_url(k):
    return BASE + title(k).lower().replace(" ", "-")


def normalized(node):
    return " ".join(unicodedata.normalize("NFKC", " ".join(node.stripped_strings)).casefold().split())


def summary():
    return dict(term="2026-fall", observed=CHECKED, department_pages=len(ROWS),
                shared_profile_and_label=["21966", "21898", "19262", "21923"],
                different_profile=["21852"], no_card=["21868"],
                missing_department_room=["19262"], registration_cross_checks=list(PAIR),
                reported_date_range=["2026-08-26", "2026-12-11"], registered_rooms=["Evans 648", "Wheeler 150"],
                registered_codes=["375", "100A"], registration_displays_match=True,
                independent_identity=None, substitutes=None, release_authority=None,
                official_travel_minutes=None, real_clearance=None)


def check(departments, registration):
    """Only comparisons leave this function. No profile is opened."""
    require(set(departments) == set(ROWS) and set(registration) == set(PAIR), "Different source scope")
    matches, other, absent, no_room = [], [], [], []
    anchor = anchor_label = None
    for k, (_, _, when, room) in ROWS.items():
        h = departments[k]
        require(h.title and h.title.get_text(strip=True).split(" | ")[0] == title(k),
                "Wrong term, subject or section for " + k)

        def values(name):
            return [el.get_text(strip=True) for el in h.select(".field--name-"+name+" .field__item")]

        require(values("ccn") == [k] and values("times") == [when]
                and values("location") == ([room] if room else []), "Changed time or place for " + k)
        if not room:
            no_room.append(k)
        labels = [normalized(n) for n in h.select(".field--name-field-instructors .field__item")]
        cards = h.select(".view-ucb-class-instructors .view-mode--teaser_faculty")
        require(len(cards) <= 1 and len(labels) == 1 and labels[0] not in ("", "staff", "tba", "tbd"),
                "Missing or ambiguous teaching credit for " + k)
        if not cards:
            absent.append(k)
            continue
        ref = cards[0].get("about")
        require(isinstance(ref, str) and ref.startswith("/") and len(ref) > 1
                and not ref.startswith("//"), "Review changed card for " + k)
        if k == PAIR[0]:
            anchor, anchor_label = ref, labels[0]
        if ref == anchor:
            require(labels[0] == anchor_label, "Different instructor text for a matched card")
            matches.append(k)
        else:
            other.append(k)
    for k in PAIR:
        fields, h = registration[k]
        day, start, end = MEETINGS[k]
        require(fields["term"] == "Fall 2026" and fields["course"] == "ECON "+ROWS[k][0]
                and fields["class_number"] == k and fields["mode"] == "In-Person Instruction"
                and fields["url"] == registration_url(k)
                and fields["meetings"] == [dict(days=day, start=start, end=end, room=ROWS[k][3],
                                                first="2026-08-26", last="2026-12-11")],
                "Class portal disagrees for " + k)
        require([normalized(n) for n in h.select(".sf--instructors")] == [anchor_label],
                "Registration instructor display differs for " + k)
    result = summary()
    require(matches == result["shared_profile_and_label"] and other == result["different_profile"]
            and absent == result["no_card"] and no_room == result["missing_department_room"],
            "Different profile equality pattern or coverage")
    return result


def fetch():
    """Inspect public pages in memory, returning aggregate comparisons only."""
    from bs4 import BeautifulSoup
    departments, registration = {}, {}
    for k in ROWS:
        if departments:
            sleep(3)
        try:
            departments[k] = BeautifulSoup(get(department_url(k)), "html.parser")
        except Exception as exc:
            raise ValueError(f"Department page unavailable for {k} ({type(exc).__name__})") from None
    for k in PAIR:
        sleep(3)
        try:
            fields, _, h = website.main_page(registration_url(k))
        except Exception as exc:
            raise ValueError(f"Registration page unavailable for {k} ({type(exc).__name__})") from None
        registration[k] = (fields, h)
    return dict(checked_at=datetime.now(timezone.utc).isoformat(), observed=check(departments, registration))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--fetch", action="store_true", help="Compare eight public class pages in memory")
    print(json.dumps(fetch() if p.parse_args().fetch else dict(recorded=summary()), sort_keys=True))
