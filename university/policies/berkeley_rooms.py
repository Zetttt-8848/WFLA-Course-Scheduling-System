"""Public Berkeley Disability Access & Compliance building directories."""
from argparse import ArgumentParser
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import time
from urllib.request import Request, urlopen
from urllib.parse import urljoin


SITE = "https://odac.berkeley.edu"
INDEX = SITE + "/wayfinding/campus-buildings"
# Left keys match EECS timetable building names. Paths selected from INDEX.
PATHS = {
    "Cory": "/wayfinding/campus-buildings/cory-hall",
    "Dwinelle": "/wayfinding/campus-buildings/dwinelle-hall",
    "Wheeler": "/wayfinding/campus-buildings/wheeler-hall",
    "Pimentel": "/wayfinding/campus-buildings/pimentel-hall",
    "Social Sciences Building": "/wayfinding/campus-buildings/social-sciences-building-ssb",
    "Etcheverry": "/wayfinding/campus-buildings/etcheverry-hall",
    "Valley Life Sciences": "/wayfinding/campus-buildings/valley-life-sciences-building",
    "Physics Building": "/wayfinding/campus-buildings/physics-building",
    "Hearst Gym": "/wayfinding/campus-buildings/hearst-memorial-gymnasium",
    "Barker": "/wayfinding/campus-buildings/barker-hall",
    "Giannini": "/wayfinding/campus-buildings/giannini-hall",
    "Genetics & Plant Bio": "/wayfinding/campus-buildings/genetics-plant-biology",
    "Hearst Field Annex": "/wayfinding/campus-buildings/hearst-field-annex",
    "Anthro/Art Practice Bldg": "/wayfinding/campus-buildings/anthropology-art-practice",
    "Stanley": "/wayfinding/campus-buildings/stanley-hall",
    "Lewis": "/wayfinding/campus-buildings/lewis-hall",
    "Wurster": "/wayfinding/campus-buildings/bauer-wurster-hall",
    "Latimer": "/wayfinding/campus-buildings/latimer-hall",
    "Hearst Mining": "/wayfinding/campus-buildings/hearst-memorial-mining-building",
    "Haviland": "/wayfinding/campus-buildings/haviland-hall",
    "Jacobs Hall": "/wayfinding/campus-buildings/jacobs-hall",
    "Li Ka Shing": "/wayfinding/campus-buildings/li-ka-shing-center",
    "Hildebrand": "/wayfinding/campus-buildings/hildebrand-hall",
    "Moffitt Library": "/wayfinding/campus-buildings/moffitt-library",
    "Morgan": "/wayfinding/campus-buildings/morgan-hall",
    "Mulford": "/wayfinding/campus-buildings/mulford-hall",
    "Joan and Sanford I. Weill": "/wayfinding/campus-buildings/weill-hall",
}


def extract(building):
    from bs4 import BeautifulSoup

    url = SITE + PATHS[building]
    time.sleep(10.5)  # respect ODAC's ten-second crawl delay
    req = Request(url, headers={"User-Agent": "University timetable research/1.0"})
    with urlopen(req, timeout=25) as response:
        if response.geturl() != url:
            raise ValueError("Changed ODAC building URL")
        raw = response.read()
        retrieved = datetime.now(timezone.utc).isoformat(timespec="seconds")
    page = BeautifulSoup(raw, "html.parser")
    rooms = []
    for card in page.select("div.node-teaser"):
        a = card.select_one('a[href*="/classrooms/"]')
        if not a:
            continue
        link = urljoin(url, a["href"])
        heading = " ".join(card.select_one("h3").stripped_strings)
        txt = " ".join(card.stripped_strings)
        if not link.startswith(SITE + "/") or "@" in heading or "@" in link:
            raise ValueError("Review room source")

        def value(label):
            m = re.search(label + r" Capacity\s*:?\s*(\d+)\b", txt, re.I)
            return int(m[1]) if m else None

        rooms.append({
            "label": heading, "url": link, "maximum": value("Maximum"),
            "standard": value("Standard"),
            "tags": [v for v in ("ADA-Instructor Accessible", "ADA-Student Accessible",
                                  "AV-Assistive Listening", "AV-Course Capture",
                                  "AV-Connection-HDMI") if v in txt],
        })
    return {"building": building, "source": url, "retrieved": retrieved,
            "response_sha256": sha256(raw).hexdigest(), "rooms": rooms}


def pack(directory, destination):
    """Assemble fetched facts without retrying unavailable directories."""
    buildings, missing = [], []
    for key, route in PATHS.items():
        path = directory / (route.split("/")[-1] + ".json")
        if not path.is_file():
            missing.append(key)
            continue
        src = json.loads(path.read_text("utf8"))
        if src["building"] != key or src["source"] != SITE + route:
            raise ValueError("Unexpected ODAC building")
        buildings.append(src)
    data = {
        "school_id": "berkeley.edu", "term": "2026-fall", "edition": "未标学期",
        "source": INDEX, "fields": ["Maximum Capacity", "Standard Capacity", "Features"],
        "buildings": buildings, "missing": missing,
    }
    with destination.open("x", encoding="utf8") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=1)
        stream.write("\n")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--dest", type=Path, required=True)
    parser.add_argument("--pack", type=Path)
    args = parser.parse_args()
    args.dest.mkdir(parents=True, exist_ok=True)
    if args.pack:
        pack(args.dest, args.pack)
        return
    for building, route in PATHS.items():
        path = args.dest / (route.split("/")[-1] + ".json")
        if path.exists():
            continue
        try:
            snapshot = extract(building)
        except (OSError, ValueError) as exc:
            print(building, type(exc).__name__, getattr(exc, "code", None), flush=True)
            if getattr(exc, "code", None) in (401, 403, 429):
                raise
            continue
        with path.open("x", encoding="utf8") as stream:
            json.dump(snapshot, stream, indent=1, ensure_ascii=False)
        print(building, len(snapshot["rooms"]), flush=True)


if __name__ == "__main__":
    main()
