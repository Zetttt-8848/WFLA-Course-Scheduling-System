"""All solver experiments here use invented minutes, rooms, occupants and features."""
from copy import deepcopy
from dataclasses import replace
from itertools import product
from time import monotonic

import pytest

from ..campus.protocol import digest
from .holds import blocks
from .incident.allocate import Calendar, Job, comparable, optimize
from .incident.archive import (ARCHIVE, checked, fingerprint, inputs, keys, load, outcomes,
                               threshold, timely, validate_counts)
from .incident.audit import Audit, Claim, Event, bound, equivalent
from .incident.source import CFG, reviewed, teaching_days
from .interruption import attempt, interrupted


DAY = "2026-10-12"
A, B, C, D = "CMA X", "CMA Y", "CMB Z", "DMC T"


def room(**overrides):
    base = dict(kind="classroom", unit="student_seats", access="flexible", positions=None,
                unit_conflict=False, single_value=20, computer_places=None, platform=None,
                projection_listed=True, projector_detail=True, board_detail="Yes", board_extra=True)
    return dict(base, **overrides)


def row(i, location, begin, end, *, dates=(DAY,), ug=True, labels=()):
    building, number = location.split()
    m = dict(days="M", dates=list(dates), index=1, start=begin, end=end, building=building,
             room=number, date_basis="regular_projection", teachers=list(labels))
    return dict(unique=f"toy{i}", course="toy", rank="upper" if ug else None, division="toy",
                meetings=[m], extra_meetings=[])


def prepare(rows, places=None, *, closure=A, policy="campus", through=DAY):
    places = places or {k: room() for k in (A, B, C, D)}
    book = Calendar(list(blocks(rows)), places)
    audit = Audit(rows, places)
    jobs = book.instance(closure, through, policy)
    events = audit.select(closure, through, policy)
    audit.compare(jobs, events)
    return jobs, events, audit


def solve(*args, **kwargs):
    jobs, events, audit = prepare(*args, **kwargs)
    ranks, status = optimize(jobs, monotonic() + 15)
    a = audit.check(events, ranks)
    validate_counts(a, list(ranks), status, kwargs.get("closure", A), kwargs.get("policy", "campus"))
    return a


def test_calendar_and_registered_manifest():
    assert len(set(keys())) == len(list(keys())) == 369
    assert len({key[:2] for key in keys()}) == 123
    assert CFG["attempts"] == CFG["workers"] == 1
    assert CFG["through"] == [DAY, "2026-10-18", "2026-12-07"]
    days = teaching_days("MTWRF")
    assert DAY in days and "2026-11-25" not in days and days[-1] == "2026-12-07"
    assert threshold({"covered": 19, "bundles": 20}) is True
    assert threshold({"covered": 18, "bundles": 19}) is False
    assert threshold({"covered": 0, "bundles": 0}) is None


def test_bridge_keeps_all_levels_and_preserves_half_open_boundaries():
    rows = [row(1, A, "09:00", "10:00", labels=("x",)), row(2, A, "10:00", "10:30"),
            row(3, A, "09:30", "10:15", ug=False, labels=("q",)),
            row(4, A, "10:30", "11:00", labels=("x",)), row(5, B, "08:55", "09:00"),
            row(6, C, "09:15", "09:16", ug=False), row(7, D, "09:25", "10:35", ug=False)]
    jobs, events, audit = prepare(rows)
    assert [j.options for j in jobs] == [(B,), (B, C)]
    assert [e.ug for e in events] == [2, 1]
    a = solve(rows)
    assert a["covered"] == 2 and a["ug_moved"] == 3 and a["ug_crossing"] == 0
    assert a["other_moved"] == 1 and a["labels_moved"] == 2 and a["ug_missing_label"] == 1
    assert a["ug_gross_minutes"] == 120 and a["joint_bundles"] == 1
    with pytest.raises(ValueError):
        audit.compare([replace(jobs[0], end=620), jobs[1]], events)
    with pytest.raises(ValueError):
        audit.compare([replace(jobs[0], claims=jobs[0].claims[:-1]), jobs[1]], events)
    with pytest.raises(ValueError):
        audit.compare([replace(jobs[0], options=(A,)), jobs[1]], events)
    for invalid in [(1,), (1, 1, 1), (True, 1), (-1, 0), (2, 1)]:
        with pytest.raises(ValueError):
            audit.check(events, invalid)


