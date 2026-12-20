from copy import deepcopy

import pytest

from . import illinois_profile as ip


def test_profile_coverage_and_open_year():
    d = ip.read(ip.FILE)
    assert len(ip.ITEMS) == 57 and len(ip.validate(d)) == 10
    assert sum(v is not None for row in d["facts"].values() for v in row.values()) == 538
    assert len(list(ip.progress_rows())) == 10
    latest = list(ip.progress_rows())[-1]
    assert latest["evidence_type"] == "real_partial" and latest["status"] == "reference_only"
    assert latest["coverage"]["undergraduate_instructor_headcount"] is None
    assert latest["coverage"]["unknown_cells"] == 32
    term = d["facts"]["2026-2027"]
    assert [term[k] for k in ["4100", "3701", "3711", "3721", "3731", "3741"]] == [
        39393, 5657, 8956, 9939, 13905, 936]
    assert term["6500"] == 8103 and term["6447"] is None and term["6690"] is None


def test_iu_time_and_denominators():
    data = ip.read(ip.FILE)
    row = data["facts"]["2025-2026"]
    assert [row[k] for k in ("6351", "6352", "6353")] == [287, 211, 503]
    assert row["6447"] == 1285753 and row["6160"] == 1213472 and row["1428"] == 30880
    assert ip.reconcile(row)["undergrad"] == 1
    assert ip.reconcile(row)["5200"] == -1
    assert ip.reconcile(row)["6140"] == 2
    assert data["visible_minus_reference"]["2020-2021"]["6140"] == 14
    for item in ("4100", "1620", "1420", "6535", "6447", "6351"):
        changed = deepcopy(row)
        changed[item] += 10
        with pytest.raises(ValueError):
            ip.reconcile(changed)


def test_incorrect_report_scope_and_precision():
    header = ",".join(ip.HEADERS) + "\n"
    line = "2025-2026,4100,All Undergraduates,XXX-XX-XXX-XXX,Campus Total,23\n"
    assert ip.parse((header + line).encode())["2025-2026"]["4100"] == 23
    for body in (line.replace("Campus Total", "Another unit"), line.replace("23", "23.6"),
                 line + line, line.replace("Undergraduates", "Graduates")):
        with pytest.raises(ValueError):
            ip.parse((header + body).encode())
