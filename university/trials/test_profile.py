from .profile import generate
from .registry import DESIGN,schools,variant
from .run import normal_methods,incidents
from ..campus.protocol import freeze


def test_splits_and_registration():
    assert set(schools("development")).isdisjoint(schools("transfer"))
    assert set(schools("development"))|set(schools("transfer"))==set(schools())
    assert [k for k,_,_ in normal_methods()]==DESIGN["roles"]
    assert len(set(incidents()))==22


def test_valid_development_cases_and_stable_inputs():
    for key in schools("development"):
        a=generate(key)
        assert a["evidence_type"]=="synthetic"
        assert freeze(a)["N"]==4*a["provenance"]["cohort_size"]
        assert len(set(r["year"] for r in a["students"]))==4
        assert all(len(r["requests"])==3 for r in a["students"])
        assert len(a["patterns"])==8
    assert generate("illinois.edu")==generate("illinois.edu")
    assert generate("uchicago.edu")["provenance"]["end_assumed"]
