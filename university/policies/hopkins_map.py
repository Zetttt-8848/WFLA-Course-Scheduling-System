"""Homewood wayfinding references. Preserve ambiguous labels and dated capacity conflicts."""
from collections import Counter
import json
from . import hopkins_rooms as kit

CHECKED = "2026-12-26"
MAP = "https://www.jhu.edu/assets/uploads/2014/10/homewood_campus_map.pdf#page=1"
IT = ("https://jhfre.jhu.edu/wp-content/uploads/2025/04/"
      "APPENDIX-E-ADMINISTRATION-TABLE-BUILDING-DESIGNATORS-IT@JH-April-2024.pdf")
DIRECTIONS = "https://jhfre.jhu.edu/about/maps-directions/wayfinding-app/"
PHYSICS = "https://physics-astronomy.jhu.edu/wp-content/uploads/sites/11/2025/02/PA_Handbook_2024_1.pdf#page=16"
FORUM = "https://teaching.jhu.edu/provosts-delta-teaching-forum-2025/"
CEREMONY = "https://commencement.jhu.edu/frequently-asked-questions/"
ISPEED25 = "https://www.bme.jhu.edu/wp-content/uploads/2025/06/2025-JHU-ISPEED-Homewood-Campus-Handbook.pdf#page=17"
ISPEED23 = "https://ei.jhu.edu/wp-content/uploads/2023/06/JHU-ISPEED-Homewood-Campus-Handbook-2023.pdf#page=17"

# Reviewed name matches only. Legacy IT designators and building codes have a separate namespace.
_EXACT = (
    ("Ames",10,"F3","AM","0013"),
    ("Croft",27,"E3","CR","0053"),
    ("Gilman",31,"F3","GI","0014"),
    ("Hackerman",35,"E3","HK","0089"),
    ("Hodson",36,"F2","HO","0077"),
    ("Krieger",47,"F3","KR","0012"),
    ("Latrobe",48,"F3","LA","0006"),
    ("Maryland",53,"F3","MD","0008"),
    ("Mudd",60,"G3","MH","0045"),
    ("Olin",64,"F2","OL","0052"),
    ("Remsen",71,"G3","RE","0017"),
    ("Shaffer",77,"E3","SA","0007"),
    ("Shriver",78,"E3","SH","0004"),
)
_EXTRA = (
    ("Clark Hall",25,"E2","CL","0076"),
    ("Mason Hall",54,"E2","MS","0090"),
    ("Wolman Hall",90,"F5","WO","0032"),
    ("Homewood Field",40,"I3",None,None),
    ("Jenkins-Mergenthaler Hall",43,"G3","JM","0016"),
    ("Bloomberg Center for Physics and Astronomy",16,"H2",None,None),
    ("Bloomberg Student Center",17,"F4",None,None),
    ("Greenhouse & Greenhouse South",34,"F2",None,None),
    ("Wyman Building 1",91,"D2","W1","0969"),
    ("Wyman Building 2",92,"D2","W2","0097"),
    ("Wyman Building 3",93,"D2","W3","0099"),
)
_UNRESOLVED = {
    "Bloomberg": ("ambiguous_name",(16,17)),
    "Greenhouse": ("combined_map_entry",(34,)),
    "Greenhouse South": ("combined_map_entry",(34,)),
    "Mergenthaler": ("possible_wing",(43,)),
    "Jenkins": ("possible_wing",(43,)),
    "Wyman Park": ("possible_complex",(91,92,93)),
}
_BLOOMBERG_OLD = {"168":44,"172":20,"176":34,"178":20,"274":45,"275":22,"278":45}
_WALKS = (
    ("Mason Hall","Homewood Field",12,12,0.5,MAP,"undated_map"),
    ("Wolman Hall","Clark Hall",5,10,None,ISPEED25,"summer_2025"),
    ("Scott-Bates Commons","Clark Hall",5,10,None,ISPEED23,"summer_2023"),
)


def buildings():
    """Partial map index. Identifiers are map-version dependent."""
    for label,idx,grid,designator,code in (*_EXACT,*_EXTRA):
        title = label+" Hall" if (label,idx,grid,designator,code) in _EXACT else label
        yield dict(school_id="jhu.edu",campus="Homewood",map_label=title,map_no=idx,grid=grid,
                   designator=designator,building_code=code,map_source=MAP,checked=CHECKED,
                   code_source=IT if code else None,code_edition="2024-04" if code else None)


