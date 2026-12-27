"""Complete, partial and absent assignments, overlapping groups, one-seat edges and failed searches."""
from copy import deepcopy
from io import StringIO
import csv

import pytest

from ..campus import fixtures as f
from ..campus.audit import audit
from ..campus.protocol import cohort, digest
from ..campus.schema import Invalid
from . import attribution as stats, attribution_cli as cli


def exercise():
    d = f.capacity_demo(40, 40)
    d["courses"].append(f.course("B"))
    d["sections"].append(f.section("B1", "B", [f.option("only", "M2", "R", "T", 40)], required=True))
    d["teachers"][0]["qualified"].append("B")
    d["published"]["B1"] = "only"
    for k, p in enumerate(d["students"]):
        p["requests"].append(dict(id="R2", courses=["B"]))
        p.update(min_credits=6, max_credits=6, majors=["Alpha" if k < 20 else "Beta"])
    d["students"][0]["majors"].append("Beta")
    d["students"][0]["disciplines"].append("Second")
    people = cohort(d)[0]
    ids = list(people)
    full = {f"R{i}": [dict(course=code, sections=[code + "1"])] for i, code in enumerate("AB", 1)}
    plan = dict(input_hash=digest(d), open=d["published"], assignments={uid: full for uid in ids})
    plan["assignments"][ids[0]] = {"R1": full["R1"]}
    plan["assignments"][ids[1]] = {}
    revised = deepcopy(plan)
    revised["assignments"][ids[0]] = full
    hit = set(ids[:2])
    paths = [[list(k), len(m), len(m)] for k, m in stats.groups(people, hit).items()]
    return people, paths, hit, audit(d, plan, affected=hit), audit(d, revised, affected=hit)


def test_people_requests_and_overlapping_reason_profiles():
    people, paths, hit, initial, _ = exercise()
    report, _ = stats.report(people, initial, paths, affected=hit, prior=set(people))
    total = report["overall"]
    assert total["N"] == 40 and total["K"] == 38 and total["local_95"] and total["pass_95"] is None
    assert total["statuses"] == dict(complete=38, partial=1, unassigned=1, unresolved=0)
    assert total["request_units"] == 80 and total["assigned_units"] == 77 and total["mandatory_unmet"] == 3
    assert total["reasons"] == {"credits": 2, "missing:R1": 1, "missing:R2": 2}
    assert sum(x["people"] for x in total["exclusive_reasons"]) == 2
    assert total["retention"] == dict(preserved=38, new=0, lost=2, neither=0)
    for dimension in ("major", "major_year", "discipline"):
        axis = report["axes"][dimension]
        assert axis["membership_count"] == 41 and axis["unique_people"] == 40
        assert axis["multiple_groups"] == axis["extra_memberships"] == 1
        assert axis["extra_by_status"]["partial"] == 1
    assert report["axes"]["year"]["extra_memberships"] == 0


def test_major_below_cut_despite_overall_threshold_and_exact_crossing():
    people, paths, hit, first, second = exercise()
    a = stats.report(people, first, paths, affected=hit)
    b = stats.report(people, second, paths, affected=hit)
    major = next(r for r in a[0]["groups"] if r["axis"] == "major" and r["labels"] == ["Alpha"])
    assert major["K"] == 18 and major["N"] == 20 and major["target"] == 19
    assert not major["local_95"] and major["one_more_crosses"]
    assert a[0]["overall"]["one_loss_breaks"]
    delta = stats.paired(a, b, people=people, affected=hit)
    assert delta["gained"] == 1 and delta["lost"] == 0
    assert delta["matrix"]["partial"]["complete"] == 1
    assert {x["axis"] for x in delta["crossings"]} == {"major", "major_year", "discipline"}
    assert delta["crossing_overlap"] == dict(changed_awards=1, distinct_in_crossings=1,
                                              memberships_in_crossings=3, multiple_crossings=1)


def test_failed_search_has_no_inferred_losses_or_awards():
    people, paths, hit, first, _ = exercise()
    a = stats.report(people, None, paths, affected=hit)
    b = stats.report(people, first, paths, affected=hit)
    total = a[0]["overall"]
    assert total["statuses"]["unresolved"] == 40 and total["H"] == 40
    assert all(total[x] is None for x in ("K", "unserved", "assigned_units", "local_95", "reasons"))
    pair = stats.paired(a, b)
    assert not pair["comparable"] and pair["lost"] is pair["gained"] is pair["crossings"] is None
    assert pair["matrix"]["unresolved"]["complete"] == 38
    unbuilt = stats.report(people, None, None, affected=hit)[0]
    assert unbuilt["overall"]["H"] is None


def test_recovery_uses_every_victim_and_deducts_late_delivery():
    people, paths, hit, _, after = exercise()
    incident = dict(affected=2, intact=38, recovered_offline=1, within_deadline=False,
                    recovered_by_deadline=0, affected_hash=digest(sorted(hit)), newly_unserved=0)
    result, _ = stats.report(people, after, paths, affected=hit, prior=set(people), incident=incident)
    event = result["incident"]
    assert event["offline_missing"] == event["delivered_late_or_over_memory"] == 1
    assert event["by_deadline"] == event["lost_intact"] == 0
    with pytest.raises(Invalid):
        stats.report(people, after, paths, affected=hit, incident=dict(incident, recovered_by_deadline=1))


def test_changed_memberships_outcomes_and_upper_bounds_are_detected():
    people, paths, hit, reviewed, _ = exercise()
    bad = deepcopy(reviewed)
    bad["groups"][0]["K"] += 1
    with pytest.raises(Invalid):
        stats.report(people, bad, paths, affected=hit)
    with pytest.raises(Invalid):
        stats.report(people, reviewed, paths[:-1], affected=hit)
    no_path = deepcopy(paths)
    for entry in no_path:
        if entry[0][0] == "major" and entry[0][1] == "Alpha":
            entry[2] = 0
    with pytest.raises(Invalid):
        stats.report(people, reviewed, no_path, affected=hit)


def test_readable_unknown_counts_are_blank():
    people, _, hit, *_ = exercise()
    missing, _ = stats.report(people, None, affected=hit)
    missing.update(method="test", solver="UNKNOWN", completion_status="unknown")
    data = dict(school_id="mock.example", term="demo", name="fixture",
                evidence_type="synthetic", methods=[missing])
    record = next(csv.DictReader(StringIO(cli.tabulate(data))))
    assert record["N"] == record["unresolved"] == "40"
    assert record["K"] == record["local_95"] == record["pass_95"] == ""