def test_incomplete_clock_and_unresolved_special_candidate_do_not_free_room():
    rows = [row(1, A, "09:00", "09:30"), row(2, B, None, None, ug=False),
            row(3, C, "09:29", "09:30", dates=("2026-10-13",), ug=False)]
    rows[-1]["meetings"][0].update(candidate_dates=[DAY], candidate_basis="special_review")
    jobs, _, _ = prepare(rows)
    assert jobs[0].options == (D,)
    assert solve(rows, policy="local")["losses"]["no_equivalent"] == 0
    rows.append(row(4, A, None, None, ug=False))
    assert solve(rows)["losses"]["unresolved_source"] == 1
    rows.append(row(5, A, None, None))
    with pytest.raises(ValueError):
        prepare(rows)


def test_all_windows_and_policy_comparison():
    rows = [row(1, A, "11:30", "12:00", dates=("2026-10-11", DAY, "2026-10-18", "2026-12-07",
                                                       "2026-12-08")),
            row(2, B, "10:30", "11:31", ug=False)]
    assert [solve(rows, through=t)["bundles"] for t in CFG["through"]] == [1, 2, 3]
    assert solve(rows, policy="local")["losses"]["preexisting_hold"] == 1
    assert solve(rows, closure="CMA", policy="local")["losses"]["closed_or_policy"] == 1
    assert solve(rows, closure="CMA")["crossing_bundles"] == 1
    assert solve(rows, policy="none")["losses"]["no_reallocation"] == 1
    assert solve(rows, closure="DMC")["bundles"] == 0


@pytest.mark.parametrize("change", [
    {"kind": "studio"}, {"kind": "conference_room"}, {"single_value": 19}, {"single_value": None},
    {"unit": "attendee_seats"}, {"unit_conflict": True}, {"access": None},
    {"board_detail": "No"}, {"projector_detail": False}, {"board_detail": None},
    {"access": "specified", "positions": 4},
])
def test_insufficient_or_unconfirmed_equipment(change):
    for predicate in (comparable, equivalent):
        assert not predicate(room(), room(**change))
    a = solve([row(1, A, "12:30", "13:00")], {A: room(), D: room(**change)})
    assert a["unserved"] == a["upper"] + 1 == 1


def test_preserve_workstations_board_and_positions():
    mac = room(kind="computer_classroom", computer_places=12, unit="student_workstations", platform="Mac")
    wheel = room(access="specified", positions=2)
    for ok in (comparable, equivalent):
        assert not ok(mac, dict(mac, platform="Windows"))
        assert not ok(mac, dict(mac, computer_places=11))
        assert ok(mac, dict(mac, computer_places=13))
        assert not ok(wheel, dict(wheel, positions=1))
        assert ok(wheel, dict(wheel, positions=3))
        assert not ok(room(board_detail="No", board_extra=True), room(board_detail="No", board_extra=False))
        assert not ok(room(projector_detail=False), room(projector_detail=False))
        assert ok(room(board_detail="No", board_extra=False), room(board_detail="No", board_extra=False))


def test_raw_label_is_not_board_availability():
    text = b"""<main>CMA X Room Style: Classroom, Floor Capacity: 20 student seats + 1 presenter,
        unconstrained wheelchair seating Whiteboard: No Display: LCD Audio: Stereo
        User/Attendee PC Count and Type: No User PCs Document Camera: None</main>"""
    old = dict(room(), reported=[20], whiteboard_listed=True)
    target = reviewed(A, text, old)
    assert target["whiteboard_listed"] and target["board_detail"] == "No"
    assert not comparable(room(), target)
    assert not reviewed(A, text, old)["unit_conflict"]
    assert reviewed(A, text.replace(b"</main>", b" Capacity 20 attendee seats + 1 presenter</main>"),
                    old)["unit_conflict"]
    with pytest.raises(ValueError):
        reviewed(A, text, dict(old, single_value=21))


