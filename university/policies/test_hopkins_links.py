from copy import deepcopy
import os

import pytest

from . import hopkins, hopkins_links as h


def test_revisions_and_strikes_are_distinct():
    cards = h.annotations()
    assert len(cards)==83
    assert h.summary()["intervals"]==92
    assert len({r["course"] for r in cards.values()})==55
    assert {k for k,r in cards.items() if r["explicit_cancel"]}=={("EN.601.280","01")}
    assert {k for k,r in cards.items() if r["struck"]}=={
        ("EN.601.104","04"), ("EN.601.280","01"), ("EN.601.464","02")}
    assert cards["EN.601.464","01"]["department_limit"]==55
    assert not cards["EN.601.464","01"]["struck"]
    assert sum(bool(r["limit_conflict"]) for r in cards.values())==19
    assert cards["EN.601.498","01"]["department_limit"]==5
    assert cards["EN.601.498","01"]["search_limit"]==2
    assert not any(r["authorized_replacement"] for r in cards.values())
    assert cards["EN.601.280","02"]["initial_audience"]==h.CS


def test_credit_and_seat_constraints_are_independent():
    cards = h.annotations()
    a,b = cards["EN.601.485","01"],cards["AS.050.375","01"]
    assert a["co_listed"]==b["co_listed"]==h.CO_LISTED
    assert (a["search_limit"],a["department_limit"],b["search_limit"])==(8,15,5)
    assert b["department_limit"] is None and b["limit_conflict"] is None
    assert a["shared_seat_pool"] is b["shared_physical_class"] is None
    assert not cards["EN.601.340","01"]["co_listed"]
    assert cards["EN.601.340","01"]["credit_at_most_one"]==("EN.601.340","EN.601.440","EN.601.640")
    assert not cards["EN.601.428","01"]["credit_at_most_one"]
    assert cards["EN.601.487","01"]["barred_after"]==("EN.601.787",)
    assert cards["EN.601.498","01"]["selected_prerequisites"][1][-1]=="EN.530.420"
    assert cards["EN.601.464","01"]["same_content"]=="EN.601.664"
    assert len(cards["EN.601.465","01"]["intervals"])==2
    assert len(cards["EN.601.482","02"]["intervals"])==2


def test_verify_detects_clock_and_version_changes():
    rows = [dict(a,section_max=a["search_limit"],source=a["search_source"],
                 location="Homewood",intervals=[dict(t,first="a",last="b") for t in a["intervals"]])
            for a in h.annotations().values()]
    assert h.verify(rows)==h.summary()
    for changed in (rows[:-1],rows+[rows[0]]):
        with pytest.raises(ValueError):
            h.verify(changed)
    changed = deepcopy(rows)
    changed[0]["intervals"][0]["start"]="09:02"
    with pytest.raises(ValueError):
        h.verify(changed)
    changed = deepcopy(rows)
    changed[-2]["location"]="Other"
    with pytest.raises(ValueError):
        h.verify(changed)
    changed = deepcopy(rows)
    changed[-2]["section_max"]=91
    with pytest.raises(ValueError):
        h.verify(changed)


def test_optional_local_comparison():
    folder = os.environ.get("WFLA_JHU_OBSERVATIONS")
    if folder:
        rows = list(hopkins.sections(folder))
        assert h.verify(rows)==h.summary()
        cards = h.annotations()
        screened = [r for r in rows if not r["review_fields"]]
        extra = [r for r in screened if cards.get((r["course"],r["section"]),{}).get("review_fields")]
        assert len(screened)==1797 and len(extra)==20
        assert sum(r["section_max"] for r in extra)==316
        assert {r["location"] for r in extra}=={"Homewood Campus"}
