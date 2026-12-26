import pytest

from ..campus.schema import Invalid
from .service import catalog,select_builtin
from .projection import board
from .exports import download
from .verify import verify
from ..exchange import load_input


def open_case(gap,method):
    return select_builtin(dict(kind="usc",key="usc.edu",case=f"ise-38-minutes-{gap}-shared",method=method))


def test_distinct_denominators_and_export_roundtrip():
    opts=catalog()["usc"]
    assert len(opts)==30 and sum(len(x["methods"]) for x in opts)>=90
    state=open_case(10,"flow")
    d=board(state)
    u=d["usc"]
    assert d["meta"]["enrolled"] is None and d["meta"]["N"]==202
    assert d["stats"]["K"]==200 and d["previous"]["K"]==164
    assert d["evidence_type"]=="public_simulation" and d["stats"]["pass_95"] is None
    assert (u["cohort"],u["K"],u["target"],u["upper"])==(38,36,37,36)
    assert u["other"]==u["other_k"]==164 and len(u["edits"])==1
    rows={p["id"]:p for p in d["students"]}
    assert rows[u["example"]]["complete"] and not rows[u["missing"]]["complete"]
    assert len(rows[u["example"]]["sections"])==7
    assert verify(download(state,"bundle.zip"))["K"]==200
    assert load_input(download(state,"baseline.xlsx"))==state["doc"]
    state["doc"]["scope_notes"]["resources"]="verified"
    with pytest.raises(Invalid,match="附录"):
        download(state,"baseline.xlsx")


def test_clock_bound_and_empty_ise_group():
    d=board(open_case(15,"rest"))
    assert d["usc"]["obstruction"]=="clock" and d["usc"]["example"] is None
    assert d["usc"]["K"]==d["usc"]["upper"]==0
    assert d["previous"]["label"]=="flow" and d["stats"]["K"]==164
    assert not board(open_case(10,"published"))["usc"]["edits"]
    with pytest.raises(Invalid):
        open_case(11,"flow")
    with pytest.raises(Invalid):
        open_case(10,"unregistered")

def test_separate_budgets_keep_the_people_and_dates():
    choices=catalog()["usc"]
    assert sum(len(x["methods"]) for x in choices)==216
    original=open_case(15,"flow")
    states=[open_case(15,name) for name in ("room-0-flow","room-1-rest","room-2-flow")]
    assert all(all(s["doc"][field]==original["doc"][field] for field in
                    ("students","teachers","rooms","travel","calendar","patterns","courses")) for s in states)
    base,one,two=map(board,states)
    assert [d["usc"]["K"] for d in (base,one,two)]==[36,37,38]
    assert base["usc"]["upper"]==36 and set(base["usc"]["used"].values())=={0}
    assert "31628" in base["usc"]["moved"]
    assert one["usc"]["threshold_cost"]==1 and one["usc"]["all_cost"]==2
    assert set(one["usc"]["used"].values())=={1} and set(two["usc"]["used"].values())=={2}
    assert one["previous"]["label"]=="flow" and one["stats"]["pass_95"] is None
    assert load_input(download(states[1],"baseline.xlsx"))==states[1]["doc"]
    assert verify(download(states[1],"bundle.zip"))["K"]==201
    with pytest.raises(Invalid):
        open_case(15,"room-7-flow")
