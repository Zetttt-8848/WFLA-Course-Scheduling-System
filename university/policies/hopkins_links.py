"""Independent CS Fall 2026 cross-check. Local projections are never overwritten.

annotations() returns {(course, section): review}. Tickets are registration labels,
not physical classes. Credit exclusion is distinct from co-listing or class identity.
"""
from collections import Counter, defaultdict
import json
from . import hopkins_cs

CHECKED = "2026-12-26"
SOURCE = hopkins_cs.URL
CO_LISTED = ("EN.601.485","EN.601.685","AS.050.375","AS.050.675")
# Only statements explicitly restricting credit. No numerical 4xx -> 6xx inference.
_CREDIT = (
    "230 231", "315 415 615", "340 440 640", "405 EN.650.624", "406 606",
    "412 612", "414 614", "420 620", "421 621", "425 625", "429 629",
    "433 633", "438 638", "439 639", "443 643", "445 645", "447 647 747",
    "449 649 749", "454 654", "455 655", "457 657", "460 660", "461 661 761",
    "463 663 763", "464 664", "465 665", "467 667", "468 668", "471 671",
    "473 673", "475 675", "477 677", "478 678", "479 679", "482 682",
    "487 687", "490 690", "493 693", "497 697", "498 698",
)
CREDIT_GROUPS = tuple(tuple(("EN.601."+c if c.isdecimal() else c) for c in line.split())
                      for line in _CREDIT) + (CO_LISTED,)
# Declared equivalent graduate versions, no assertion about physical delivery or pool size.
SAME_CONTENT = {"EN.601.464":"EN.601.664","EN.601.482":"EN.601.682"}
# Selected prerequisites only. All groups required, one alternative per group.
_ML = ("EN.601.475","EN.601.675","EN.601.482","EN.601.682")
_INTRO = (("EN.601.226",),("EN.601.229",),("EN.601.280",))
_PRIOR = {
    "257":(("EN.601.220",),("EN.601.226",),("linear_algebra",)),
    "280":(("EN.601.220","EN.601.226"),),
    "315":(("EN.601.226",),),"415":(("EN.601.226",),),
    "340":_INTRO,"440":_INTRO,"406":(("EN.601.414","EN.601.614"),),
    "428":(("EN.601.226",),("EN.601.229",)),
    "460":(_ML,),"464":(("EN.601.226",),),
    "485":(("calculus_I",),("programming_experience",)),
    "487":(("EN.601.475","EN.601.675"),),"489":(_ML,),
    "497":(("EN.601.220",),("EN.601.226",),("calculus_III",),("linear_algebra",),("probability",)),
    "498":(_ML,("EN.601.463","EN.601.663","EN.601.495","EN.601.695","EN.530.420")),
}
CS = ("CS_major","CS_minor")
CE = CS+("CE_major","CE_minor")
CIS = ("CIS_minor","Robotics_minor")
THREE = ("CompMed_minor",)+CIS
APPROVAL = ("instructor_approval",)
_OTHER = {
    ("257",1):CS,("280",1):CS,("280",2):CS,("447",2):("CompMed_minor",),
    ("449",1):("CS_unspecified",),("449",2):APPROVAL,("454",2):CIS,
    ("455",1):CE+THREE,("455",2):APPROVAL,("457",1):CE+CIS,
    ("461",2):THREE,("463",2):CIS,("464",2):CIS,("473",1):("CS_major","CogSci_major"),
    ("475",2):THREE,("478",1):("CS_major",),("482",2):THREE,("485",1):APPROVAL,
    ("490",1):CS,("490",2):("KSAS_and_instructor_approval",),("490",3):("CS_major",),
    ("EN.660.410",1):("CS_major_and_junior_or_senior","instructor_approval"),
}
# Per-row clock checks. Match the department's 12-hour readings to the explicit
# AM/PM in the university search. The department defaults omitted ends to 50 min.
_SLOTS = {
    "a":"MWF 10:00 10:50","b":"MWF 11:00 11:50","c":"MWF 15:00 16:15",
    "d":"MW 12:00 13:15","e":"MW 13:30 14:45","f":"MW 15:00 16:15",
    "g":"MW 16:30 17:45","h":"F 16:30 17:20","i":"TR 09:00 10:15",
    "j":"TR 12:00 13:15","k":"TR 13:30 14:45","l":"TR 15:00 16:15",
    "m":"TR 16:30 17:45","n":"M 16:30 19:00","o":"T 16:30 19:00",
    "p":"T 18:00 19:30","q":"R 15:00 17:30",
}
# Contiguous comparisons by search position. Department limits only. Values
# struck out as revisions are ignored unless the section itself was struck out.
_REVIEW = (
    (990, "Lower", (
        ("257","a",28),("280","d e",39,39),
    )),
    (759, "Upper", (
        ("315","l",30),("340","j",10),("405","a",15),("406","o",10),
        ("412","j",10),("414","l",30),("415","l",15),("420","m",45),
        ("421","e",35),("425","j",30),("428","d",20),("429","e",29),
        ("433","k l",40,40),("438","g",15),("439","m",25),("440","j",9),
        ("443","d",25),("445","f",25),("447","i i",40,5),("449","f f",20,5),
        ("454","l l",10,5),("455","k k",37,3),("457","b",25),("460","m",10),
        ("461","n n k",40,5,45),("463","j j",15,10),("464","k k",55,8),
        ("465","cp",30),("467","i",25),("468","k",25),("471","i",40),
        ("473","k",20),("475","c c",40,5),("477","f",10),("478","l",15),
        ("479","j",30),("482","gh gh",45,5),("485","i",15),("487","f",12),
        ("489","e",30),("490","l l n",35,5,40),("493","d",18),("497","f",10),
        ("498","q",5),
    )),
    (71, "Upper", (("AS.050.375","i",None),)),
    (835, "Upper", (("EN.660.410","d",19),)),
)
# Mismatches only. Original P43 reference values, independent of the CS table.
_DIFFERENCES = {
    ("412",1):7,("414",1):25,("429",1):25,("439",1):16,("443",1):20,
    ("445",1):10,("447",1):30,("455",1):22,("455",2):1,("457",1):15,
    ("460",1):13,("465",1):10,("485",1):8,("490",3):35,("493",1):13,
    ("497",1):12,("498",1):2,
}


