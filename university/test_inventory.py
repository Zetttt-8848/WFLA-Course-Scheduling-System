from .inventory import inventory, keyed
from .baseline.replay import population


def test_missingness_is_preserved():
    rows = list(inventory())
    assert len(rows) == len(population())
    assert all(x["undergraduates"] and x["official_pass"] is None for x in rows)
    assert all(x["student_requests"] is None and x["qualified_staff_hours"] is None for x in rows)
    assert sum(bool(x["batch_sections"]) for x in rows)==4
    assert keyed("census/reconciliation.json")["duke.edu"]["fields_requiring_review"]==["52.0000"]
