"""The review boundary must withstand changed witnesses even after re-signing a fixture."""
from copy import deepcopy
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path

import pytest

from ..baseline.replay import population
from ..campus.protocol import digest, scenarios, PROOFS
from ..campus.runner import read
from ..campus.schema import Invalid
from .__main__ import matrix, outside
from .custody import verify
from .registration import UNITS, EXTREME, ACTIONS, REPAIRS, rebuild, register
from .rehearsal import fixture_reviews, inputs
from .replay import adjudicate
from .service import budget, classify, recovery
from .trial import run


@pytest.fixture(scope="module")
def study_run():
    doc, recipes, study = inputs()
    pins, start, finish = fixture_reviews(study)
    trial = run(doc, recipes, study, pins, start)
    return dict(doc=doc, recipes=recipes, study=study, trust=pins, receipts=start, trial=trial), finish


def _review(bundle, finish):
    receipts = {**bundle["receipts"], "finish":finish(bundle["trial"])}
    return adjudicate(**{**bundle, "receipts":receipts})


def _edit(action):
    action["bytes"] = len(json.dumps(action["result"], ensure_ascii=False, allow_nan=False,
                                     separators=(",", ":")).encode())


def test_population_is_determined_by_rank_and_missing_evidence_stays_missing():
    data = matrix()
    assert set(data["schools"]) == {x["domain"] for x in population()}
    units = {(u["school_id"], u["scenario_id"]) for u in data["required_units"]}
    assert units == {(s, k) for s in data["schools"] for k in scenarios()}
    for u in data["required_units"]:
        assert u["holdout_term"] is u["N"] is u["K"] is u["pass_95"] is None
        assert set(PROOFS) == set(u["missing"])


def test_whole_rehearsal_has_no_real_pass(study_run):
    bundle, finish = study_run
    result = _review(bundle, finish)
    assert len(result["arms"]) == len(ACTIONS) + (len(UNITS) - 1) * len(REPAIRS)
    assert result["unverified"] == list(scenarios()) and not result["failed"]
    assert result["pass_95"] is None and all(a["pass_95"] is None for a in result["arms"])
    assert all(sum(x["nominated"] for x in result["arms"] if x["scenario_id"] == s) == 1 for s in UNITS)
    decisions = result["choices"]
    assert decisions["normal"]["K"] == decisions["normal"]["N"] == 6
    assert decisions["normal"]["required"] == 6
    assert decisions["normal"]["groups"] and decisions["normal"]["worst"]
    assert result["comparisons"]["coverage/balanced"]["student"]["common"] == 6
    assert result["comparisons"]["published/balanced-2-1"]["instructor"]["common"] > 0
    assert decisions["demand_surge.light"]["N"] == 7
    assert decisions["demand_surge.light"]["new_N"] == 1
    assert decisions["demand_surge.light"]["victim_threshold"] is None
    assert decisions["demand_surge.light"]["recovery_rate"] is None
    assert decisions["lab_closure.light"]["threshold_met"] is False
    assert decisions["lab_closure.light"]["within_change_limit"] is False
    assert decisions["lab_closure.light"]["affected"] == 3
    assert decisions[EXTREME]["K"] == 0 and not decisions[EXTREME]["required_unit"]
    assert EXTREME not in result["required"]


def test_review_signatures_cannot_transfer_to_another_channel_or_seal(study_run):
    b, finish = study_run
    receipt = {**b["receipts"], "finish":finish(b["trial"])}
    verify(b["study"], b["trust"], receipt, trial=b["trial"])
    altered = {**b["trial"], "attempt":2}
    with pytest.raises(Invalid):
        verify(b["study"], b["trust"], receipt, trial=altered)
    for change in (dict(channel="confirmation"),
                   dict(custodian=b["trust"]["observer"]),
                   dict(observer=b["trust"]["custodian"], custodian=b["trust"]["observer"]),
                   dict(observer="ff"*32), dict(registration="00"*32), dict(register_ref="new")):
        with pytest.raises(Invalid):
            verify(b["study"], {**b["trust"], **change}, receipt, trial=b["trial"])
    with pytest.raises(Invalid):
        fixture_reviews({**b["study"], "channel":"confirmation"})
    for key in ("freeze", "start", "finish"):
        bad = deepcopy(receipt)
        bad[key]["signature"] = "aa"*64
        with pytest.raises(Invalid):
            verify(b["study"], b["trust"], bad, trial=b["trial"])
        del bad[key]
        with pytest.raises(Invalid):
            verify(b["study"], b["trust"], bad, trial=b["trial"])


