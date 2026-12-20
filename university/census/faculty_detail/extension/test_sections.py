from collections import Counter
import pytest

from . import sections as sec


def test_cds_i3_scope_and_subsection_blanks():
    data = sec.read(sec.FILE)
    status = sec.validate(data)
    assert len(list(sec.progress_rows())) == len(status) == 38
    assert Counter(r["term"] for r in status) == {"2024-fall": 2, "2025-fall": 36}
    assert sum(r["subsections_complete"] for r in status) == 30
    assert sum(r["header_year_conflict"] for r in status) == 7
    reports = data["reports"]
    assert reports["illinois.edu"]["values"]["sections"] == [552, 961, 960, 509, 273, 412, 373, 4040]
    assert reports["unc.edu"]["values"]["subsections"] == [56, 331, 338, 66, 13, 17, 2, 823]
    assert reports["columbia.edu"]["values"]["subsections"] == [None] * 8
    assert reports["rice.edu"]["values"]["subsections"] == [None] * 7 + [0]
    assert reports["rice.edu"]["controls"]["subsections"]["all_enrollments_lower_bound"] is None
    assert reports["wfu.edu"]["controls"]["sections"]["all_enrollments_upper_bound"] is not None
    assert reports["duke.edu"]["controls"]["sections"]["all_enrollments_upper_bound"] is None
    assert {r["school_id"] for r in status}.isdisjoint({"mit.edu", "jhu.edu", "brown.edu"})


def test_compensated_changes_and_imputation_rejected():
    d = sec.read(sec.FILE)
    d["reports"]["ufl.edu"]["values"]["sections"][:2] = [763, 880]
    with pytest.raises(ValueError):
        sec.validate(d)
    with pytest.raises(ValueError):
        sec.checked("yale.edu", {"sections": [0] * 8, "subsections": [0] * 8})


def test_layout_reads_by_position_not_content_order():
    words = [(100 + i * 48, y, 0, 0, v) for y in [10, 53] for i, v in enumerate(sec.BANDS)]
    for y, row in ((30, [2, 10, 2, 2, 5, 6, 7, 34]), (74, [None] * 7 + [0])):
        words += [(105 + i * 48, y, 0, 0, str(n)) for i, n in enumerate(row) if n is not None]
    parsed = sec.page_rows(list(reversed(words)), "rice.edu")
    assert sec.checked("rice.edu", parsed)["sections"]["reported_total"] == 34
    with pytest.raises(ValueError):
        sec.page_rows(words + [words[-1]], "rice.edu")
