"""Fall 2026 positive room observations and Economics retiming screens. Absence is unknown."""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import unicodedata

from university.census.faculty_detail.extension import berkeley_econ_current as reg
from university.census.faculty_detail.extension import berkeley_econ_finals as exams
from . import berkeley_econ_source as source, berkeley_machine_structures as prev
from .berkeley_cbtf import MATH
from . import berkeley_additions as extra, berkeley_booking as booking, teaching_dates, load_profiles

FILE = Path(__file__).with_name("berkeley-room-audit.json")
DIGEST = "149be9af8e2cf1bd7896aa3188a044076862d1c37a4e413d5c88714e62462d6c"
ROOMS = ("Valley Life Sciences 2060","Wheeler 150")
TARGETS = {"ECON 101A":"21868","ECON 140":"21852"}
LOGIN_NOTICE = "https://registrar.berkeley.edu/sites/default/files/pdf/CS_Room_Assignment_Checklist.pdf#page=4"
NEW = {"22473","20882","27459"}


def snapshot():
    raw = FILE.read_text(encoding="utf8")
    if sha256(raw.encode()).hexdigest()!=DIGEST:
        raise ValueError("Review room and staff summary version")
    data = json.loads(raw)
    checks = {r["row"]["class_number"]:r["row"] for r in data["checks"]}
    if len(checks)!=len(data["checks"]):
        raise ValueError("Duplicate registration check")
    for panel in data["panels"]:
        if panel["url"]!=checks[panel["key"]]["associated_url"]:
            raise ValueError("Check panel source")
        for child in panel["hits"]:
            direct = checks[child["class_number"]]
            if any(child[k]!=direct[k] for k in ("course","kind","section","limit","waitlist_limit")):
                raise ValueError("Review targeted panel")
            for m,n in zip(child["meetings"],direct["meetings"],strict=True):
                if m["room"] not in ROOMS or any(m[k]!=n[k] for k in ("room","days","start","end")):
                    raise ValueError("Review target room or time difference")
    return data


def verify_staff_local(raw_pages):
    """Replay a four-page comparison in memory. Do not return any label or person-derived hash."""
    data = snapshot()["econ"]
    labels = {}
    public = []
    pages = list(raw_pages)
    if len(pages)!=len(data["pages"]):
        raise ValueError("Use all department pages in published order")
    for page,raw in enumerate(pages,1):
        for item,cell in source.table_rows(raw,page):
            public.append(item)
            if cell.select("a,br"):
                raise ValueError("Review multi-label rendering before comparison")
            label = " ".join(unicodedata.normalize("NFKC",source.clean(cell)).casefold().split())
            if label in ("tba","staff","to be announced","the staff") or re.search(r"@|https?:",label):
                label = ""
            labels[item["ccn"]] = label
    if public!=json.loads(source.FILE.read_text(encoding="utf8"))["offerings"] or len(labels)!=len(public):
        raise ValueError("Department offering projection differs")
    result = {}
    for key,record in data["coincidence"].items():
        matches = [k for k,x in labels.items() if x and x==labels[key]]
        result[key] = matches==record["matched"] and all(not labels[k] for k in record["unknown_discussions"])
    return result


def staff():
    """Whole normalized credit cells matched in this four-page department list only."""
    data = snapshot()["econ"]
    if not data["matched_fixture"] or sum(p["n"] for p in data["pages"])!=344:
        raise ValueError("Department fixture changed")
    rows = {r["ccn"]:r for r in json.loads(source.FILE.read_text(encoding="utf8"))["offerings"]}
    for ccn,v in data["coincidence"].items():
        related = [rows[k] for k in v["matched"] if k!=ccn]
        yield dict(course=rows[ccn]["course"],lecture_ccn=ccn,
                   comparison="normalized_whole_nonempty_credit_cell",scope="economics_344_public_rows",
                   pages=[r["url"] for r in data["pages"]],unknown_discussions=v["unknown_discussions"],
                   matched_other_scheduled=[r for r in related if r["days"]],
                   matched_other_untimed=[r for r in related if not r["days"]],
                   unique_person_confirmed=None,ta_assignments_verified=None,staff_available=None)


