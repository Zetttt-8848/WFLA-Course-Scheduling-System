"""Tiny exhaustive optima, deliberately corrupt releases and known source identities."""
from collections import Counter
from copy import deepcopy
from itertools import product
from random import Random

import pytest

from .. import retime_run as parent
from ..econ_grid import cohort
from . import audit, archive, bounds, calendar_check as check, model, screen
from .source import CFG, CONTROL, DISC, THEORY, METRICS, pairs, sources, summary


def brute(fixed, switches, records):
    outcomes = []
    for chosen in product(*switches.values()):
        allowed = set(chosen)
        charge = sum(pool[k][1] for pool, k in zip(switches.values(), chosen, strict=True))
        cap = dict(fixed)
        for pool, k in zip(switches.values(), chosen, strict=True):
            cap[k] = pool[k][0]
        people = []
        for n, required, options in records:
            paths = [(slots, v) for slots, v in options if set(slots) <= set(fixed) | allowed]
            if not required:
                paths.append(([], 0))
            people.extend([paths] * n)
        for result in product(*people):
            seats = Counter(k for route, _ in result for k in route)
            if all(v <= cap[k] for k, v in seats.items()):
                outcomes.append(sum(v for _, v in result) - charge)
    return max(outcomes) if outcomes else None


def test_clock_selection_vs_all_tiny_assignments():
    rng = Random(CFG["seed"])
    passed = impossible = tight = 0
    for _ in range(52):
        fixed = {k: rng.randrange(1, 4) for k in "ac"}
        switches = {key: {key+"0": (2, 0), key+"1": (2, 1)} for key in "xy"}
        caps = {**fixed, **{t: n for pool in switches.values() for t, (n, _) in pool.items()}}
        charges = {key: {t: fee for t, (_, fee) in pool.items()} for key, pool in switches.items()}
        model_rows, rows = [], []
        for i in range(rng.randrange(1, 5)):
            mandatory = rng.random() < .47
            n = rng.randrange(1, 3)
            paths = []
            for _ in range(rng.randrange(1, 4)):
                keys = [rng.choice(list(fixed))]
                for item in switches.values():
                    if rng.random() < .64:
                        keys.append(rng.choice(list(item)))
                paths.append((tuple(keys), rng.randrange(-6, 1) if mandatory else 83))
            rows.append((n, mandatory, paths))
            choices = [(str(j), used, value) for j, (used, value) in enumerate(paths)]
            model_rows.append(((str(i),), "required" if mandatory else "", n, choices))
        exact = brute(fixed, switches, rows)
        result, stats = model.pack(caps, charges, model_rows)
        if exact is None:
            assert result is None and stats["status"] == "INFEASIBLE"
            impossible += 1
            continue
        assert stats["status"] == "OPTIMAL" and stats["objective"] == exact
        passed += 1
        prices = bounds.suggest(fixed, switches, rows)
        high = bounds.upper(fixed, switches, rows, prices)
        refined = bounds.upper(fixed, switches, rows, prices, True)
        assert exact <= refined <= high
        tight += int(exact == refined)
    assert passed > 20 and impossible > 0 and tight >= 10


def test_one_shared_clock_never_both_at_once():
    pool = {"d": {"early": 0, "late": 1}}
    fixed = {"lecture": 20, "early": 20, "late": 20}
    students = [(("A",), "", 11, [("d", ("lecture", "early"), 50)]),
                (("B",), "", 9, [("d", ("lecture", "late"), 50)])]
    solution, log = model.pack(fixed, pool, students)
    assert solution[0] == {"d": "early"} and log["objective"] == 550
    # Even when no one uses a section the time decision still exists.
    solution, log = model.pack(fixed, pool, [])
    assert solution == ({"d": "early"}, []) and log["objective"] == 0


def test_dual_negative_intercepts_and_mutually_exclusive_routes():
    cfg = {"fixed": 15}
    pool = {"d": {"early": (20, 0), "late": (20, 1)}}
    rows = [(2, True, [(("fixed",), -9)]), (10, False, [(("early",), 17)]),
            (10, False, [(("late",), 17)])]
    assert bounds.upper(cfg, pool, rows, {}) == 322
    assert bounds.upper(cfg, pool, rows, {}, True) == brute(cfg, pool, rows) == 152
    for prices in ({"early": -1}, {"fixed": True}, {"unknown": 1}, {"late": 1.1}, []):
        with pytest.raises(ValueError):
            bounds.upper(cfg, pool, rows, prices)


def test_priorities_and_guards_do_not_cancel():
    n = 5431
    assert model.objective(n, 1, n, 2*n+6) == 1
    assert audit.objective(n, 1, n, 2*n, 6) == 1
    assert model.objective(n, 0, 0, 2*n+6) > model.objective(n, 0, 1, 0)
    assert model.protects((80, 1, 80, 120), (80, 1, 90, 120), "personal")
    for proposed in ((80, 1, 90, 120), (80, 1, 80, 130)):
        assert not model.protects((80, 1, 80, 120), proposed, "edge_guard")
    for mode in CFG["policies"]:
        assert not model.protects((80, 1, 80, 120), (81, 0, 50, 100), mode)
        assert not model.protects((80, 1, 80, 120), (50, 2, 50, 100), mode)


