"""The release report must follow the archive, including failures and zero damage."""
from pathlib import Path

import pytest

from .incident.archive import ARCHIVE, keys, load
from .interruption_report import REPORT, render, relaxed_bound, SINGLES


def test_report_keeps_missing_cells_and_no_rates_for_them():
    p = dict(sessions={"x": dict(freeze="f" * 40, setup_s=1, environment={
        "python": "3", "ortools": "9", "system": "toy", "machine": "toy"})},
        records=[dict(key=list(k), session="x", elapsed_s=None, status="INTERRUPTED",
                      metrics=None, error="INTERRUPTED", peak_mib=None) for k in keys()])
    report = render(p)
    assert "369 remained unresolved or over budget" in report
    assert "| INTERRUPTED | 369 |" in report
    assert " | ? | ? | ? | ? | ? | ? |" in report
    assert "**0/0**" not in report


def test_english_report_tracks_archive():
    if not Path(ARCHIVE).is_file() and not REPORT.is_file():
        pytest.skip("Release report needs the measured archive")
    assert REPORT.read_text("utf8") == render(load())


def test_relaxation_checks_the_full_damage_set_and_each_component_upper():
    duration = "example"
    sessions = {"toy": dict(setup_s=0.1)}

    def result(n, k):
        return dict(session="toy", status="OPTIMAL", elapsed_s=0.1, peak_mib=1,
                    metrics=dict(bundles=n, upper=k))

    subset = [k for k in SINGLES if k.startswith("CMB ")]
    n = len(subset)
    cells = {(name, duration, "campus"): result(2, 1) for name in subset}
    cells["CMB", duration, "none"] = result(2 * n, 0)
    cells["CMB", duration, "campus"] = dict(status="TIMEOUT", metrics=None)
    assert relaxed_bound(cells, sessions, "CMB", duration) == (2 * n, n, (190 * n + 99) // 100)
    cells["CMB", duration, "campus"] = result(2 * n, n + 1)
    with pytest.raises(ValueError):
        relaxed_bound(cells, sessions, "CMB", duration)
    cells[subset[0], duration, "campus"] = result(1, 1)
    with pytest.raises(ValueError):
        relaxed_bound(cells, sessions, "CMB", duration)