def test_competing_bundles_signed_order_and_tampering():
    rows = [row(1, A, "09:00", "10:30"), row(2, A, "09:00", "10:00"), row(3, B, "10:00", "11:00")]
    rooms = {k: room() for k in (A, B, C)}
    jobs, events, audit = prepare(rows, rooms, closure="CMA")
    assert optimize(jobs, monotonic() + 15) == ((0, 1), "OPTIMAL")
    a = audit.check(events, [0, 1])
    assert a["covered"] == a["ug_crossing"] == a["losses"]["competition"] == 1
    with pytest.raises(ValueError, match="Occupied destination"):
        audit.check(events, [1, 1])
    with pytest.raises(ValueError, match="Optimality"):
        validate_counts(audit.check(events, [1, 0]), [1, 0], "OPTIMAL", "CMA", "campus")
    assert optimize(jobs, monotonic() - 1) == (None, "TIMEOUT")
    with pytest.raises(TimeoutError):
        bound(events, monotonic() - 1)


def test_brute_force_all_512_tiny_overlap_and_choice_grids():
    # Endpoints include touching, overlap and containment. Independent full Cartesian oracle.
    spans = [(1, 2), (2, 3), (1, 3), (2, 4)]
    for coords, bits in product(product(spans, repeat=3), product((False, True), repeat=3)):
        events, jobs = [], []
        for i, ((start, end), optional) in enumerate(zip(coords, bits, strict=True)):
            options = (B, C) if optional else (C,)
            mask = sum(2 ** t for t in range(start, end))
            members = tuple(Claim((i, j), True, mask, ()) for j in range(i + 1))
            events.append(Event(DAY, A, mask, members, options, None))
            jobs.append(Job(DAY, A, start, end, tuple(m.ref for m in members), len(members), options))
        oracle = {}
        for ranks in product(*(range(1 + len(j.options)) for j in jobs)):
            taken, crossing = set(), 0
            for j, r in zip(jobs, ranks, strict=True):
                if not r:
                    continue
                dest = j.options[r - 1]
                used = {(dest, t) for t in range(j.start, j.end)}
                if used & taken:
                    break
                taken.update(used)
                crossing += j.ug * (dest == C)
            else:
                oracle[ranks] = sum(v != 0 for v in ranks), -crossing
        optimum = max(oracle.values())
        n, c = bound(events)
        trial, status = optimize(jobs, monotonic() + 15)
        assert status == "OPTIMAL" and oracle[trial] == optimum == (n, -c)


def test_synthetic_attempts_and_budget_records():
    rows = [row(1, A, "08:00", "09:00")]
    places = {A: room(), B: room()}
    mark = dict(key=[A, DAY, "local"], started="2026-12-28T00:00:00Z", session={"setup_s": 0})
    result = attempt(mark, Calendar(list(blocks(rows)), places), Audit(rows, places))
    assert result["status"] == "OPTIMAL" and result["metrics"]["covered"] == 1
    assert timely(dict(result, peak_mib=128), mark["session"])
    assert not timely(dict(result, peak_mib=1025), mark["session"])
    assert not timely(dict(result, elapsed_s=30.001), mark["session"])
    assert not timely(interrupted(mark), mark["session"])
    assert not timely(dict(result, peak_mib=None), mark["session"])


def test_incomplete_attempts_cannot_become_success_or_lose_rows():
    machine = dict(system="Toy", os_release="1", machine="toy", logical_cpus=1,
                   python="3", ortools="9", beautifulsoup4="4")
    session = dict(started="2026-12-28T00:00:00Z", freeze="d" * 40, setup_s=1, environment=machine,
                   sources=inputs(), **fingerprint())
    records = [interrupted(dict(key=list(k), started=session["started"], session=session)) for k in keys()]
    p = dict(sessions={digest(session): session}, records=records)
    validated = checked(dict(payload=p, sha256=digest(p)))
    assert all(x["status"] == "simulation_unresolved" and x["pass_95"] is None for x in outcomes(validated))
    for version in (records[:-1], records[1:] + records[:1], records + records[:1]):
        changed = dict(p, records=version)
        with pytest.raises(ValueError):
            checked(dict(payload=changed, sha256=digest(changed)))


def test_release_when_present():
    if not ARCHIVE.is_file():
        pytest.skip("The preregistered result is produced after the analysis freeze")
    p = load()
    rows = list(outcomes(p))
    assert len(rows) == len({(x["scenario_id"], x["run_id"]) for x in rows}) == 369
    assert all(x["evidence_type"] == "public_simulation" and all(x[k] is None for k in (
        "N", "K", "pass_95", "affected", "recovered", "newly_unserved", "hard_violations")) for x in rows)
    changed = deepcopy(p)
    changed["records"].pop()
    with pytest.raises(ValueError):
        checked(dict(payload=changed, sha256=digest(changed)))
