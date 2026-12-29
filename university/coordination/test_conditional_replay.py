"""Adversarial checks for offsetting subgroup gains, protected rights and the attempt journal."""
from copy import deepcopy

import pytest

from ..campus.audit import audit
from ..campus.fixtures import capacity_demo
from ..campus.metrics import measure
from ..campus.protocol import digest, freeze
from . import conditional_panel as panel, conditional_adjudicate as judge, conditional_search as search
from .study import store


def one_seat():
    doc = capacity_demo(1, 2)
    people = [s["id"] for s in doc["students"]]
    plan = dict(input_hash=digest(doc), open=doc["published"],
                assignments={people[0]: dict(R1=[dict(course="A", sections=["A1"])]), people[1]: {}})
    checked = audit(doc, plan)
    members = [set(people), {people[0]}, {people[1]}]
    cells = [dict(axis="overall" if i == 0 else "year", labels=[str(i)], index=i, N=len(ids),
                  K=int(i != 2), H=len(ids), raw=1, target=len(ids)) for i, ids in enumerate(members)]
    refs = dict.fromkeys(panel.METHODS)
    refs["blind"] = plan, checked
    return panel.Panel(doc, doc, plan, checked, measure(doc, checked, daily=True), members,
                       [digest(sorted(m)) for m in members], cells, refs, freeze(doc), dict(split="development"))


def test_equal_total_can_hide_a_complete_loss(tmp_path, monkeypatch):
    p = one_seat()
    scan, domains = panel.inspect(p)
    assert panel.jobs(scan) == [dict(key="group-2", regime="A", group=2)]
    attempts = search.perform(p, scan, domains, tmp_path, "unit")
    checks = judge.adjudicate(p, scan, domains, attempts, "unit")
    s = judge.summary(scan, checks)
    assert s["A_exact"] == s["B_exact"] == s["others_exact"] == 2
    assert s["A_can_gain"] == 1 and s["others_can_gain"] == 0
    assert checks["A"][2]["lower"] == checks["A"][2]["upper"] == 1
    assert checks["B"][2] == checks["others"][2]["upper"] == 0
    proposal = checks["candidates"]["group-2"]["effects"]
    assert proposal["losses"] == [1, 1, 0] and proposal["gains"] == [1, 0, 1]
    assert proposal["people"]["full_lost"] == proposal["people"]["full_gained"] == 1
    assert proposal["groups_lower"] == proposal["groups_higher"] == 1
    assert not proposal["workload"]["guarded"]
    assert proposal["workload"]["student"]["guard_violators"] == 2
    assert proposal["workload"]["student"]["term"]["homework_minutes"]["before_missing"] == 2
    monkeypatch.setattr(search.seek, "solve", lambda *args, **kwargs: pytest.fail("Repeated trial"))
    assert search.perform(p, scan, domains, tmp_path, "unit") == attempts
    saved, independent = panel.inspect(p, claimed=scan)
    assert judge.adjudicate(p, saved, independent, attempts, "unit") == checks


def test_incomplete_logs_and_damaged_certificates_cannot_earn_a_witness(tmp_path):
    p = one_seat()
    scan, domains = panel.inspect(p)
    attempts = search.perform(p, scan, domains, tmp_path, "unit")
    with pytest.raises(ValueError):
        judge.adjudicate(p, scan, domains, [], "unit")
    with pytest.raises(ValueError):
        judge.adjudicate(p, scan, domains, attempts+attempts, "unit")
    damaged = deepcopy(attempts)
    damaged[0]["table"]["runs"][0][0] = 2
    with pytest.raises(ValueError):
        judge.adjudicate(p, scan, domains, damaged, "unit")
    changed = deepcopy(scan)
    changed["other_groups"]["protected_upper"][2] = 1
    with pytest.raises(ValueError):
        panel.inspect(p, claimed=changed)
    costly = deepcopy(attempts)
    costly[0]["report"]["peak_mib"] = 769
    with pytest.raises(ValueError):
        judge.adjudicate(p, scan, domains, costly, "unit")
    costly[0]["report"]["eligible"] = False
    lost = judge.adjudicate(p, scan, domains, costly, "unit")
    assert lost["A"][2]["lower"] == 0 and lost["A"][2]["upper"] == 1
    assert not lost["A"][2]["exact"]
    assert lost["candidates"]["group-2"]["reason"] == "outside_budget"
    stopped = tmp_path / "halted"
    store(stopped / "attempts" / p.doc["school_id"] / "group-2.started.json", attempts[0]["stamp"])
    recorded = search.perform(p, scan, domains, stopped, "unit")
    assert recorded[0]["report"]["status"] == "INTERRUPTED"
    assert judge.summary(scan, judge.adjudicate(p, scan, domains, recorded, "unit"))["failures"] == ["group-2"]
