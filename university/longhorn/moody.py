"""Extract only capacities, feature indications and provenance from public facility details."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
from urllib.parse import urljoin

from ..campus.protocol import digest
from ..campus.runner import read,save
from ..policies import austin

FILE=Path(__file__).with_name("moody.json")
URL="https://moody.utexas.edu/about/facilities/room-overview"
BUILDINGS={"CMA","CMB","DMC"}


def fields(room,description):
    s=" ".join(description.split())
    if not s.upper().startswith(room+" "):
        raise ValueError("Room heading does not match")
    counts=[int(x) for x in re.findall(r"Capacity:\s*(\d+)",s,re.I)]
    chairs=sorted(set(counts))
    unit="student_seats"
    remark=None
    if room=="DMC 3.208":
        if counts!=[25,6] or "6 perimeter student iMac workstations" not in s or "25 total student chairs" not in s:
            raise ValueError("Check workstation and chair definitions")
        chairs=[25]
        remark="six_perimeter_macs_not_seats_to_add"
    elif room=="CMA 7.160":
        if counts!=[26,27,42,26] or "without tables" not in s or "Seminar Layout" not in s:
            raise ValueError("Review room layout definitions")
        remark="lecture_tables_26_seminar_27_no_tables_42"
        unit="attendee_seats"
    elif room=="CMB 4.116":
        if counts!=[31,30]:
            raise ValueError("Review inconsistent overview and details")
        remark="conflicting_counts"
    elif room=="CMA 4.146":
        if counts:
            raise ValueError("Previously unknown capacity")
        remark="no_posted_capacity"
    elif len(chairs)!=1:
        raise ValueError("Reconcile room capacity first: "+room)
    elif re.search(r"Capacity: \d+ student workstations",s,re.I):
        unit="student_workstations"
    elif re.search(r"Capacity: \d+ attendee seats",s,re.I):
        unit="attendee_seats"
    elif re.search(r"Capacity: \d+ seats \+",s,re.I):
        unit="seats_excluding_presenter"
    accessible=sorted({int(x) for x in re.findall(r"(\d+) wheelchair position",s,re.I)})
    flexible="unconstrained wheelchair seating" in s.lower()
    if len(accessible)>1 or (flexible and accessible):
        raise ValueError("Check wheelchair layout")
    styles=re.findall(r"Room Style: ([A-Za-z ]+),",s)
    kind=(styles[0].lower().replace(" ","_") if styles else None)
    if kind=="seminar_room" and "Perimeter Computer Stations" in s:
        kind="computer_seminar"
    seats=chairs[0] if len(chairs)==1 else None
    return dict(reported=counts,layout_chairs=chairs,unit=unit if counts else None,remark=remark,
                single_value=seats,kind=kind,access="flexible" if flexible else "specified" if accessible else None,
                positions=accessible[0] if accessible else None,
                computer_places=6 if kind=="computer_seminar" else seats if unit=="student_workstations" else None,
                projection_listed="projection" in s.lower(),whiteboard_listed="whiteboard" in s.lower(),
                actual_registration_max=None,booking_rights=None)


def used(rows):
    return Counter(m["building"]+" "+m["room"] for r in rows if r["rank"] in ("upper","lower")
                   for m in r["meetings"] if m["building"] in BUILDINGS and m["room"])


def parse(folder,rows):
    from bs4 import BeautifulSoup
    from bs4 import __version__
    counts=used(rows)
    overview=(folder/"moody.html").read_bytes()
    document=BeautifulSoup(overview,"html.parser")
    links={}
    for a in document.select(".views-row h3 a"):
        room=" ".join(a.get_text(" ",strip=True).upper().split()[:2])
        if room not in counts:
            continue
        if room in links or not a.get("href","").startswith("/about/facilities/room/"):
            raise ValueError("Changed page structure or duplicate record")
        links[room]=urljoin(URL,a["href"])
    if set(links)!=set(counts):
        raise ValueError("Missing room details")
    places={}
    for name,url in sorted(links.items()):
        label="moody-"+name.replace(" ","-")+".html"
        raw=(folder/label).read_bytes()
        doc=BeautifulSoup(raw,"html.parser")
        text=(doc.find("main") or doc).get_text(" ",strip=True)
        data=fields(name,text)
        places[name]=dict(components=counts[name],url=url,file=label,sha256=sha256(raw).hexdigest(),**data)
    return dict(overview=URL,sha256=sha256(overview).hexdigest(),html_parser="beautifulsoup4 "+__version__,
         school_id="utexas.edu",term="2026-fall",retrieved_utc="2026-12-26",
         locator="Facility room detail, Capacity in overview and repeated details, Room Style, Room Features",
         procedure="Exact building and printed room key among UG components, no additional seats for wheelchair positions or presenting staff",
         scope="Physical descriptions at lookup, operation during the printed term and availability unconfirmed",
         edition=austin.DIGEST,places=places,fields_sha=digest(semantic(places)))


def semantic(places):
    return {k:{a:b for a,b in row.items() if a!="sha256"} for k,row in places.items()}


def rooms():
    raw=read(FILE)
    if (raw["overview"]!=URL or raw["edition"]!=austin.DIGEST or
            raw["fields_sha"]!=digest(semantic(raw["places"]))):
        raise ValueError("Facility source or fields changed")
    return raw["places"]


def summary():
    source=rooms()
    fixed={k:r for k,r in source.items() if r["single_value"] is not None}
    return dict(locations=len(source),components=sum(r["components"] for r in source.values()),
       with_capacity_text=sum(bool(r["reported"]) for r in source.values()),
       one_unambiguous_value=len(fixed),components_with_value=sum(r["components"] for r in fixed.values()),
       by_unit=dict(Counter(r["unit"] for r in fixed.values())),flexible_wheelchair=sum(
       r["access"]=="flexible" for r in source.values()),explicit_positions=sum(
       r["access"]=="specified" for r in source.values()),projection_listed=sum(
       r["projection_listed"] for r in source.values()),unknown_booking_rights=len(source),
       verified_term_inventory=None)


def progress_rows():
    yield dict(school_id="utexas.edu",term="2026-fall",scenario_id="communication_classroom_physical_map",
        run_id="austin-moody-20261226",evidence_type="real_partial",status="reference_only",coverage=summary(),
        artifact_path="university/longhorn/moody.json",blocker="no_live_hold_or_registration_rights")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--projection",type=Path)
    p.add_argument("--folder",type=Path)
    p.add_argument("--write",type=Path)
    a=p.parse_args()
    if a.projection or a.folder or a.write:
        if not a.projection or not a.folder:
            p.error("Both projection and facility folder required")
        data=parse(a.folder,austin.sections(a.projection))
        if FILE.exists() and semantic(rooms())!=semantic(data["places"]):
            raise ValueError("Facility fields changed, inspect before publishing another edition")
        if a.write:
            save(a.write,data,pretty=True)
    if FILE.exists():
        print(summary())
