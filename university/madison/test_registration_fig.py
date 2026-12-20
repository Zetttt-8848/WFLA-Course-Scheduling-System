from .registration import DESIGN, inputs, cases, arms, progress_rows
from ..campus.protocol import SPEC


def test_fixed_arms_and_no_omission_of_incomplete_groups():
    ts,rooms,_=inputs()
    assert len(ts)==66 and len({g["fig"] for g in ts})==66
    assert sum(g["complete_required_clock"] for g in ts)==52
    assert len(rooms)==361 and sum(r["service"]=="In Service" for r in rooms)==356
    assert DESIGN["seed"]==SPEC["seeds"][DESIGN["budget"]]
    assert sum(len(arms(c)) for c in cases())==38
    assert len({c["id"] for c in cases()})==len(cases())
    for r,c in zip(progress_rows(),cases(),strict=True):
        assert r["N"]==66*c["each"]
        assert r["coverage"]["requests"]==(183+3*(c["optional"]=="all"))*c["each"]
        assert r.get("pass_95") is None and r.get("K") is None
