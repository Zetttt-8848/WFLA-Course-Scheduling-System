"""Small independent cut, passage, displacement and ordinal tests. No local projections."""

from __future__ import annotations

from collections import Counter
from copy import deepcopy
from itertools import product
from time import monotonic
from types import SimpleNamespace

import pytest

from ...neuro_audit import evaluate
from .. import routes
from ..test_follow import synthetic, toy
from . import STAGES
from . import menu, oracle, review, rules, study, tickets
from .release import rows


@pytest.fixture(autouse=True)
def tiny_host(monkeypatch):
    monkeypatch.setattr(routes, "peak_mib", lambda: 10.0)
    monkeypatch.setattr(study, "peak_mib", lambda: 10.0)


def sample(monkeypatch, closed=()):
    """Mock listed unresolved finals on a few toy signature rows."""
    parent, prior = synthetic()
    monkeypatch.setattr(rules, "excluded", lambda: {u: {"p92_unresolved"} for u in closed})
    for module in (rules, study, menu, oracle):
        monkeypatch.setattr(module, "gate",
                            lambda audit, path: ["p92_unresolved"] if set(path).intersection(closed) else [])

    def fresh(*_):
        obj, _ = toy()
        rules.origin(obj, prior)
        return obj

    monkeypatch.setattr(study, "fresh", fresh)
    panel = study.panel(None, parent, prior)
    assert review.validate(parent, prior, panel)
    study.replay(None, parent, prior, panel)
    return parent, prior, panel


def brute(masks, options, quota):
    domains = [[None, *(j for j in range(options) if k & (1 << j))] for k in masks]
    return max(len(masks)-x.count(None) for x in product(*domains)
               if all(x.count(j) <= quota for j in range(options)))


def test_cuts_and_constructions_against_all_small_bipartite_assignments():
    for masks in product(range(8), repeat=3):
        counts = Counter(masks)
        result = tickets.trial(counts, 3)
        target = next((q for q in range(4) if brute(masks, 3, q) == 3), None)
        assert result["uniform"] == target
        for q in range(4):
            bound = review.ceiling(counts, 3, q)
            assert brute(masks, 3, q) == bound["upper"]
    assert tickets.trial({})["uniform"] is None
    assert tickets.trial({0: 1, 12: 1})["uniform"] is None
    assert tickets.trial({1: 5, 15: 3})["uniform"] == 5


def test_visibility_of_unavailable_or_unverified_places():
    values = {3: 3, 1: 2, 0: 1}
    correct = tickets.trial(values)
    assert correct["uniform"] is None and correct["no_window"] == 1
    assert correct["observed_allocation"] is None
    assert [x["q"] for x in correct["trials"]] == [0, 2, 3]
    for field, value in [("observed_allocation", 0), ("uniform", 3),
                         ("trials", correct["trials"][1:]), ("no_window", 0)]:
        with pytest.raises(ValueError):
            tickets.validate(values, {**correct, field: value})
    changed = deepcopy(correct)
    changed["trials"][-1]["matrix"][0][1] = 1
    with pytest.raises(ValueError, match="unreachable"):
        tickets.validate(values, changed)


def event_fixture(uid, start, end, gap=0):
    when = "2026-09-29"
    component = dict(start=f"{start//60:02}:{start%60:02}", end=f"{end//60:02}:{end%60:02}",
                     days="TR", candidate_dates=[when, "2026-10-01"], building="X", index=1)
    raw = {uid: dict(unique=uid, meetings=[component], course="UGS 302")}
    # This mock has deliberately no printed CS section ID. The course-wide exam must still be held.
    weekly = {day: [(start, end, "X", "r")] for day in component["candidate_dates"]}
    sample = SimpleNamespace(time={uid: weekly}, gap=gap, raw=raw, test_number_set=lambda path: evaluate(weekly, gap))
    report = tickets.exposure(sample, (uid,))
    oracle.inspect_event(SimpleNamespace(audit=sample), (uid,), report)
    return report


def test_adjacent_and_overlapping_first_exam_reservations():
    evidence = event_fixture("67305", 780, 840)
    assert evidence["mask"] == 3 and evidence["eligible"] == 15
    assert evidence["adjacent"] == 4 and evidence["overlap"] == 8
    assert evidence["protected"] == 0 and evidence["outside_floor"] == 60
    assert event_fixture("67305", 990, 1040, 10)["mask"] == 3
    assert event_fixture("67305", 990, 1040, 15)["mask"] == 2
    assert event_fixture("67305", 990, 1050)["mask"] == 2
    assert event_fixture("67305", 1040, 1250)["mask"] == 0
    assert event_fixture("67980", 780, 840)["weekend"]
    assert event_fixture("67315", 780, 840) is None


def test_displaced_daytime_demand_still_adds_60_minutes_after_hours():
    result = event_fixture("67605", 750, 840)
    assert result["eligible"] == result["mask"] == 3
    assert result["outside_floor"] == 60 and result["protected"] == 0


def test_archive_replay_and_timing_without_disruption(monkeypatch):
    parent, prior, panel = sample(monkeypatch)
    result = list(rows(panel))
    assert len(result) == len({(r["run_id"], r["scenario_id"]) for r in result}) == 36
    assert all(x["pass_95"] is x["instructor_load_p95"] is None for x in result)
    assert all(not x["affected"] and x["K"] == x["coverage"]["prior_K"] for x in result)
    assert all(x["coverage"]["timely"] for x in result)
    panel["preparation_s"] = 181
    assert all(not r["coverage"]["threshold_met"] and not r["coverage"]["timely"] for r in rows(panel))