def _new():
    for start,level,rows in _REVIEW:
        pos = start
        for label,slots,*caps in rows:
            if len(caps)!=len(slots.split()):
                raise ValueError("Slot count")
            course = "EN.601."+label if label.isdecimal() else label
            for i,(limits,codes) in enumerate(zip(caps,slots.split()),1):
                page = (pos-1)//30+1
                url = (f"https://courses.jhu.edu/?page={page}&levels="
                       f"{level}+Level+Undergraduate&terms=Fall+2026")
                key = label,i
                yield dict(course=course,section=f"{i:02d}",row_in_level=pos,
                           search_limit=5 if label=="AS.050.375" else _DIFFERENCES.get(key,limits),
                           department_limit=limits,search_source=url,source=SOURCE,
                           audience=() if label=="AS.050.375" else _OTHER.get(key,CE),
                           intervals=[dict(zip(("days","start","end"),_SLOTS[c].split())) for c in codes],
                           struck=key in {("280",1),("464",2)},explicit_cancel=key==("280",1),
                           matching_basis=("co_listed_course" if label=="AS.050.375" else
                                           "section_label" if len(caps)>1 or label=="478" else
                                           "single_section_candidate"))
                pos += 1


def annotations():
    """New review dimension for old keys. Never replace a registered section, cap or clock."""
    result = {}
    for raw in (*hopkins_cs.facts(),*_new()):
        c,sec = raw["course"],raw["section"]
        key = c,sec
        if key in result:
            raise ValueError("Duplicate review key")
        explicit = raw.get("explicit_cancel",False)
        limit = raw["department_limit"]
        difference = None if limit is None else raw["search_limit"]!=limit
        linked = CO_LISTED if c in CO_LISTED else ()
        reasons = []
        if explicit:
            reasons.append("department_canceled")
        elif raw["struck"]:
            reasons.append("section_struck")
        if difference:
            reasons.append("limit_conflict")
        if linked:
            reasons.append("co_listed_pool_unverified")
        group = next((g for g in CREDIT_GROUPS if c in g),())
        result[key] = dict(
            school_id="jhu.edu",term="2026-fall",course=c,section=sec,checked=CHECKED,
            source=SOURCE,search_source=raw["search_source"],row_in_level=raw["row_in_level"],
            matching_basis=raw.get("matching_basis","section_label" if c not in
                                   {"EN.601.124"} else "single_section_candidate"),
            explicit_cancel=explicit,struck=raw["struck"],limit_conflict=difference,
            search_limit=raw["search_limit"],department_limit=limit,intervals=raw["intervals"],
            clock_difference=False,authorized_replacement=None,shared_physical_class=None,
            shared_seat_pool=None,registration_verified=None,seat_available=None,
            co_listed=linked,department_group_limit=68 if linked else None,
            same_content=SAME_CONTENT.get(c),credit_at_most_one=group,
            barred_after=("EN.601.787",) if c=="EN.601.487" else (),
            initial_audience=tuple(raw["audience"]),no_expiry=raw.get("no_expiry",False),
            selected_prerequisites=_PRIOR.get(c.removeprefix("EN.601.")),
            open_annotation=raw.get("open_annotation",False),
            incoming_first_year_only=raw.get("incoming_first_year_only",False),
            release_date=None,review_fields=reasons)
    return result