def target_checks():
    """All independently rechecked leads, including current pages placing a class elsewhere."""
    data = snapshot()
    parents = {ch["class_number"]:p for p in data["panels"] for ch in p["hits"]}
    for item in data["checks"]:
        r = item["row"]
        ccn = r["class_number"]
        m, = r["meetings"]
        yield dict(ccn=ccn,course=r["course"],component=r["kind"],section=r["section"],
                   **m,source=r["url"],retrieved=item["retrieved"],section_limit=r["limit"],
                   panel_parent=parents.get(ccn,{}).get("key"),panel_source=parents.get(ccn,{}).get("url"),
                   target_room=m["room"] in ROOMS)


def _observation(v,calendar,space):
    room = v["room"]
    seats,source_url = space[room]
    if not (0<=v["start"]<v["end"]<1440 and v["first"]<=v["last"]):
        raise ValueError("Check room, clock and date bounds")
    slot = booking.slot(v["days"],booking._clock(v["start"]),booking._clock(v["end"]))
    end = booking._minutes(slot["room_end"])
    days = tuple(d for d in teaching_dates(calendar,v["days"]) if v["first"]<=d<=v["last"])
    return dict(**v,room_end=end,candidate_dates=days,nominal_ceiling=seats,room_source=source_url,
                new_to_previous_weekly_ledger=v["ccn"] in NEW,approved_occupancy=None,
                actual_attendance=None,teaching_occurrence_verified=None)


def meetings():
    """Minute-of-day clock. The printed end and corrected room_end are separate fields."""
    checked = {r["ccn"]:r for r in target_checks() if r["target_room"]}
    for record in reg.class_rows():
        if len(record["meetings"])!=1:
            if any(m["room"] in ROOMS for m in record["meetings"]):
                raise ValueError("Review multiple target-room meetings for one CCN")
            continue
        m, = record["meetings"]
        if m.get("room") not in ROOMS:
            continue
        checked[record["ccn"]] = dict(ccn=record["ccn"],course=record["course"],component=record["component"],
                                     section=record["section"],**m,source=record["source"],
                                     retrieved=record["retrieved_utc"],section_limit=record["displayed"]["limit"],
                                     panel_parent=None,panel_source=None,target_room=True)
    calendar = load_profiles()["berkeley.edu"]
    space = extra.spaces()
    earlier = [r for r in prev.enhanced() if r["raw_room"] in ROOMS]
    known = set()
    for r in earlier:
        ccn = r["ccn"]
        if ccn in known or ccn in NEW:
            raise ValueError("Review prior CCN")
        known.add(ccn)
        match = checked.pop(ccn,None)
        if match is None:
            first,last = ((r["first"],r["last"]) if r.get("first") else r["historical_dates"][0])
            match = dict(ccn=ccn,course=r["course"],section=r["section"],component=r["component"],
                         days=r["days"],start=booking._minutes(r["start"]),end=booking._minutes(r["end"]),
                         room=r["raw_room"],first=first,last=last,source=r["registration_source"],
                         retrieved=r.get("retrieved") or r.get("registration_checked"),
                         section_limit=r.get("section_limit",r["historical_limit"]),panel_parent=None,
                         panel_source=None,target_room=True)
        elif (any(r[k]!=match[k] for k in ("course","section","component","days"))
              or r["raw_room"]!=match["room"] or booking._minutes(r["start"])!=match["start"]
              or abs(booking._minutes(r["end"])-match["end"])>1):
            raise ValueError("Review prior room or meeting mismatch")
        yield _observation(match,calendar,space)
    if set(checked)!=NEW:
        raise ValueError("Review changed incremental roster")
    for r in checked.values():
        yield _observation(r,calendar,space)


def _overlap(a,b):
    return bool(set(a["days"]) & set(b["days"])) and max(a["start"],b["start"])<min(a["room_end"],b["room_end"])