def test_changed_nomination_budget_and_omitted_population(study_run):
    b, _ = study_run
    for changes in (dict(normal="coverage"), dict(remedy="local"), dict(seed=9),
                    dict(variant="stress"), dict(N=5), dict(channel="confirmation"),
                    dict(limits={**b["study"]["limits"], "seconds":100})):
        # Multiple nominations are legal before registration. The external
        # register, not a reconstruction from the supplied file, freezes the choice.
        altered = {**b["study"], **changes}
        with pytest.raises(Invalid, match="Unpinned"):
            verify(altered, b["trust"], b["receipts"])
        if not {"normal", "remedy"} & changes.keys():
            with pytest.raises(Invalid):
                rebuild(b["doc"], b["recipes"], altered)
    for cut in (True, False):
        doc = deepcopy(b["doc"])
        if cut:
            doc["students"].pop()
            doc["population"]["enrolled_count"] -= 1
        else:
            doc["rooms"][0]["capacity"] += 1
        with pytest.raises(Invalid):
            rebuild(doc, b["recipes"], b["study"])
    doc = {**b["doc"], "term":"2026-fall", "school_id":"berkeley.edu", "evidence_type":"real_full"}
    kwargs = {k:b["study"][k] for k in ("variant", "run_id", "normal", "remedy", "registered_utc", "machine")}
    with pytest.raises(Invalid, match="Stale"):
        register(doc, b["recipes"], channel="confirmation", **kwargs)


def test_invalid_scenario_recipes(study_run):
    b, _ = study_run
    for mutation in ("unknown", "missing", "extra", "fake_surge", "empty", "weaker",
                     "not_a_lab", "closed_subset", "copied_id"):
        r = deepcopy(b["recipes"])
        if mutation == "unknown":
            r["lab_closure.light"]["rooms"] = ["missing"]
        elif mutation == "missing":
            del r["travel_delay.medium"]
        elif mutation == "extra":
            r["travel_delay.extra"] = deepcopy(r["travel_delay.light"])
        elif mutation == "fake_surge":
            r["demand_surge.light"]["new_students"] = []
        elif mutation == "empty":
            r["instructor_absence.medium"]["teachers"] = []
        elif mutation == "weaker":
            r["travel_delay.heavy"]["minutes"] = 5
        elif mutation == "not_a_lab":
            r["lab_closure.light"]["rooms"] = ["H0"]
        elif mutation == "closed_subset":
            r[EXTREME]["buildings"].pop()
        else:
            r["demand_surge.light"]["new_students"][0]["id"] = b["doc"]["students"][0]["id"]
        with pytest.raises(Invalid):
            rebuild(b["doc"], r, b["study"])


@pytest.mark.parametrize("issue", ("duplicate", "missing", "order", "blocked", "start", "impact",
                                    "plan", "elapsed", "overrun", "count", "deadline", "weight"))
def test_cannot_hide_changed_evidence_behind_a_valid_test_signature(study_run, issue):
    b, finish = study_run
    trial = deepcopy(b["trial"])
    rows = trial["actions"]
    selected = rows[0]
    if issue == "duplicate":
        rows.append(deepcopy(selected))
    elif issue == "missing":
        rows.pop(1)
    elif issue == "order":
        rows[0], rows[1] = rows[1], rows[0]
    elif issue == "blocked":
        trial["blocked"] = "invalid_nominated_original"
    elif issue == "start":
        trial["started_utc"] = (datetime.now(timezone.utc)-timedelta(days=1)).isoformat().replace("+00:00","Z")
    elif issue == "impact":
        selected = rows[len(ACTIONS)]
        selected["result"]["disruption"]["victims"]["affected"].pop()
    elif issue == "plan":
        selected["result"]["plan"]["assignments"]["U0-0"] = {}
    elif issue == "elapsed":
        selected["delivery_ns"] = -10
    elif issue == "overrun":
        selected["delivery_ns"] += 2_000_000_000_000
    elif issue == "count":
        selected["result"]["report"]["K"] -= 1
    elif issue == "deadline":
        selected["result"]["job"]["seconds"] = 200
    elif issue == "weight":
        selected["result"]["job"]["weights"] = [20, 5]
    _edit(selected)
    with pytest.raises(Invalid):
        _review({**b, "trial":trial}, finish)


