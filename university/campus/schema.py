"""Versioned local input. No default inference of availability, rooms or demand."""
from __future__ import annotations
from datetime import date
import re

from .protocol import cohort, unique, freeze


class Invalid(ValueError):
    pass


def check(value, message):
    if not value:
        raise Invalid(message)


def number(value, low=0, high=100_000_000):
    return type(value) is int and low <= value <= high


def token(v):
    return isinstance(v, str) and 0 < len(v) <= 160 and v.strip() == v and v[0] not in "=+@-" and not any(
        ord(c)<32 for c in v)


def tokens(seq, *, empty=True):
    return (isinstance(seq,list) and (empty or len(seq)>0)
            and all(token(t) for t in seq) and len(set(seq))==len(seq))


def day(v):
    if not isinstance(v, str) or date.fromisoformat(v).isoformat()!=v:
        raise Invalid("Expected YYYY-MM-DD")
    return v


def clock(t):
    return bool(isinstance(t,str) and re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]",t))


def _index(rows, label):
    check(isinstance(rows,list),f"{label}: expected an array")
    index, dupe = unique(rows)
    check(not dupe and all(token(k) for k in index),f"{label}: invalid or duplicate ID")
    return index


def _range(r, cal):
    a = day(r.get("first",cal["first"]))
    b = day(r.get("last",cal["last"]))
    check(cal["first"] <= a <= b <= cal["last"], "Interval outside term")


def _slot(row, cal, *, boundary=False):
    check(clock(row["start"]) and (clock(row["end"]) or (boundary and row["end"]=="24:00"))
          and row["start"]<row["end"],"Invalid local clock time")
    if "date" in row:
        check(cal["first"]<=day(row["date"])<=cal["last"] and
              not any(k in row for k in ("days","omit","first","last")), "Invalid one-off date")
    else:
        check(isinstance(row["days"],str) and row["days"] and set(row["days"])<=set("MTWRFSU")
              and len(set(row["days"]))==len(row["days"]), "Invalid weekday pattern")
        _range(row,cal)
        for d in row.get("omit",[]):day(d)


def _availability(person, cal):
    for key in ("available","unavailable"):
        if key in person:
            check(isinstance(person[key],list),f"Invalid {key}")
            for slot in person[key]:_slot(slot,cal,boundary=True)


def _limits(row):
    for name in ("max_minutes","max_daily","max_weekly","min_minutes","max_sections","min_sections"):
        if name in row:
            check(number(row[name]),"Invalid load limit: "+name)


def _registration_sets(c,sections,aliases):
    """A listed enrollment is a whole tuple, never a Cartesian closure."""
    base=set(c["components"])
    extra=c.get("additional_components",[])
    check(tokens(extra) and base.isdisjoint(extra),"Invalid additional component kinds")
    if "registration_sets" not in c:
        check(not extra,"Additional components need explicit registration sets")
        return
    rows=_index(c["registration_sets"],"registration sets")
    used=set()
    for entry in rows.values():
        check(set(entry)<={"id","sections","source","allowed_courses","requires_tags","any_tags",
                           "excludes_tags","credits"} and token(entry.get("source")),
              "Registration set needs a source and recognized fields")
        group=entry["sections"]
        check(tokens(group,empty=False) and set(group)<=sections.keys() and
              all(sections[k]["course"]==c["id"] for k in group),"Foreign or duplicate registration section")
        kinds={sections[k]["component"] for k in group}
        check(len(kinds)==len(group) and base<=kinds<=base.union(extra),
              "Registration set must include every mandatory component once")
        check(len({sections[k]["link"] for k in group if "link" in sections[k]})<=1,
              "Registration set contradicts section links")
        key=frozenset(group)
        check(key not in used,"Duplicate physical registration set")
        used.add(key)
        for label in ("requires_tags","any_tags","excludes_tags"):
            check(tokens(entry.get(label,[]),empty=label!="any_tags" or label not in entry),
                  "Invalid registration eligibility")
        if "allowed_courses" in entry:
            check(tokens(entry["allowed_courses"],empty=False) and
                  all(aliases.get(q)==c["id"] for q in entry["allowed_courses"]),
                  "Registration set references foreign course")
        if "credits" in entry:
            check(number(entry["credits"]),"Invalid registration credits")
    check(len({"credits" in row for row in rows.values()})<=1,"Mixed registration credit conventions")


