"""Post-freeze check of four class pages. No names, roster or HTML are archived."""
from __future__ import annotations

from argparse import ArgumentParser
from datetime import date, timedelta
from time import sleep

from ...census.faculty_detail.extension import berkeley_sections
from ...campus.protocol import digest
from .source import sources, require

ROOT = "https://classes.berkeley.edu/content/2026-fall-econ-"
CHECKED = "2026-12-29"
OBSERVED = "93e6f5e4f6ca2a3c72b39748d373e72ea0a6fceec434c379d68eeef7a56e1651"
PAGES = {
    "21966": "375-001-lec-001",
    "21898": "100a-001-lec-001",
    "19262": "301-001-sem-001",
    "21942": "198-003-grp-003",
}


def expected():
    data, _, holds, _, _, _ = sources()
    off = {h.key.split("/")[0]: h for h in holds if h.key.split("/")[0] in PAGES}
    require(set(off) == set(PAGES) - {"21898"}, "Missing shared label or external room")
    result = {}
    for k, suffix in PAGES.items():
        if k in off:
            item = off[k]
            course = item.course
            pattern = {f: getattr(item, f) for f in ("days", "start", "end", "room")}
        else:
            course = data[k]["course"]
            m, = data[k]["meetings"]
            pattern = {f: m[f] for f in ("days", "start", "end", "room")}
        # Direct-page observations on December 29, independent of solver data.
        pattern.update(first="2026-08-26", last="2026-12-11")
        result[k] = dict(term="Fall 2026", course=course, class_number=k,
                         mode="In-Person Instruction", meetings=[pattern], url=ROOT + suffix)
    return result


def verify(observed):
    facts = expected()
    require(set(observed) == set(facts), "Class scope changed")
    for k, v in observed.items():
        require(v == facts[k], "Check direct class page " + k)
    require(digest(observed) == OBSERVED, "Direct schedule projection differs")
    labels = sources()[1]["21898"]
    outside, = [r for r in sources()[2] if r.key == "21966/1"]
    require(set(labels) & set(outside.credits), "Missing shared credit observation")
    before, = facts["21966"]["meetings"]
    after, = facts["21898"]["meetings"]
    require(before["room"] and after["room"]
            and before["room"].split()[0] != after["room"].split()[0]
            and before["end"] % 60 == 59, "Unexpected teaching transition")
    window = after["start"] + 10 - (before["end"] + 1)
    term = sources()[5]["calendar"]
    start = date.fromisoformat(term["first"])
    dates = []
    for i in range((date.fromisoformat(term["last"]) - start).days + 1):
        day = start + timedelta(days=i)
        d = day.isoformat()
        if (day.weekday() == 2 and all("W" in item["days"] and item["first"] <= d <= item["last"]
                                      for item in [before, after])
                and not any(b["first"] <= d <= b["last"] for b in term["breaks"])):
            dates.append(d)
    return dict(checked=CHECKED, pages=len(facts), shared_days=len(dates), transition_min=window,
                deficit_at_15=max(0, 15 - window), unknown_room=sum(
                    not entry["meetings"][0]["room"] for entry in facts.values()),
                authorization=None, confirmed_identity=None)


def fetch():
    found = {}
    for key, fields in expected().items():
        if found:
            sleep(4)
        observed, _, _ = berkeley_sections.main_page(fields["url"])
        found[key] = {name: observed[name] for name in fields}
    return found


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--fetch", action="store_true", help="Repeat the public-page comparison")
    args = cli.parse_args()
    print(verify(fetch() if args.fetch else expected()))
