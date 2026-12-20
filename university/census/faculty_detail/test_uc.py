import pytest

from . import inspect, progress_rows, uc
from .common import digest, read


def test_all_location_sums_and_published_total():
    data = read(uc.ARCHIVE)
    assert len(uc.validate(data)) == 1
    assert data["facts"]["Headcount"]["Grand Total"] == [11845, 10453, 3735, 26033]
    assert data["facts"]["FTE"]["Grand Total"] == [107043, 73961, 23943, 204947]
    assert data["facts"]["FTE"]["San Francisco"][2] is None
    assert data["facts"]["Headcount"]["Berkeley"] == [1649, 177, 931, 2757]
    assert data["facts"]["FTE"]["Los Angeles"] == [18157, 21776, 4648, 44581]
    assert all(not any(m["across_locations"]) and not any(m["within_location"].values())
               for m in data["visible_minus_reported"].values())
    progress = [r for r in progress_rows() if r["school_id"] in uc.CAMPUSES]
    assert len(progress) == 5
    for row in progress:
        assert row["coverage"]["location"] == uc.CAMPUSES[row["school_id"]]
        assert not row["coverage"]["campus_only"]
        assert row["artifact_path"].endswith(uc.ARCHIVE)
    data["facts"]["Headcount"]["Los Angeles"][1] -= 1
    with pytest.raises(ValueError, match="reconcile"):
        uc.validate(data)


def test_replay_keeps_shared_control_and_detects_modified_csv_hash(monkeypatch):
    data = read(uc.ARCHIVE)
    monkeypatch.setattr(uc, "collect", lambda: data)
    for key in sorted(uc.CAMPUSES):
        assert inspect(key, replay=True)["replay"]
    data["sources"]["FTE-control"]["selected_sha256"] = digest([1, 2, 3])
    with pytest.raises(ValueError, match="Source"):
        uc.validate(data)


def test_grid_and_precision_rejections():
    words = [(474, 438, 0, 0, "October"), (503, 438, 0, 0, "2026"), (487, 460, 0, 0, "Faculty")]
    for i, location in enumerate([uc.TOTAL, *uc.CAMPUSES.values()]):
        y = 484 + i * 17
        words.extend((221 + k * 14, y, 0, 0, s) for k, s in enumerate(location.split()))
        words.extend((x, y + 1, 0, 0, "552.5") for x in (344, 487))
    assert uc.parse_grid(words, "FTE", True)["Los Angeles"] == 5525
    with pytest.raises(ValueError, match="Location table period"):
        uc.parse_grid(words[1:], "FTE", True)
    with pytest.raises(ValueError, match="Filtered row"):
        uc.parse_grid(words[:-1], "FTE", True)
    with pytest.raises(ValueError, match="precision"):
        uc.number("3.5", "Headcount")
    with pytest.raises(ValueError, match="precision"):
        uc.number("3.55", "FTE")
    with pytest.raises(ValueError):
        uc.residual([3, 5], 11, "FTE")
