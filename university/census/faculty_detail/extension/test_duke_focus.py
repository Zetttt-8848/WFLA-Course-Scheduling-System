import pytest

from . import duke_focus as d


def test_project_load_and_separate_evidence_levels():
    data = d.read(d.FILE)
    assert len(d.validate(data)) == len(list(d.progress_rows())) == 3
    assert data["facts"]["2017"]["enrolled"] == 360
    assert data["facts"]["2018"]["global_energy_enrolled"] == 30
    assert data["facts"]["2018"]["pratt_count"] is None
    templates = list(d.templates())
    assert len(templates) == 16 and all(t["enrolled"] is None for t in templates)
    rules = templates[0]["rules"]
    assert rules["schedule"]["fall_outside_courses"] == 2 and rules["schedule"]["spring_outside_courses"] == 3
    assert not rules["faq"]["preferred_courses_guaranteed"] and not rules["registration"]["student_self_change"]
    assert data["controls"]["weekly_linked_minutes"] == 90
    assert rules["program"]["weekly_idc_credit"] == .5
    data["facts"]["2018"]["pratt_count"] = 15
    with pytest.raises(ValueError):
        d.controls(data["facts"])


def test_linked_does_not_mean_identical_or_guaranteed():
    data = d.read(d.FILE)
    c = data["controls"]
    assert c["fall_headings_per_cluster"] == {"2": 1, "3": 6, "4": 9}
    assert c["outside_advertised_size"] == ["geopolitics-culture"]
    assert len(c["unresolved_headers"]) == 3 and len(c["repeating_headings"]) == 3
    assert (c["fall_seminar_headings"], c["spring_writing_headings"]) == (56, 30)
    assert sum(len(r["aliases"]) for t in d.templates() for r in t["fall"]) == 84
    pairs = list(d.candidate_rows())
    assert len(pairs) == c["fall_two_heading_candidates"] == 73
    assert all(x["observed_joint_enrollment"] is x["compatibility_verified"] is None
               and x["requires_idc"] for x in pairs)
    first, second = c["repeating_fall_labels"]["ENGINEERING 95FS"]
    assert first[0] == second[0] and first[2] != second[2]
    rows = data["facts"][first[0]]["fall"]
    assert rows[first[2]-1]["heading_hash"] != rows[second[2]-1]["heading_hash"]
    rows[first[2]-1]["heading_hash"] = rows[second[2]-1]["heading_hash"]
    with pytest.raises(ValueError):
        d.validate(data)
