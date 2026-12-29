"""Check the released data and challenge the totals with independent mutations."""
from copy import deepcopy

import pytest

from .release import RELEASE, audit, expected, replay, _parts
from .workbook import derive


def test_the_published_workbook_can_be_rebound_offline():
    payload=RELEASE.read_bytes()
    assert audit(payload)==dict(sheets=9,filters=9,cells=13387,formulas=136,links=1583,urls=44)
    # ZIP compression may differ between operating systems. Contents must agree.
    assert _parts(replay(payload))==_parts(payload)


def test_census_programs_and_shared_faculty_are_distinct():
    d=derive()
    assert (len(d["years"]),len(d["programs"]),len(d["entries"]),len(d["sources"]))==(10,908,554,44)
    narrow=[r for r in d["programs"] if r[14]]
    assert len(narrow)==38 and all(r[:2]==[2018,"secondary"] and r[14]=="2" and r[6] is None
                                  for r in narrow)
    assert sum(r[12] is not None for r in d["programs"])==85
    assert all(r[11] is None for r in d["years"][-3:])
    assert d["years"][2][1:6]==[4530,6990,11520,290,4820]
    assert sorted(x[2] for x in d["entries"] if x[2] and x[2]%1)==[11.5,11.5,36.5,36.5]
    values,_,links=expected(d)
    assert [values[5][f"G{n}"] for n in (14,15,16)]==[11,6,17]
    assert values[4]["L13"]==1087 and values[4]["K13"]==1246
    assert "E7" not in values[4] and "I7" not in values[4] and "G5" not in values[6]
    assert values[6]["F7"]==0 and values[6]["C8"]==0.96
    assert links[1]["K5"]==links[0]["N5"] and links[1]["K5"]!=links[2]["E5"]


@pytest.mark.parametrize("table,index,column,wrong,why",[
    ("years",2,1,4820,"Annual difference"),
    ("programs",0,5,14,"Annual difference"),
    ("entries",-1,3,2,"Annual difference"),
    ("faculty",-1,16,146,"Faculty mismatch"),
    ("policy",3,2,95,"Requirement shares"),
])
def test_changed_inputs_cannot_satisfy_the_same_source_checks(table,index,column,wrong,why):
    d=deepcopy(derive())
    d[table][index][column]=wrong
    with pytest.raises(ValueError,match=why):
        expected(d)
