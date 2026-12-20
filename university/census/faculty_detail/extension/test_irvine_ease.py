import pytest
from . import irvine_ease as e


def test_different_vintages_are_not_combined():
    d = e.read(e.FILE)
    assert len(e.validate(d)) == len(list(e.progress_rows())) == 3
    assert d["controls"]["conditional_program_units"] == {"Fall": 13, "Winter": 8, "Spring": 8}
    assert d["controls"]["historical_group_mean"] == 24.25
    assert not d["controls"]["historical_percentage_agrees_nearest_tenth"]
    assert d["facts"]["article"]["entry_year"] is None and d["program_applicable_year"] is None
    assert d["controls"]["observed_same_term_pair_counts"] is None
    assert {k for k, source in d["sources"].items() if source["observed_sha256"] is None} == {"program", "thesis"}
    assert len(e.PLAN["Fall"]) == 5 and d["facts"]["program"]["additional_fall_courses"] == 1
    d["facts"]["article"]["ease"] += 1
    with pytest.raises(ValueError):
        e.controls(d["facts"])


def test_invalid_repeatability_and_omitted_courses():
    for key, fn in [("bio", lambda d: d.update(seminar_for_credit_limit=2)),
                    ("chem", lambda d: d["units"].pop("CHEM 1C"))]:
        data = e.read(e.FILE)
        fn(data["facts"][key])
        with pytest.raises(ValueError):
            e.controls(data["facts"])
    for check in (e.verify_thesis, e.verify_program):
        with pytest.raises(ValueError):
            check("partial")