def verify(rows):
    """Reconcile the P43 reference subset, failing closed on a changed snapshot."""
    cards,seen = annotations(),set()
    groups = defaultdict(set)
    for r in rows:
        key = r["course"],r["section"]
        if key not in cards:
            continue
        if key in seen:
            raise ValueError("Repeated registration key")
        seen.add(key)
        a = cards[key]
        if (a["school_id"],a["term"],a["row_in_level"],a["search_source"],a["search_limit"])!=(
             r["school_id"],r["term"],r["row_in_level"],r["source"],r["section_max"]):
            raise ValueError("Changed registration fields")
        clocks = lambda seq: sorted((v["days"],v["start"],v["end"]) for v in seq)
        if clocks(a["intervals"])!=clocks(r["intervals"]):
            raise ValueError("Changed clocks")
        if a["co_listed"]:
            groups[a["co_listed"]].add((r["location"],tuple(sorted(
                (t["first"],t["last"],t["days"],t["start"],t["end"]) for t in r["intervals"]))))
    if seen!=cards.keys() or any(len(v)!=1 for v in groups.values()):
        raise ValueError("Missing key or differing co-list schedule")
    return summary()


def summary():
    cards = list(annotations().values())
    reasons = Counter(x for a in cards for x in a["review_fields"])
    return dict(reviewed_keys=len(cards),courses=len({a["course"] for a in cards}),
                credit_groups=len(CREDIT_GROUPS),intervals=sum(len(a["intervals"]) for a in cards),
                reasons=dict(reasons),department_limit_missing=sum(a["department_limit"] is None for a in cards),
                struck_including_canceled=sum(a["struck"] for a in cards),
                review_keys=sum(bool(a["review_fields"]) for a in cards),clock_differences=0,
                authorized_replacements=None,student_eligibility=None)


def progress_rows():
    yield dict(school_id="jhu.edu",term="2026-fall",scenario_id="cs_department_crosscheck",
               run_id="jhu-links-v1-20261226",evidence_type="real_partial",status="reference_only",
               blocker="cancellation_limits_and_crosslisting_need_review_no_proven_seat_pool",
               artifact_path="university/policies/HOPKINS_LINKS.md",coverage=summary())


if __name__=="__main__":
    print(json.dumps(list(progress_rows()),indent=2))
