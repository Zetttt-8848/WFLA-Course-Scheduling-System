import pytest

from . import ucla_profile as apb


def test_fte_payroll_and_entry_route_status():
    d = apb.read(apb.FILE)
    a, b = apb.validate(d)
    assert (a["undergraduates"], a["new_ug"], b["nonstudent_academic_subtotal_fte"]) == (33764, 10911, 8444.663979355)
    assert d["facts"]["enrollment"]["2026"]["Total"] == 48525
    assert d["facts"]["workforce"]["2026"]["Lecturer"] == "446.630884991"
    assert d["differences"]["apb_minus_cds"]["2025"] == {
        "ug": 0, "all_including_interns_residents": 1580, "all_excluding_interns_residents": 0}
    assert d["differences"]["apb_minus_ucop"]["2024"]["ug"] == -4
    assert list(d["differences"]["seven_categories_minus_subtotal_fte"].values()) == [
        "0.000000000", "0.000000000", "-0.000000001", "0.000000000", "0.000000001"]
    assert len(set(r["scenario_id"] for r in apb.progress_rows())) == 2


def test_apb_rejects_malformed_and_shifted_tables():
    for table, key, value in (
        ("printed", "Lecturer", 446),
        ("workforce", "Lecturer", "446.630884993"),
        ("workforce", "All", 8444.663979355),
        ("enrollment", "Total", 33764),
    ):
        facts = apb.read(apb.FILE)["facts"]
        facts[table]["2026"][key] = value
        with pytest.raises(ValueError):
            apb.reconcile(facts)
    facts = apb.read(apb.FILE)["facts"]
    facts["enrollment"]["2026"]["Undergraduate Freshman"]["New"] += 1
    with pytest.raises(ValueError, match="Enrollment status"):
        apb.reconcile(facts)
    with pytest.raises(ValueError):
        apb.workforce(("Period,Workforce Category,Sum of FTE/Headcount Measure\n"
                       "Oct 2026,Lecturer,446.6\nOct 2026,Lecturer,446.6").encode())
