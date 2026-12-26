from collections import Counter

from ..campus.protocol import digest
from .econ_grid import DESIGN, cases, cohort, evidence, progress_rows


def test_every_course_and_component_appears_exactly_as_often_as_observed():
    classes, _ = evidence()
    assert len(classes) == 200
    for share, total in ((0, 5431), (50, 5128), (100, 4825)):
        people = cohort(share)
        assert len(people) == len({p for p, _, _ in people}) == total
        demanded = Counter()
        for _, group, keys in people:
            assert 1 <= len(group) == len(keys) <= 2
            if len(group) == 2:
                assert group[0] in DESIGN["theory"] and group[1] in DESIGN["metrics"]
            for k, label in zip(keys, group, strict=True):
                assert classes[k]["course"] == label
                demanded[k] += 1
                if classes[k]["parent"] != k:
                    demanded[classes[k]["parent"]] += 1
        assert demanded == {k: x["displayed"]["enrolled"] for k, x in classes.items()}
        assert demanded["21902"] == 133 and demanded["21860"] == 31


def test_student_keys_do_not_change_across_supply_or_clock_cases():
    all_cases = list(cases())
    registered = list(progress_rows())
    assert len({r["scenario_id"] for r in all_cases}) == 18
    assert len(registered) == 54
    assert all(x["status"] == "registered" and x.get("K") is x.get("pass_95") is None for x in registered)
    for share in (0, 50, 100):
        assert {x["roster_hash"] for x in all_cases if x["pair_share"] == share} == {digest(cohort(share))}