def math51_lab():
    """Optional attendance does not release a scheduled room."""
    lab, = [r for r in target_checks() if r["panel_parent"]=="27289"]
    if (lab["ccn"],lab["room"],lab["days"],lab["start"],lab["end"])!=("27459",ROOMS[1],"TR",1020,1109):
        raise ValueError("Review MATH 51 lecture 002 discussion location")
    return dict(lab,course_source=MATH,course_location_label="Wheeler Auditorium",
                room_end=1110,optional_attendance=True,attendance_counts_for_grade=False,
                use="open_discussion_lab",room_released=None)


def conflicts(room,days,start,end,*,exclude_ccn=None,rows=None):
    """Inclusive start and exclusive room_end in local minutes. This screen cannot certify vacancies."""
    if (room not in ROOMS or not days or not set(days)<=set("MTWRF") or len(set(days))!=len(days)
            or type(start) is not int or type(end) is not int or not 0<=start<end<=1440):
        raise ValueError("Expected target room, weekday codes and minute interval")
    proposal = dict(days=days,start=start,room_end=end)
    for r in meetings() if rows is None else rows:
        if r["room"]!=room or r["ccn"]==exclude_ccn or not _overlap(proposal,r):
            continue
        days_hit = "".join(d for d in days if d in r["days"])
        yield dict(ccn=r["ccn"],course=r["course"],component=r["component"],days=days_hit,
                   start=max(start,r["start"]),room_end=min(end,r["room_end"]),source=r["source"])


def moves():
    """Historical proposal in current room. Final group is guidance, not an approved change."""
    rows = list(meetings())
    locations = {r["ccn"]:r["room"] for r in rows}
    credit = {r["lecture_ccn"]:r for r in staff()}
    actual = {r["ccn"]:r["posted"] for r in exams.course_rows() if r["ccn"] in credit}
    discussions = {}
    for r in reg.class_rows():
        if r["component"]=="DIS" and r["course"] in TARGETS:
            discussions[r["ccn"]] = [dict(m,room_end=m["end"]+int(m["end"]%30==29))
                                      for m in r["meetings"] if m["days"]]
    for spec in exams.historical_slot_guidelines():
        ccn = TARGETS[spec["course"]]
        room = locations[ccn]
        info = credit[ccn]
        clashes = list(conflicts(room,spec["days"],spec["start"],spec["room_end"],exclude_ccn=ccn,rows=rows))
        dis_clashes = [k for k in info["unknown_discussions"] if any(_overlap(spec,m) for m in discussions[k])]
        if info["matched_other_scheduled"]:
            raise ValueError("Review new staff evidence")
        yield dict(spec,ccn=ccn,room=room,room_conflicts=clashes,
                   coincident_credit_other_known_conflicts=[],
                   coincident_credit_untimed_ccns=[r["ccn"] for r in info["matched_other_untimed"]],
                   unknown_ta_ccns=info["unknown_discussions"],overlapping_own_discussions=dis_clashes,
                   current_posted_exam=actual[ccn],guide=exams.GROUPS,policy=exams.SCHEDULING,
                   common_final=spec["course"] in exams.COMMON,room_available=None,staff_available=None,
                   eligibility=None,authorized_move=None)


def summary():
    rows = list(meetings())
    plans = list(moves())
    return dict(observed_ccns=len(rows),by_room=dict(Counter(r["room"] for r in rows)),
                extra_ccns=sorted(NEW),direct_check_count=len(list(target_checks())),
                panel_children_screened=sum(p["found"] for p in snapshot()["panels"]),
                verified_department_rows=sum(p["n"] for p in snapshot()["econ"]["pages"]),
                missing_discussion_credits=sum(len(r["unknown_discussions"]) for r in staff()),
                historical_moves=len(plans),observed_room_clashes=sum(bool(r["room_conflicts"]) for r in plans),
                complete_room_inventory=None,available_slots=None)


def progress_rows():
    yield dict(school_id="berkeley.edu",term="2026-fall",scenario_id="econ_room_and_staff_retiming",
               run_id="berkeley-room-audit-v1-20261226",evidence_type="real_partial",
               artifact_path="university/policies/BERKELEY_ROOM_AUDIT.md",status="reference_only",
               blocker="additional_room_use_and_teaching_team_availability_unknown",coverage=summary())


if __name__=="__main__":
    print(json.dumps(summary(),indent=2))