def test_closure_with_one_extra_signature_option(monkeypatch):
    _, _, panel = sample(monkeypatch, {"10520"})
    cell = next(c for c in panel["cells"] if c["N"] == 12 and c["q"] == 16)
    result = [cell["stages"][p]["result"] for p in STAGES]
    assert [r["recovered"] for r in result] == [0, 12, 12, 12]
    assert all(r["newly_unserved"] == r["unrelated_changed"] == 0 for r in result)
    assert [r["switched_registrations"] for r in result] == [0, 12, 12, 12]
    assert result[1]["affected_both"] == 12


def test_original_waiters_do_not_count_as_restored(monkeypatch):
    _, prior, panel = sample(monkeypatch, {"10520", "10521", "10522"})
    trial = panel["cells"][0]
    assert trial["N"] == 12 and trial["q"] == 1
    assert [trial["stages"][p]["witness"]["K"] for p in STAGES] == [0, 0, 0, 3]
    assert all(trial["stages"][p]["result"]["unresolved"] == 3 for p in STAGES)
    assert trial["stages"]["residual"]["result"]["first_service"] == 3
    assert trial["ceilings"]["restricted_retained"]["upper"] == 0
    assert trial["ceilings"]["relaxed_both"]["upper"] == 3
    people, n, _ = review.certificate(prior, panel["evidence"], 0)
    pairs = review.paired(panel["cert"], people, trial["stages"]["residual"]["witness"])
    assert pairs["all"]["lost"] == pairs["first"]["newly_complete"] == 3 and n == 12
    assert list(rows(panel))[0]["student_load_p95"] is None


def test_original_waiters_do_not_displace_unaffected_people(monkeypatch):
    _, _, panel = sample(monkeypatch, {"10520"})
    entry = panel["cells"][0]["stages"]["residual"]
    detail = entry["result"]
    assert detail["first_service"] == 1 and detail["unresolved"] == 1
    assert detail["held_over"] == 2 and detail["newly_unserved"] == detail["unrelated_changed"] == 0
    assert entry["witness"]["K"] == 3


def test_no_corruption_can_improve_reported_service(monkeypatch):
    parent, prior, panel = sample(monkeypatch, {"10520"})
    for name, value in [("N", 13), ("q", 4), ("first_service", 0), ("recovered", 1), ("upper", 99),
                        ("observed_allocation", 0), ("available_seats", 0), ("modified_periods", 1),
                        ("expired", None), ("orders", 239), ("mask", 10), ("both", 99)]:
        changed = deepcopy(panel)
        entry = changed["cells"][0]
        trial = entry["stages"]["residual"]
        containers = (entry, trial["result"], entry["ceilings"]["restricted_both"], entry["ticket"],
                      trial["witness"]["held"], trial["log"])
        next(d for d in containers if name in d)[name] = value
        with pytest.raises(ValueError):
            review.validate(parent, prior, changed)
    changed = deepcopy(panel)
    changed["evidence"]["restricted_hash"] = "e"*64
    with pytest.raises(ValueError, match="partition"):
        study.replay(None, parent, prior, changed)


def test_deadline_keeps_the_earlier_checked_plan(monkeypatch):
    p, prior, _ = sample(monkeypatch, {"10520"})
    audit = study.fresh(None, p, prior)
    books = menu.Menu(audit, prior, monotonic()+30)
    blocks = menu.intake(audit, prior, 0)
    before = books.keep(blocks)
    candidate, log = books.improve(blocks, before, True, monotonic()-1)
    assert log["expired"] and not log["orders"] and candidate == before
    with pytest.raises(ValueError, match="interrupted"):
        menu.Menu(audit, prior, monotonic()-1)


def test_fault_never_retries_or_masks_a_missing_cell(monkeypatch, tmp_path):
    parent, prior, panel = sample(monkeypatch)
    history = []

    def fault(raw, source, previous):
        history.append(source["key"])
        if len(history) == 1:
            raise TimeoutError("bounded")
        return panel

    monkeypatch.setattr(study, "reference", lambda: [(parent, prior)] * 2)
    monkeypatch.setattr(study.study, "source_files", lambda _: None)
    monkeypatch.setattr(study, "panel", fault)
    for _ in range(2):
        with pytest.raises(ValueError, match="unverified panels"):
            study.run(tmp_path, (), "a"*40)
    assert len(history) == 2 and not study.file(tmp_path, 0).exists()
    assert study.read(study.file(tmp_path, 0).with_suffix(".failed"))["error"] == "TimeoutError"
    assert study.file(tmp_path, 1).is_file()
    with pytest.raises(FileNotFoundError):
        study.collect(tmp_path, tmp_path / "unverified.json")


def test_hold_register_cannot_be_rewritten(monkeypatch):
    parent, prior, panel = sample(monkeypatch, {"10520"})
    panel["evidence"]["listed"] = []
    with pytest.raises(ValueError, match="duty"):
        review.validate(parent, prior, panel)
    with pytest.raises(ValueError, match="screen"):
        study.replay(None, parent, prior, panel)


def test_known_biology_home_exam_clash_has_no_shift_escape():
    source = next(iter(rules.austin_bio_flex.HOME))
    home = rules.austin_bio_flex.HOME[source]
    day, _, _ = rules.austin_bio_flex.FINAL[home]
    conflicting = SimpleNamespace(final={"10000": (day, 0, 1440)})
    assert "p99_clash" in rules.gate(conflicting, (source, "10000"))
    conflicting.final["10000"] = (day, 10, 20)
    assert "p99_clash" not in rules.gate(conflicting, (source, "10000"))
