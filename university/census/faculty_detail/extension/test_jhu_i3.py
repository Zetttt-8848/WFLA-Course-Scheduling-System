import pytest

from . import jhu_i3 as jhu
from . import i3_latest


def test_jhu_history_preserves_newer_blanks():
    d = jhu.read(jhu.FILE)
    assert jhu.validate(d)[0]["term"] == "2022-fall"
    assert d["controls"]["2022"]["sections"]["all_enrollments_lower_bound"] == 21532
    assert list(jhu.progress_rows())[0]["coverage"]["manual_web_read"]
    bands = " ".join(jhu.BANDS)
    s = "Undergraduate Class Size Fall 2022 " + bands + " 476 734 135 75 31 59 41 1,551 " + bands + " 0"
    jhu.verify_text(s, "2022")
    with pytest.raises(ValueError):
        jhu.verify_text(s.replace("476 734", "477 733"), "2022")
    for year in ("2023", "2024", "2025"):
        assert d["facts"][year]["sections"] == [None] * 7 + [0]
        assert d["sources"][year]["observed_sha256"] is None
    d["facts"]["2025"]["sections"] = [0] * 8
    with pytest.raises(ValueError):
        jhu.validate(d)


def test_latest_nonempty_per_school_does_not_fill_2025_from_2022():
    assert i3_latest.summary() == {
        "schools": 41, "by_fall": {2022: 1, 2024: 2, 2025: 38}, "complete_subsection_rows": 31,
        "header_year_conflicts": 7, "manual_web_reads": 1,
    }
    rows = {item["school_id"]: item for item in i3_latest.latest()}
    assert rows["jhu.edu"]["fall_year"] == 2022
    assert rows["mit.edu"]["fall_year"] == 2025
    assert rows["yale.edu"]["confirmed_subsections"] is None
    assert rows["brown.edu"]["sections"] == 1242