def test_edit_codec_and_no_identity_swaps():
    roster = [("x", ("A",), ()), ("y", ("A",), ()), ("z", ("B",), ())]
    old = ["u", "u", ""]
    a = [["A"], "u", "v", 1]
    b = [["B"], "", "w", 1]
    assert audit.restore(roster, old, [a, b]) == ["v", "u", "w"]
    assert old == ["u", "u", ""]
    for changed in ([a, a], [b, a], [[["A"], "u", "v", True]], [[["A"], "u", "", 1]],
                    [[["A"], "u", "u", 1]], [[["B"], "u", "v", 1]],
                    [[["A"], "u", "v", 3]], [[["A"], "u", "v", 0]]):
        with pytest.raises(ValueError):
            audit.restore(roster, old, changed)


def test_known_external_occupancy_and_all_contact_dates():
    report = summary()
    assert report["additional_room_rows"] == 274 and report["shared_teaching_rows"] == 5
    assert report["classes"] == 200 and report["registrations"] == 5431
    assert report["missing_credits"] == 173 and report["outside_no_date"] == 181
    assert report["missing_final"] == ["19257"] and report["outside_unknown_place"] == 1
    assert "24314:hold/21942/1" in check.veto("24314", check.times("24314", 1110))
    assert "21874:hold/29873/1" in check.veto("21874", check.times("21874", 1020))
    assert len(check.times("21874", 480)) == 26
    assert check.checked_caps("lower_reported")["21874"] == 30
    assert check.checked_caps("isolate")["21874"] == 30
    assert all(sources()[0][k]["meetings"][0]["room"] for k in DISC)


def test_exam_movements_and_unknown_cannot_be_freed():
    assert len(pairs()) == 6 and len(screen.choices()["21874"]) == 14
    assert set(screen.choices()) == set(DISC)
    for k in DISC:
        assert check.permitted(k) == screen.choices()[k]
    a = check.lecture_data("M1500__MW2000")[1]
    b = check.lecture_data(CONTROL)[1]
    assert a[METRICS] == b[METRICS] and a[THEORY]["rooms"] == b[THEORY]["rooms"]
    assert (a[THEORY]["date"], a[THEORY]["start"]) == ("2026-12-15", 1140)
    assert a["19257"] is b["19257"] is None
    assert check.lecture_events("M1500__MW2000")[METRICS][0][1:3] == (1210, 1290)
    with pytest.raises(ValueError):
        check.lecture_data("M1600__MW2000")


def test_shared_teaching_transfer_in_fixed_origin():
    for gap in (0, 10, 15):
        known = check.faculty(CONTROL, gap)
        assert known["blocked"] == screen.shared_conflicts(gap)
        if gap == 15:
            assert known["blocked"] == {"21966/1>21898": 13}
            assert known["shared"] is None
        else:
            assert known["blocked"] == {} and known["shared"]
        assert known["changed"] == 0


def test_export_tampering_in_existing_control():
    c, old = next(parent.baselines(parent.read(parent.PARENT), False))
    valid = archive.control()
    roster = cohort(c["pair_share"])
    audit.check_origin(c, roster, old)
    for t in (540, 600, 660, 711, 1020, True):
        changed = deepcopy(valid)
        changed["discussions"]["21874"] = t
        with pytest.raises(ValueError):
            check.rebuild(CONTROL, changed["discussions"])
    del valid["discussions"]["21874"]
    with pytest.raises(ValueError):
        check.rebuild(CONTROL, valid["discussions"])
    with pytest.raises(ValueError):
        audit.check_origin(c, roster[:-1], old)
    with pytest.raises(ValueError):
        archive.validate_log({"status": "CONTROL"}, valid, CONTROL, "fixed")
    with pytest.raises(ValueError):
        archive.validate_log({"status": "UNKNOWN"}, valid, CONTROL, "personal")


def test_no_late_result_reclassified_as_success():
    sample = {"attempt": {"log": {"engine_s": 60.0}}, "peak_mib": 1024}
    assert archive.within_budget(sample)
    assert not archive.within_budget({**sample, "peak_mib": 1024.1})
    sample["attempt"]["log"]["engine_s"] = 60.001
    assert not archive.within_budget(sample)


def test_independent_clock_and_cost_checks_on_sample_paths():
    group = ("ECON 101A", "ECON 140")
    policy, gap, pair = "isolate", 15, "M1500__MW1830"
    ids = ("peak", "adjacent", "continuous", "outside_9_17")
    contrasts = {(row.path, tuple(sorted(row.resources))): row.profile
                 for row in model.options(group, policy, gap, pair)}
    second = {}
    for path, required, selected, metrics in audit.variants(group, gap, pair, policy):
        seats = [k for k in required if k not in DISC] + [f"{k}@{t}" for k, t in selected]
        second[path, tuple(sorted(seats))] = tuple(metrics[k] for k in ids)
    assert contrasts and contrasts == second
    assert screen.admitted() == check.available()
    assert check.posted() == screen.fixed_discussions()
