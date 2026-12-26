from collections import Counter
from itertools import combinations

import pytest

from . import bu_teams as bu


def test_same_letter_at_both_components_and_only_cgs():
    data = bu.read(bu.FILE)
    assert len(bu.validate(data)) == len(list(bu.progress_rows())) == 3
    samples = list(bu.example_rows())
    assert len(samples) == 6
    assert Counter(row["published_prefix_ok"] for row in samples) == {True: 3, False: 3}
    assert all(row["published_prefix_ok"] == row["recomputed_prefix_ok"] and
               row["verified_full_schedule"] is None for row in samples)
    assert bu.one_team(["FF", "F1", "FA", "F2", "FF", "F1"])
    assert not bu.one_team(["FF", "F1", "FA", "A2"])
    # Lecture-only checks would incorrectly accept this altered example.
    data["facts"]["spring1"]["correct"][1]["component"] = "A2"
    with pytest.raises(ValueError):
        bu.controls(data["facts"])


@pytest.mark.parametrize("invalid", [[], None, "AA", ["AA", None], ["AA", "1A"], ["aa"], ["A"], ["ABC"]])
def test_missing_or_improper_codes_never_pass(invalid):
    with pytest.raises(ValueError):
        bu.one_team(invalid)


def test_summer_separate_students_sessions_and_capacity_scope():
    d = bu.read(bu.FILE)
    f = d["facts"]
    assert d["controls"]["summer_2026_reported_registration_sum"] == 430
    assert f["summer_counts"]["exact_joint_course_counts"] is f["summer_counts"]["new_england"] is None
    assert f["summer_rules"]["offsite_units_included"] == 2
    assert f["summer_rules"]["units"] == f["courses"]["london_units"] == 14
    assert not f["faq"]["seat_display_confirms_capacity"] and not f["faq"]["one_course_secures_all"]
    assert [f["faq"][k] for k in ["spring_first_semester_unit_limit", "spring_continuing_unit_limit"]] == [18, 20]
    assert f["spring1"]["summer"]["F"]["term_start"] == "2027-06-27"
    assert f["spring1"]["summer"]["A"]["place"] == "Boston, MA"
    assert f["spring2"]["prior_credit"]["IB Philosophy HL 5–7"] == ["HU 201"]
    assert f["bulletin"]["students_range"] == [70, 85] and f["team"]["illustrative_students"] == 80
    f["spring1"]["summer"]["F"]["term_start"] = "2026-06-27"
    with pytest.raises(ValueError):
        bu.controls(f)


def test_course_and_unit_minima_are_distinct():
    d = bu.read(bu.FILE)
    study = d["facts"]["requirements"]
    # Independently exhaust all subsets of the listed courses, applying only the printed count rules.
    reference = {}
    for n in range(13):
        for chosen in combinations(study["units"], n):
            if not {"RH 103", "RH 104", "NS 201", "NS 202", "HU 104", "SS 104"} <= set(chosen):
                continue
            if any(sum(code.startswith(area) for code in chosen) < 3 for area in ("HU", "SS")):
                continue
            reference[tuple(sorted(chosen))] = sum(study["units"][c] for c in chosen)
    rows = list(bu.options(study))
    assert len(rows) == len(reference) == 16
    assert {tuple(row["courses"]): row["cgs_units"] for row in rows} == reference
    assert Counter(reference.values()) == {42: 1, 43: 4, 44: 4, 47: 2, 48: 4, 52: 1}
    short, = d["controls"]["below_cgs_unit_minimum"]
    assert short["cgs_units_short"] == 1
    assert not {"HU 103", "SS 103"}.intersection(short["courses"])
    assert all(r["units_by_number"]["104"] == 14 for r in rows)
    d["facts"]["requirements"]["units"]["SS 104"] -= 1
    with pytest.raises(ValueError):
        bu.validate(d)
