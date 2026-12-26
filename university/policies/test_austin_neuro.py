from collections import Counter
from itertools import product
import os
import pytest

from . import austin, austin_neuro as neuro


def row(course, group=0, unique="00000"):
    return dict(course=course, unique=unique, group=group, meetings=[])


def test_slots_and_grade_boundaries():
    assert len(neuro.options()) == 6
    options = list(product(*neuro.options()))
    assert len(options) == 4
    assert all(sum(neuro.CREDIT[c] for c in choices) == 17 for choices in options)
    flags = dict(cns=True, ut_first_year=True)
    for code, lower, actual in (("C S 312", "D+", "C-"), ("CH 104M", "D+", "C-")):
        before = neuro.DEPENDENCIES[code][0][0]
        assert neuro.screen(row(code), taking=[code], flags=flags, prior={before: lower})["status"] == "blocked"
        assert neuro.screen(row(code), taking=[code], flags=flags, prior={before: actual})["status"] == "conditional_clear"
        assert neuro.screen(row(code), taking=[code, before], flags=flags)["status"] == "conditional_clear"
    assert neuro.screen(row("BIO 311C"), taking=["BIO 311C"], flags=flags, prior={"CH 301": "CR"})["failed"] == []
    assert neuro.screen(row("C S 312"), taking=["C S 312"], flags=flags, prior={"M 408C": "CR"})["review"]
    assert neuro.screen(row("C S 312"), taking=["C S 312", "M 408C"], flags=flags,
                        prior={"C S 314": "C"})["failed"] == ["cannot_earn_after_314"]


def test_placement_and_program_scope():
    def assess(course, **kwargs):
        flags = kwargs.pop("flags", {})
        return neuro.screen(row(course), flags=flags, taking=[course], **kwargs)
    assert assess("M 408C", current_utma=69)["failed"] == ["math_placement"]
    assert assess("M 408C", current_utma=70)["status"] == "conditional_clear"
    assert assess("M 408N", current_utma=80)["review"] == ["cns"]
    assert assess("M 408N", current_utma=80, flags={"cns": False})["failed"] == ["cns"]
    assert assess("M 408C", prior={"M 305G": "B-"})["review"] == ["math_assessment_and_prior_grade_review"]
    assert assess("M 408C", current_utma=64, prior={"M 305G": "CR"})["status"] == "blocked"
    assert assess("CH 301", chemistry="modules_pending")["status"] == "blocked"
    assert assess("CH 301", chemistry="modules_complete")["status"] == "conditional_clear"
    assert assess("CH 301", chemistry="passed")["eligibility"] is None
    assert neuro.notices(row("UGS 302", unique="67380"))["required_flags"] == ["ut_first_year", "first_year_transfer"]
    assert neuro.notices(row("UGS 303", unique="67850"))["special_campus_review"]
    assert neuro.notices(row("CH 301", group=5823))["special"] == "tip_discovery_authorized"
    assert neuro.notices(row("BIO 311C", group=5808))["special"] == "tip"
    with pytest.raises(ValueError):
        assess("M 408C", current_utma=True)


def test_eligibility_is_separate_from_shared_dates():
    item = row("UGS 303")
    d = dict(start="09:00", end="10:00", dates=["2026-09-08"])
    item["meetings"] = [dict(d, index=1), dict(d, index=2)]
    result = neuro.screen(item, taking=["UGS 303"], flags={"ut_first_year": True})
    assert result["failed"] == ["internal_time_overlap"]
    item["meetings"][1]["candidate_dates"] = ["2026-09-15"]
    assert not list(neuro.conflicts(item))
    assert next(neuro.progress_rows())["evidence_type"] == "real_partial"


def test_local_prerequisite_scan():
    path = os.environ.get("WFLA_AUSTIN_PRINT")
    if not path:
        pytest.skip("Provide authorized local projection in WFLA_AUSTIN_PRINT")
    rows = austin.sections(path)
    assert neuro.statistics(rows) == neuro.summary()
    scope = neuro.sections(rows)
    cases = {course: path for path in product(*neuro.options()) for course in path}
    statuses = Counter()
    for r in scope:
        verdict = neuro.screen(r, taking=cases[r["course"]], current_utma=70, chemistry="passed",
                               flags=dict(cns=True, ut_first_year=True))
        statuses[verdict["status"]] += 1
    assert statuses == {"conditional_clear": 668, "review": 34, "blocked": 1}
