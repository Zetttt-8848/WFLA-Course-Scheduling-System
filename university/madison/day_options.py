"""Expand only the registered 50-minute discussion days on the same room ledger."""
from copy import deepcopy

from ..campus.choices import minute,occurrence
from ..campus.fixtures import slot
from ..campus.protocol import digest
from ..campus.schema import validate
from .instance import time_string
from .ledger import DAYS
from .neighbors import eligible_rooms,permits


def extend(base,prior):
    if digest(base)!=prior["input_hash"]:
        raise ValueError("Unverified source for the discussion adjustment")
    doc=deepcopy(base)
    doc["scenario_id"]+="-days"
    rooms=eligible_rooms(base)
    patterns=doc["patterns"]
    cal=doc["calendar"]
    sizes={}
    def count(t):
        key=tuple(sorted(t.items()))
        if key not in sizes:
            sizes[key]=len(occurrence(t,cal))
        return sizes[key]
    for section in doc["sections"]:
        sid=section["id"]
        selected=prior["open"].get(sid,"CLOSED")
        if section.get("locked") not in (None,selected):
            raise ValueError("Prior placement contradicts a lock")
        if section.get("locked"):
            continue
        if selected=="CLOSED" or section["component"]!="DIS":
            section["locked"]=selected
            continue
        options=section["options"]
        installed=next(o for o in options if o["id"]==prior["open"][sid])
        events=patterns[installed["pattern"]]
        if len(events)!=1:
            section["locked"]=selected
            continue
        original,=events
        if len(original["days"])!=1 or minute(original["end"])-minute(original["start"])!=50:
            section["locked"]=selected
            continue
        if any(o["id"]!=selected and o["room"]==installed["room"] for o in options):
            raise ValueError("Unregistered time alternative in the source")
        times=count(original)
        for weekday in DAYS["days"]:
            for begin in DAYS["starts"]:
                t=slot(weekday,begin,time_string(minute(begin)+50))
                if t==original or count(t)!=times or not times:
                    continue
                key=f'DIS-{weekday}-{begin.replace(":","")}'
                if patterns.setdefault(key,[t])!=[t]:
                    raise ValueError("Period conflict")
                if any(patterns[o["pattern"]]==[t] and o["room"]==installed["room"] for o in options):
                    continue
                alt=dict(installed,id=key,pattern=key)
                if permits(doc,alt,rooms[alt["room"]]):
                    options.append(alt)
    validate(doc)
    return doc,dict(prior,input_hash=digest(doc))
