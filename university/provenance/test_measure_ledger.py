from .measure_ledger import progress_rows


def test_registration_definitions_and_historical_counts_do_not_become_demand():
    readings = list(progress_rows())
    assert len(readings) == 16
    units = [r for r in readings if r["scenario_id"]=="request_definition"]
    assert sum(r["coverage"]["reviewed"] for r in units)==28
    assert len({r["school_id"] for r in units})==13
    assert {r["term"] for r in readings if r not in units}=={
        "2011-fall/2016-winter", "2011-fall/2016-fall", "2015-fall/week-05"}
    assert all(r["status"]=="reference_only" and r["pass_95"] is r["K"] is r["N"] is None
               for r in readings)
