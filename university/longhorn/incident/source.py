"""Verify local P82/P83/room sources. Never fetch, cache or log individual records."""
from __future__ import annotations

from collections import Counter
from datetime import date, timedelta
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path
import re

from ...campus.protocol import digest
from ...campus.runner import read
from ...policies import austin, austin_notes, austin_rotation
from .. import holds, moody

HERE = Path(__file__).resolve().parents[1]
CFG = read(HERE / "interruption.json")
ROOMS = read(moody.FILE)
if (digest(CFG) != "5072cf05c1f5abc27164f3df27f27a4bc460c0dc5bda30e348e9313feda1eb20"
        or digest(ROOMS) != "fef8f60d1188509e1bdf65e5c99a057eb65848936826360238d8f87189d71054"):
    raise ValueError("A different Austin protocol or facility edition requires a new study")


class Text(HTMLParser):
    """Independent of Beautiful Soup and the original room parser."""

    def __init__(self):
        super().__init__()
        self.pieces = []
        self.inside = False

    def handle_starttag(self, tag, attrs):
        if tag == "main":
            self.inside = True

    def handle_endtag(self, tag):
        if tag == "main":
            self.inside = False

    def handle_data(self, data):
        if self.inside:
            self.pieces.append(" ".join(data.split()))


def reviewed(name, raw, old):
    """Check capacity, units, type and accessibility. Distinguish a feature label from Yes."""
    page = Text()
    page.feed(raw.decode("utf8"))
    page.close()
    text = " ".join(" ".join(page.pieces).split())
    if not text.upper().startswith(name + " "):
        raise ValueError("Room heading changed")
    counts = [int(x) for x in re.findall(r"Capacity:\s*(\d+)", text)]
    numbers = set(counts)
    if "perimeter student iMac workstations" in text:
        if counts != [25, 6] or "25 seminar seats" not in text:
            raise ValueError("Chairs and stations require separate review")
        numbers = {25}
    value = next(iter(numbers)) if len(numbers) == 1 else None
    kind = re.findall(r"Room Style: ([^,]+),", text)
    styles = {"Classroom": "classroom", "Seminar Room": "computer_seminar",
              "Computer Classroom": "computer_classroom", "Studio": "studio",
              "Conference Room": "conference_room"}
    unit = None
    explicitly_labelled = " ".join(re.findall(r"Capacity:\s*(\d+[^,+]+)", text))
    unit_conflict = ("attendee seats" in text and "student seats +" in text)
    if counts:
        if "student workstations" in explicitly_labelled:
            unit = "student_workstations"
        elif "attendee seats" in explicitly_labelled:
            unit = "attendee_seats"
        elif "student seats" in explicitly_labelled or "total student chairs" in explicitly_labelled:
            unit = "student_seats"
        elif "seats + 1 presenter" in text:
            unit = "seats_excluding_presenter"
        else:
            raise ValueError("Unclassified room capacity unit")
    positions = {int(x) for x in re.findall(r"(\d+) wheelchair position", text)}
    flexible = "unconstrained wheelchair seating" in text
    if len(positions) > 1 or (positions and flexible) or len(kind) > 1:
        raise ValueError("Room description needs review")
    access = "specified" if positions else "flexible" if flexible else None
    derived = dict(reported=counts, single_value=value, unit=unit, kind=styles[kind[0]] if kind else None,
                   access=access, positions=next(iter(positions), None))
    if any(old[k] != v for k, v in derived.items()):
        raise ValueError("Detail fields disagree for " + name)
    board = re.findall(r"Whiteboard: (Yes|No)\b", text)
    display = re.findall(r"Display: (.*?) Audio:", text)
    pcs = re.findall(r"User/Attendee PC Count and Type: (.*?) Document Camera:", text)
    if counts and any(len(group) != 1 for group in (board, display, pcs)):
        raise ValueError("Missing or ambiguous equipment detail for " + name)
    platform = None
    pc = pcs[0] if pcs else None
    match = re.fullmatch(r"(\d+) (Mac|Windows) Workstations", pc or "")
    if match:
        if int(match[1]) != old["computer_places"]:
            raise ValueError("Seat and workstation confusion")
        platform = match[2]
    elif old["computer_places"] or (counts and pc not in ("No User PCs", "none") and old["kind"] != "studio"):
        raise ValueError("Missing workstation detail")
    return dict(old, unit_conflict=unit_conflict, board_detail=board[0] if board else None,
                board_extra="Extras - Whiteboard" in text,
                projector_detail=("projector" in display[0].lower()) if display else None,
                platform=platform)


