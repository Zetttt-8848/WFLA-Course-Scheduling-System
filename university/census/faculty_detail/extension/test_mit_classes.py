import pytest

from . import mit_classes as mc
from .class_size import analyze


def test_mit_cds_enrollments_and_registrar_controls():
    data = mc.read(mc.FILE)
    summary = mc.validate(data)
    assert [x["class_sections"] for x in summary] == [1018, 1024, 1110, 1098, 1162]
    assert [x["class_subsections"] for x in summary] == [278, 266, 269, 271, 272]
    assert len(list(mc.progress_rows())) == 5
    assert data["controls"]["2025"]["sections"]["all_enrollments_lower_bound"] == 18638
    assert data["controls"]["2025"]["sections"]["all_enrollments_upper_bound"] is None
    assert data["controls"]["2025"]["subsections"]["all_enrollments_lower_bound"] == 4802
    assert mc.prior()["check"]["totals"] == [4466, 379, 4845]


def test_enrollment_bounds_require_explicit_entries():
    q = analyze([1, 1, 1, 1, 1, 1, 0, 6])
    assert q["all_enrollments_lower_bound"] == 152 and q["all_enrollments_upper_bound"] == 244
    assert not analyze([None] * 7 + [0])["complete_bands_and_total"]
    assert analyze([None] * 7 + [0])["all_enrollments_lower_bound"] is None
    with pytest.raises(ValueError):
        analyze([1] * 7 + [6])
    with pytest.raises(ValueError):
        analyze([True] * 7 + [7])


def test_damage_or_source_change_detected():
    data = mc.read(mc.FILE)
    data["sources"]["primary"]["table_sha256"] = "1" * 64
    with pytest.raises(ValueError, match="primary"):
        mc.validate(data)
    data = mc.read(mc.FILE)
    data["facts"]["2025"]["values"]["sections"][:2] = [510, 286]
    with pytest.raises(ValueError, match="2025"):
        mc.validate(data)