def test_late_witness_and_saturation(study_run):
    b, _ = study_run
    selected = deepcopy(b["trial"]["actions"][0])
    selected["result"]["job"]["peak_mib"] = 700
    _edit(selected)
    for duration, memory, eligible in ((20_000_000_000, 760, True), (20_000_000_001, 760, False),
                                       (1_000_000_000, 770, False), (20_000_000_000, None, False)):
        selected.update(delivery_ns=duration, rss_mib=memory)
        assert budget(b["study"], selected, "normal", "published")["within_budget"] is eligible
    assert classify(100, 95, 0, True, True, True, True, True)["pass_95"] is True
    assert classify(10000, 9499, 0, True, True, True, True, True)["pass_95"] is False
    assert classify(100, 100, 0, True, False, True, True, True)["pass_95"] is False
    assert classify(100, 100, 1, False, True, True, True, True)["pass_95"] is False
    assert classify(100, None, None, False, True, True, True, True)["pass_95"] is False
    assert classify(0, 0, 0, True, True, True, True, True)["pass_95"] is None
    assert classify(100, 100, 0, True, True, True, False, True)["pass_95"] is None
    assert classify(100, 100, 0, True, True, True, True, False)["pass_95"] is None


def test_recomputed_recovery_disallows_losing_an_intact_student(study_run):
    b, _ = study_run
    before = {str(i):dict(complete=True) for i in range(100)}
    broken = {"0"}
    raw = {p:dict(complete=p not in broken) for p in before}
    context = dict(before=dict(outcomes=before), diagnostic=dict(outcomes=raw), baseline=dict(open={}),
                   affected=broken, entrants=set(), intact=set(before)-broken)
    valid = dict(outcomes=before)
    for on_time, expected in ((True, 1), (False, 0)):
        rec = recovery(b["study"], "lab_closure.light", context, dict(open={}), valid, on_time)
        assert rec["raw_recovered"] == 1 and rec["recovered"] == expected
        assert rec["recovery_ok"] is on_time
    changed = dict(outcomes={**before, "1":dict(complete=False)})
    r = recovery(b["study"], "lab_closure.light", context, dict(open={}), changed, True)
    assert r["newly_unserved_ids"] == ["1"] and not r["recovery_ok"]
    reduced = dict(outcomes={"0":dict(complete=True)})
    with pytest.raises(Invalid):
        recovery(b["study"], "lab_closure.light", context, dict(open={}), reduced, True)


def test_duplicate_headers_and_missing_register(tmp_path):
    source = tmp_path / "invalid.json"
    source.write_text('{"N":99,"N":100}', encoding="utf-8")
    with pytest.raises(Invalid):
        read(source)
    with pytest.raises(Invalid):
        outside(Path(__file__))

def test_private_source_ledger_is_read_and_rechecked(tmp_path):
    import hashlib
    from .__main__ import source_check
    if tmp_path.resolve().is_relative_to(Path(__file__).resolve().parents[2]):
        with pytest.raises(Invalid, match="outside"):
            source_check({}, tmp_path)
        return
    local = tmp_path / "evidence"
    local.mkdir()
    sources = {}
    for key in PROOFS:
        value = ("local test record " + key).encode()
        (local / (key + ".record")).write_bytes(value)
        sources[key] = hashlib.sha256(value).hexdigest()
    doc = dict(confirmation=dict(sources=sources))
    source_check(doc, tmp_path)
    (local / "rooms.record").write_text("other version", encoding="utf8")
    with pytest.raises(Invalid, match="rooms"):
        source_check(doc, tmp_path)


def test_a_nominated_failure_blocks_incidents_instead_of_selecting_a_better_arm(study_run):
    base, finish = study_run
    trial = deepcopy(base["trial"])
    trial["actions"] = trial["actions"][:len(ACTIONS)]
    trial["blocked"] = "invalid_nominated_original"
    failed = trial["actions"][0]
    failed["result"].update(plan=None, report=None, error=dict(kind="interruption", message="fixture"))
    _edit(failed)
    result = _review({**base, "trial":trial}, finish)
    assert result["choices"]["normal"]["K"] is None
    assert result["arms"][1]["K"] == 6
    assert result["pass_95"] is None
    assert all(result["choices"][u]["status"] == "no_valid_start" for u in UNITS[1:])


def test_original_published_timetable_is_immutable_even_if_a_different_one_is_valid(study_run):
    from .replay import _arm_contract
    from ..campus.audit import audit
    b, _ = study_run
    p = deepcopy(b["trial"]["actions"][0]["result"]["plan"])
    p["open"]["H0"] = "substitute"
    assert audit(b["doc"], p)["valid"]
    with pytest.raises(Invalid, match="Reference"):
        _arm_contract("published", b["doc"], None, p)