def equipment(folder, rows, *, equivalent_html=False):
    """Preserve original fields, cross-check bytes and parse features by a second route."""
    folder = Path(folder)
    parsed = moody.parse(folder, rows)
    original = moody.rooms()
    if (parsed["fields_sha"] != ROOMS["fields_sha"]
            or moody.semantic(parsed["places"]) != moody.semantic(original)):
        raise ValueError("Changed room index, features, or print count")
    same = parsed["sha256"] == ROOMS["sha256"] and all(
        r["sha256"] == parsed["places"][k]["sha256"] for k, r in original.items())
    if not same and not equivalent_html:
        raise ValueError("Room source bytes differ from the frozen snapshot")
    places = {k: reviewed(k, (folder / r["file"]).read_bytes(), r) for k, r in original.items()}
    return places, same


@lru_cache(maxsize=64)
def teaching_days(pattern):
    """Calendar check without using the policies package's weekday expander."""
    first, end = date(2026, 8, 24), date(2026, 12, 7)
    answer = []
    while first <= end:
        if ("MTWRFSU"[first.weekday()] in pattern and first != date(2026, 9, 7)
                and not date(2026, 11, 23) <= first <= date(2026, 11, 28)):
            answer.append(first.isoformat())
        first += timedelta(days=1)
    return tuple(answer)


def intake(projection, notes, folder, *, equivalent_html=False):
    """Cross-check all original components before selecting any incident."""
    rows = austin_notes.sections(projection, notes)
    places, exact = equipment(folder, rows, equivalent_html=equivalent_html)
    for row in rows:
        if any(x["building"] in CFG["buildings"] for x in row["unattached_rooms"]):
            raise ValueError("Unattached Moody room cannot be treated as available")
        for m in row["meetings"] + row["extra_meetings"]:
            if m["building"] not in CFG["buildings"]:
                continue
            if (m.get("candidate_basis", m["date_basis"]) != "regular_projection"
                    or not m["days"] or not m["room"] or not m["start"] or not m["end"]
                    or tuple(m.get("candidate_dates", m["dates"])) != teaching_days(m["days"])
                    or austin.rank_units(row["course"], row["division"])[0] != row["rank"]):
                raise ValueError("This edition requires new date, room or level review")
    components = list(holds.blocks(rows))
    variants = []
    for basis in austin_rotation.BASES:
        variants.append(tuple(x for x in holds.split_rooms(components, rows, basis)
                              if x.building in CFG["buildings"]))
    if len(variants) != 2 or variants[0] != variants[1]:
        raise ValueError("P85 phases differ inside Moody")
    items = variants[0]
    ug = Counter(" ".join(x.location) for x in items if x.ug)
    if (ug != {k: v["components"] for k, v in places.items()} or len(ug) != 38 or sum(ug.values()) != 576
            or len(items) != 686 or any(not x.timed for x in items)):
        raise ValueError("Printed inputs do not match the frozen reference")
    proof = dict(pdf=austin.DIGEST, projection=austin.manifest()["projection_sha256"],
                 notes=austin_notes.manifest()["notes_sha256"], room_snapshot=digest(ROOMS),
                 equipment=digest(places), rooms=len(places), ug_components=sum(ug.values()),
                 other_components=len(items) - sum(ug.values()), rotation_variants_equal=True,
                 incomplete_clocks=0, source_pages=1 + len(places))
    return rows, items, places, proof, exact
