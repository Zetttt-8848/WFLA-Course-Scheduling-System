"""The new arm must preserve the whole reference cohort, not only the count."""
import pytest
from .continuity import DESIGN,inputs
from ..campus.schema import Invalid
from ..trials.remedies import revision
from ..trials.registry import schools
from ..campus.protocol import digest


def test_disjoint_transfer_and_repair_controls():
    for held in (True,False):
        key=schools("transfer" if held else "development")[0]
        spec,split=revision(key,True,held)
        assert spec["evidence_type"]=="synthetic" if held else spec["id"]=="capture-recovery-v2"
        assert split==("transfer" if held else "development")
        with pytest.raises(Invalid):
            revision(key,True,not held)
    with pytest.raises(Invalid):
        revision(schools("transfer")[0],False,True)


def test_same_count_is_not_continuity():
    ref,free,protected,seal=inputs("base")
    assert ref["manifest"]==free["manifest"] and seal["protected_hash"]==digest(protected)
    assert ref["audit"]["K"]==free["audit"]["K"]==len(protected)
    assert len(free["comparisons"]["published"]["lost"])==74
    assert DESIGN["evidence_type"]=="public_simulation"
