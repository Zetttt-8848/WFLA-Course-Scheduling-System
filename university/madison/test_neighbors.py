"""The intervention may change the range of choices, never the total supply."""
from copy import deepcopy

import pytest

from .neighbors import build,expand,immutable,eligible_rooms,crosswalk
from .reassign import original,prepare,placements


def test_no_transfer_no_new_choices_or_obstructions():
    base=build("no-walk")
    for arm in ("same-building","shared-book"):
        d,info=expand(base,arm)
        assert d["sections"]==base["sections"]
        assert not info["threatened"] and not info["obstructions"]


def test_cache_replays_before_change_and_room_permissions_are_nested():
    c,base,first,old,protected=next(original())
    assert len(protected)==840
    small,info,before=prepare(base,first,old,"same-building")
    wide,extended,after=prepare(base,first,old,"shared-book")
    assert info["extra_options"]>0 and extended["extra_options"]>info["extra_options"]
    assert info["threatened"]==extended["threatened"]
    assert placements(wide,before,after)==[]
    def options(doc):
        return {(row["id"],opt["pattern"],opt["room"]) for row in doc["sections"] for opt in row["options"]}
    assert options(base)<options(small)<options(wide)
    assert len(eligible_rooms(wide))==32 and len(wide["teachers"])==129
    assert wide["fig"]["blocked"]==base["fig"]["blocked"]
    assert wide["students"]==base["students"]


def test_new_location_cannot_smuggle_another_post_or_seats():
    base=build()
    d,_=expand(base,"same-building")
    sec=next(r for r in d["sections"] if r["options"] and r["options"][-1]["id"].startswith("near-"))
    row=sec["options"][-1]
    old=deepcopy(row)
    for field,value in [("capacity",1),("teachers",["NEW"]),("room","elsewhere"),("pattern","NEW")]:
        row[field]=value
        with pytest.raises(ValueError,match="Unauthorized"):
            immutable(base,d)
        row.update(old)
    d["students"].pop()
    with pytest.raises(ValueError,match="Ledger"):
        immutable(base,d)


def test_optional_requests_are_explicit_not_cartesian():
    a=crosswalk(build("reference"))
    b=crosswalk(build("option-requests"))
    assert len(a["FIG-52"])==1 and len(b["FIG-52"])==4
    assert all(len(ids)==len(a["FIG-52"][0])+1 for ids in b["FIG-52"])
    assert all(b[key]==rows for key,rows in a.items() if key not in ("FIG-21","FIG-52","FIG-56"))
