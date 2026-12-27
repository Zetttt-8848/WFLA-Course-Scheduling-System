"""Optional, selective room-label check on identical public files only."""

from __future__ import annotations

from hashlib import sha256
import re
from urllib.error import HTTPError

from ...policies.atlanta import inventory
from .fetch import AGENT, get, rules
from .ledger import NEW, load, reconstruct
from .public import HERE, _text, digest, read, require

ROOMS = "ddd222eb22a8896b16310811b77948b74dd85263510353c5f69a6e533ab42f63"


def sources():
    s = read(HERE / "places.json")
    require(digest(s) == ROOMS, "Review updated building names")
    return s


def crosswalk(rows):
    labels = sources()
    rooms = {r["building_code"] + "|" + r["room"] for r in inventory()}
    unresolved = {k for k, r in rows.items() if r["meetings"][0]["place"] == "other"}
    require(unresolved == set(labels["labels"]), "Place references differ")
    resolved = {}
    for ref, place in labels["labels"].items():
        base, room = place.rsplit(" ", 1)
        key = labels["locations"][base] + "|" + room
        require(key in rooms, "Review unmatched facility")
        resolved[ref] = key
    return resolved


def extract(raw, entry, refs):
    require(sha256(raw).hexdigest() == entry[NEW]["response_sha256"],
            "Different source. Keep the prior room claims.")
    rooms = {}
    html = raw.decode("latin1")
    for block in re.split(r'<th CLASS="ddtitle" scope="colgroup"\s*>', html, flags=re.I)[1:]:
        crn = re.search(r" - (\d{5}) - MATH", _text(block.split("</th>", 1)[0]))[1]
        if crn not in refs:
            continue
        parts = re.split(r"<table\b[^>]*>", block, maxsplit=1, flags=re.I)
        table = re.split(r"</table>", parts[1], maxsplit=1, flags=re.I)[0]
        cells = re.findall(r"<td\b[^>]*>(.*?)</td>", table, re.I | re.S)
        require(len(cells) >= 6 and _text(cells[0]) == "Class", "Check meeting layout")
        place = _text(cells[3])
        require(re.fullmatch(r"[A-Za-z0-9 .&()-]+ [*A-Z0-9-]{1,12}", place), "Check the room label")
        rooms[crn] = place
    require(rooms.keys() == refs, "Unresolved source mismatch")
    return rooms


def inspect():
    d = load()
    listings = reconstruct(d)
    codes = {}
    for k, r in listings.items():
        if r["meetings"][0]["place"] == "other":
            codes.setdefault(r["number"], set()).add(k)
    robots, delay = rules()
    for n, refs in sorted(codes.items()):
        src = d["sources"][n]
        require(robots is None or robots.can_fetch(AGENT, src["url"]),
                "Check source access")
        try:
            raw = get(src["url"], delay)
        except HTTPError:
            raise
        except OSError:
            raw = get(src["url"], delay + 5)
        yield n, extract(raw, src, refs)


if __name__ == "__main__":
    observed = {k: place for _, row in inspect() for k, place in row.items()}
    require(sources()["labels"] == observed, "Recheck room aliases")
    print(len(observed), "resolved course listings")