def lookup(label):
    """Only approved labels or full map titles. Do not collapse wings, ambiguous labels or complexes."""
    target = {n:n+" Hall" for n,*_ in _EXACT}.get(label,label)
    state,ids = _UNRESOLVED.get(label,("unknown",()))
    candidates = []
    for b in buildings():
        if b["map_label"] == target:
            candidates = [b]
            state = "exact_name" if target==label else "hall_suffix"
            break
        if b["map_no"] in ids:
            candidates.append(b)
    return dict(label=label,state=state,candidates=candidates,
                resolved=candidates[0] if state in {"exact_name","hall_suffix"} else None)


def room_references():
    """Map each KIT label. Bloomberg references are evidence by room, not blanket aliases."""
    for r in kit.rooms():
        ref = lookup(r["building"])
        evidence = [kit.SOURCE, MAP]
        if r["building"]=="Bloomberg":
            source = {"272":CEREMONY,"276":FORUM}.get(r["room"])
            if source or r["room"] in _BLOOMBERG_OLD:
                evidence.append(source or PHYSICS)
                ref = dict(ref, state="room_corroboration",
                           resolved=next(b for b in ref["candidates"] if b["map_no"]==16))
        yield dict(room_id=r["room_id"],capacity=r["capacity"],building=r["building"],
                   renovation_notice=r["renovation_notice"],map_reference=ref,sources=evidence,
                   confirmed_term_use=None)


def capacity_checks():
    """Historical room codes compared to current directory, including one-sided observations."""
    now = {r["room"]:r["capacity"] for r in kit.rooms() if r["building"]=="Bloomberg"}
    for key in sorted(now.keys() | _BLOOMBERG_OLD.keys()):
        a,b = _BLOOMBERG_OLD.get(key),now.get(key)
        status = ("kit_only" if a is None else "older_only" if b is None else
                  "same_value" if a==b else "different_values")
        yield dict(room_id="Bloomberg "+key,older_capacity=a,kit_capacity=b,comparison=status,
                   older_source=PHYSICS,kit_source=kit.SOURCE,verified_term_capacity=None)


def transfer(origin,destination,*,gap=None):
    """Directed published estimates only. No speed extrapolation, reverse trip, or hard pass/fail."""
    if gap is not None and (type(gap) is not int or gap<0):
        raise ValueError("Use a nonnegative integer gap in minutes, or None")
    left,right = lookup(origin),lookup(destination)
    a,b = left["resolved"],right["resolved"]
    same_entry = a["map_no"]==b["map_no"] if a and b else None
    same_grid = a["grid"]==b["grid"] if a and b else None
    estimate = None
    for start,end,low,high,miles,source,scope in _WALKS:
        if (start,end)==(origin,destination):
            estimate = dict(low_min=low,high_min=high,miles=miles,source=source,scope=scope,
                            gap_minus_estimate=(gap-high,gap-low) if gap is not None else None)
    return dict(origin=left,destination=right,same_entry=same_entry,same_grid=same_grid,
                estimate=estimate,gap_min=gap,verified_feasible=None,wayfinding=DIRECTIONS)


def summary():
    refs = list(room_references())
    math = list(kit.math_references())
    return dict(room_labels=len(refs),room_matches=dict(Counter(r["map_reference"]["state"] for r in refs)),
                math_intervals=len(math),
                math_matches=dict(Counter(lookup(r["published_place"])["state"] for r in math)),
                bloomberg_checks=dict(Counter(r["comparison"] for r in capacity_checks())),
                directed_examples=len(_WALKS),verified_room_to_room_times=None)


def progress_rows():
    yield dict(school_id="jhu.edu",term="2026-fall",scenario_id="homewood_building_crosswalk",
               run_id="jhu-map-v1-20261226",evidence_type="real_partial",status="reference_only",
               blocker="unresolved_building_names_historical_capacity_conflicts_no_verified_door_times",
               artifact_path="university/policies/HOPKINS_MAP.md",coverage=summary())


if __name__=="__main__":
    print(json.dumps(list(progress_rows()),indent=2))
