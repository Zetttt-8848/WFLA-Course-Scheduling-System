"""Browser projections use the reconstructed allocation, not archived aggregate values."""
import pytest
from .service import catalog,select_builtin
from .projection import board
from .exports import download
from .verify import verify
from ..exchange import load_input
from ..campus.schema import Invalid


def test_fig_roster_groups_and_export_keep_reservations():
    choices=catalog()["fig"]
    assert len(choices)==9 and sum(len(r["methods"]) for r in choices)==78
    state=select_builtin(dict(kind="fig",key="wisc.edu",case="reference",method="same-building"))
    d=board(state)
    assert d["stats"]["K"]==880 and d["previous"]["K"]==840
    assert d["fig"]["upper"]==880 and d["cuts"]["K_upper"]>=880
    assert d["meta"]["N"]==1320 and d["meta"]["enrolled"] is None
    assert d["stats"]["pass_95"] is None and d["evidence_type"]=="public_simulation"
    rows=d["fig"]["groups"]
    assert sum(r["K"] for r in rows)==880 and sum(r["N"] for r in rows)==1320
    assert {r["id"] for r in rows if r["K"]>r["previous"]}=={"FIG-02","FIG-48"}
    assert {p["id"] for p in d["students"] if p["fig"]=="FIG-02"}==set(rows[1]["students"])
    assert len([r for r in rows if r["blocked"]])==22
    assert load_input(download(state,"baseline.xlsx"))==state["doc"]
    assert verify(download(state,"bundle.zip"))["K"]==880


def test_time_only_archive_replays_on_the_adjusted_room_plan():
    state=select_builtin(dict(kind="fig",key="wisc.edu",case="reference",method="same-building-days-11"))
    d=board(state)
    assert d["stats"]["K"]==d["previous"]["K"]==880 and d["previous"]["label"]=="same-building"
    assert d["paired"]["no_loss_guard"] and not d["paired"]["both_primary_improved"]
    assert state["previous"]["plan"]["assignments"]==state["normal"]["plan"]["assignments"]
    assert d["stats"]["student"]["all"]["peak"]["p95"]==720
    assert d["stats"]["instructor"]["all"]["peak"]["p95"]==525
    assert d["paired"]["student"]["paired"]["long_gaps"]["worse"]==100
    assert load_input(download(state,"baseline.xlsx"))==state["doc"]
    assert verify(download(state,"bundle.zip"))["hard_violations"]==0


def test_inapplicable_experiment_cannot_be_substituted():
    for wrong in [dict(key="usc.edu",case="reference",method="same-building"),
                  dict(key="wisc.edu",case="no-walk",method="balanced-1-2")]:
        with pytest.raises(Invalid):
            select_builtin(dict(kind="fig",**wrong))
