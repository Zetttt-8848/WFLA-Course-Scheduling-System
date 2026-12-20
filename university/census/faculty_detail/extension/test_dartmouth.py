import pytest

from . import dartmouth as dart


def test_dartmouth_independent_controls_and_scopes():
    data = dart.read(dart.FILE)
    staff, enrollment = dart.validate(data)
    card = data["facts"]["card"]
    assert card["faculty"]["All"] == [476, 183, 392, 1051]
    assert card["faculty"]["Guarini"] == [None, None, None, 9]
    assert staff["faculty_headcount"] == 1051 and not staff["direct_ug_instruction_available"]
    assert enrollment["undergraduates"] == 4813 and not enrollment["joint_major_class"]
    assert enrollment["departments"] == 44 and enrollment["declared_fields"] == 63
    assert data["controls"]["sum_of_divisions"][-2:] == [2297, 2374]
    assert data["controls"]["field_minus_card_top_five"] == {key: 0 for key in dart.TOP}
    assert data["facts"]["Sciences"]["be_separate"]["Grand Total"][-1] == 72
    assert len(list(dart.progress_rows())) == 2


def test_dartmouth_rejects_cross_counting_or_dropped_rows():
    facts = dart.read(dart.FILE)["facts"]
    facts["card"]["faculty"]["Guarini"][0] = 0
    with pytest.raises(ValueError, match="Guarini"):
        dart.reconcile(facts)
    facts["card"]["faculty"]["Guarini"][0] = None
    facts["Sciences"]["departments"]["Engineering Sciences"]["fields"]["Engineering Sciences"][-1] += 72
    with pytest.raises(ValueError, match="declared"):
        dart.reconcile(facts)
    facts = dart.read(dart.FILE)["facts"]
    facts["classes"]["levels"]["Other (5th Yr +)"][-1] = 0
    with pytest.raises(ValueError, match="Class total"):
        dart.reconcile(facts)
    facts["classes"]["levels"]["Other (5th Yr +)"][-1] = 420
    facts["Arts & Humanities"]["departments"].pop("Classics")
    with pytest.raises(ValueError, match="Arts"):
        dart.reconcile(facts)