def _validate(doc):
    check(doc["schema"]=="campus-1","Expected campus-1")
    for key in ("school_id","term","scenario_id"):
        check(token(doc[key]),"Missing identity")
    cal=doc["calendar"]
    first,last=day(cal["first"]),day(cal["last"])
    check(0 <= (date.fromisoformat(last)-date.fromisoformat(first)).days <= 550,"Invalid term length")
    for br in cal.get("breaks",[]):
        check("first" in br and "last" in br,"Missing break dates")
        _range(br,cal)
    for k in ("overrides","windows"):
        used=set()
        for x in cal.get(k,[]):
            check(first<=day(x["date"])<=last and x["date"] not in used,"Invalid calendar exception")
            used.add(x["date"])
            if k=="windows":_slot(x,cal,boundary=True)
            else:check(x["follows"] in list("MTWRFSU"),"Invalid substitution")
    patterns=doc["patterns"]
    check(isinstance(patterns,dict),"Missing authorized patterns")
    for name,slots in patterns.items():
        check(token(name) and isinstance(slots,list) and slots,"Missing constituent meeting")
        for r in slots:_slot(r,cal)
    rooms=_index(doc["rooms"],"rooms")
    teachers=_index(doc["teachers"],"teachers")
    courses=_index(doc["courses"],"courses")
    sections=_index(doc["sections"],"sections")
    grant=doc.get("seat_expansion")
    if "seat_expansion" in doc:
        check(isinstance(grant,dict) and number(grant.get("budget")) and token(grant.get("source"))
              and set(grant)=={"budget","source"},"Seat expansion needs an explicit budget and authority")
    for group in _index(doc.get("seat_pools",[]),"seat pools").values():
        check(tokens(group["sections"],empty=False) and set(group["sections"])<=sections.keys(),
              "Unknown or repeated shared-capacity section")
        check(number(group["capacity"]) and number(group.get("outside",0)),
              "Invalid shared capacity or independent outside use")
        check(token(group["source"]),"Missing authority for shared capacity")
        if "max_open" in group:
            check(number(group["max_open"],0,len(group["sections"])),"Invalid shared opening limit")
        if "max_offered" in group:
            check(number(group["max_offered"]),"Invalid aggregate offered capacity")
    history=doc.get("history",{})
    if history:
        check("incident" in doc or "timetable" in history,"Missing history binding")
        check(first<day(history["cutoff"])<=last and set(history["expired"])<=set(patterns),
              "Invalid cut date")
        check(set(history["delivered"])<=set(sections) and
              set(history["teacher_usage"])<=set(teachers),"Invalid teaching history")
    aliases={}
    for c in courses.values():
        check(number(c["credits"]) and tokens(c["components"],empty=False),"Credits or components missing")
        check(tokens(c.get("aliases",[])),"Invalid aliases")
        for k in [c["id"],*c.get("aliases",[])]:
            check(k not in aliases,"Duplicate cross-list alias "+k)
            aliases[k]=c["id"]
        for k in ("prerequisites","corequisites","excludes","requires_tags","features"):
            check(tokens(c.get(k,[])),"Invalid "+k)
        for k in ("min_sections","max_sections"):
            if k in c:check(number(c[k]),"Invalid course offering bound")
        for component,value in c.get("contact_minutes",{}).items():
            check(component in c["components"]+c.get("additional_components",[]) and number(value,1),
                  "Invalid contact target")
    for c in courses.values():
        _registration_sets(c,sections,aliases)
        check(set(c.get("corequisites",[]))<=set(aliases),"Unknown corequisite")
        for label in ("prerequisite_groups","corequisite_groups"):
            check(isinstance(c.get(label,[]),list),"Expected requirement groups")
            for group in c.get(label,[]):
                choices=group["courses"]
                check(tokens(choices,empty=False) and number(group.get("count",1),1,len(choices)),
                      "Invalid course requirement group")
                if label=="corequisite_groups":
                    check(set(choices)<=aliases.keys(),"Unknown concurrent course")
                unique={aliases.get(x,x) for x in choices}
                check(len(unique)==len(choices) and c["id"] not in unique,
                      "Self reference or duplicated physical equivalent")
    campus_by_building={}
    for r in rooms.values():
        check(number(r["capacity"],1) and token(r["building"]) and token(r["campus"])
              and tokens(r["features"]),"Invalid room: "+r["id"])
        _availability(r,cal)
        check(campus_by_building.setdefault(r["building"],r["campus"])==r["campus"],
              "Building identifiers must be unique across campuses")
    for staff in teachers.values():
        check(number(staff["max_minutes"]) and tokens(staff["qualified"]),"Invalid faculty record")
        _availability(staff,cal)
        _limits(staff)
    for src,dests in doc["travel"].items():
        check(token(src) and isinstance(dests,dict) and all(token(dst) and number(n,0,1440)
              for dst,n in dests.items()), "Invalid travel matrix")
    for s in sections.values():
        if s.get("history_finished"):
            past=history.get("delivered",{}).get(s["id"])
            check(past and past["outstanding"]==0 and s.get("locked")==past["option"],
                  "Historical section lacks a matching immutable teaching record")
        c=courses[s["course"]]
        check(s["component"] in c["components"]+c.get("additional_components",[]),"Unknown component")
        check(tokens(s.get("requires_tags",[])) and tokens(s.get("excludes_tags",[])),
              "Invalid section eligibility")
        if "allowed_courses" in s:
            check(tokens(s["allowed_courses"],empty=False) and
                  all(aliases.get(x)==s["course"] for x in s["allowed_courses"]),
                  "Invalid section course restriction")
        check(number(s["intensity"],1,10) and token(s["intensity_source"]),"Specify load and provenance")
        for n in ("min_size","occupied","prep_minutes","grading_minutes","homework_minutes"):
            check(number(s.get(n,0)),"Negative or invalid workload/capacity")
        workload=("prep_minutes","grading_minutes","homework_minutes")
        if any(k in s for k in workload):
            check(token(s.get("workload_source")),"Specify workload provenance")
        if "prep_key" in s:check(token(s["prep_key"]),"Invalid preparation key")
        for w in s.get("dated_work",[]):
            check(first<=day(w["date"])<=last and token(w.get("source")) and
                  any(k in w for k in workload),"A dated workload needs an in-term date and a source")
            check(all(number(w.get(k,0)) for k in workload),"Invalid dated workload")
        for k in workload:
            if k in s:
                check(sum(w.get(k,0) for w in s.get("dated_work",[]))<=s[k],
                      "Dated work exceeds term total")
        check(tokens(s.get("features",[])),"Unknown feature")
        check(isinstance(s.get("reserves",{}),dict) and all(token(k) and number(v,1)
              for k,v in s.get("reserves",{}).items()),"Bad seat reserves")
        if "link" in s:check(token(s["link"]),"Invalid linked class group")
        if s.get("status","scheduled") not in ("scheduled","cancelled","tba","arranged","async"):
            raise Invalid("Unknown section status")
        options=_index(s["options"],"options")
        check(s.get("locked") in (None,"CLOSED") or s["locked"] in options,"Unknown section lock")
        check("CLOSED" not in options,"Reserved option ID")
        for o in options.values():
            check(number(o["capacity"],1) and tokens(o["teachers"],empty=False)
                  and set(o["teachers"])<=set(teachers),"Unknown instructor or capacity")
            if "increase_from" in o:
                base=options.get(o["increase_from"])
                check(grant and base and "increase_from" not in base and number(base.get("capacity"),1) and
                      base["capacity"]<o["capacity"],"Capacity increment without authorization or valid original")
                ignored={"id","increase_from","capacity"}
                check({k:v for k,v in o.items() if k not in ignored}==
                      {k:v for k,v in base.items() if k not in ignored},
                      "A budgeted capacity option cannot change the teaching arrangement")
            if s.get("status")=="async":
                check(o.get("room") is None and o.get("pattern") is None and number(s.get("async_minutes"),1)
                      and s.get("async_confirmed") is True, "Async needs positive workload and confirmation")
            else:
                check(o["room"] in rooms and o["pattern"] in patterns,"Unknown room or pattern")
        for k in ("required","cancelled"):
            if k in s:check(type(s[k]) is bool,"Invalid section flag")
    members,_,_=cohort(doc)
    for sid,p in members.items():
        check(token(sid),"Bad anonymous ID")
        check(tokens(p.get("continued_sections",[])) and
              set(p.get("continued_sections",[]))<=set(history.get("delivered",{})),"Invalid attendance claim")
        _availability(p,cal)
        if "campus" in p:check(token(p["campus"]),"Invalid campus")
        for key in ("majors","disciplines","features","tags","completed"):
            check(tokens(p.get(key,[])),"Invalid student "+key)
        for key in ("incomplete","protected","graduating"):
            if key in p:check(type(p[key]) is bool,"Invalid student flag")
        if "year" in p:check(token(str(p["year"])),"Invalid year label")
        requests=_index(p.get("requests",[]),"requests")
        for block in _index(p.get("atomic_requests",[]),"atomic requests").values():
            check(set(block)=={"id","requests","source"} and token(block["source"]) and
                  tokens(block["requests"],empty=False) and set(block["requests"])<=requests.keys(),
                  "Unknown or malformed all-or-none request group")
        for req in requests.values():
            check(tokens(req["courses"],empty=False) and number(req.get("count",1),1,len(req["courses"])),
                  "Invalid choice set")
            check(set(req["courses"])<=set(aliases),"Unknown requested course")
            check(tokens(req.get("primary",[])) and set(req.get("primary",[]))<=set(req["courses"]),
                  "Unauthorized preferred course")
            if "mandatory" in req:check(type(req["mandatory"]) is bool,"Invalid request flag")
        if requests and not p.get("incomplete"):
            check(number(p["min_credits"]) and number(p["max_credits"],p["min_credits"]),"Invalid credits")
        check(tokens(p.get("locked_sections",[])) and set(p.get("locked_sections",[]))<=set(sections),
              "Unknown student lock")
    for p in [*members.values(),*teachers.values()]:
        prefs=p.get("preferences",{})
        check(prefs.get("pace") in (None,"compact","spread") and
              all(x in list("MTWRFSU") for x in prefs.get("avoid_days",[])),"Invalid preferences")
    for sec in doc.get("published",{}):
        check(sec in sections and doc["published"][sec] in {o["id"] for o in sections[sec]["options"]},
              "Published option not in authorized choices")
    freeze(doc)
    return True


def validate(doc):
    try:
        return _validate(doc)
    except Invalid:
        raise
    except (KeyError, TypeError, AttributeError, ValueError, IndexError) as e:
        raise Invalid(f"Invalid campus data: {e}") from e
