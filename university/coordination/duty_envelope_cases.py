"""Check necessary workload limits with independent raw schedules on four tiny systems."""
from itertools import product

from ..campus import fixtures
from ..campus.audit import audit
from ..campus.horizon import remaining_term
from ..campus.protocol import digest
from . import duty_cases, duty_envelope, fresh_audit
from .oracle import require

KINDS = ("only", "spare", "capped", "team")


def example(kind):
    require(kind in KINDS, "Unregistered miniature")
    doc = fresh_audit.miniature("safe")
    doc["school_id"] = "permissions-" + kind + ".example"
    x, y = doc["sections"]
    x["required"] = y["required"] = False
    y["options"][0]["pattern"] = "M2"
    y["options"].append(fixtures.option("replacement", "M2", "H1", "T0", 1))
    for teacher in doc["teachers"]:
        teacher.update(max_sections=1, max_minutes=120, max_weekly=60, max_daily=120)
    doc["teachers"].append(fixtures.staff("T2", ["X"], max_sections=int(kind != "capped"),
                                          max_weekly=60, max_daily=60))
    if kind != "only":
        staff = ["T0", "T2"] if kind == "team" else "T2"
        extra = fixtures.option("shared", "M1", "H0", staff, 2)
        doc["sections"][0]["options"].append(extra)
    assignments = {}
    for p in doc["students"]:
        c = p["requests"][0]["courses"][0]
        assignments[p["id"]] = {"R1": [dict(course=c, sections=["S-" + c])]}
    before = dict(input_hash=digest(doc), open=doc["published"].copy(), assignments=assignments)
    baseline = audit(doc, before)
    require(baseline["valid"] and baseline["K"] == 3, "Failed original miniature")
    after = remaining_term(doc, before, "2026-09-14", baseline)
    after["teachers"][1]["unavailable"] = [fixtures.slot("M", "00:00", "24:00")]
    return after, before, {"P2"}, {"S-Y"}


def exhaustive():
    records = []
    for kind in KINDS:
        doc, before, affected, damaged = example(kind)
        proof = duty_envelope.envelope(doc, before, affected, damaged)
        checked = valid = recovered = 0
        successful = set()
        for own, spare, minutes, week in product((0, 1), (0, 1), (0, 59, 60), (0, 59, 60)):
            # A second path writes original limits directly. No workload or
            # envelope functions are used in choosing admissible timetables.
            staff = [dict(doc["teachers"][0], max_sections=1 + own, max_minutes=120 + minutes,
                          max_weekly=60 + week), doc["teachers"][1],
                     dict(doc["teachers"][2], max_sections=int(kind != "capped") + spare)]
            trial = dict(doc, teachers=staff)
            budget = (own + spare, minutes, week)
            for plan in duty_cases.complete_domain(trial):
                checked += 1
                score = audit(trial, plan, affected=affected)
                if not score["valid"]:
                    continue
                valid += 1
                if score["K"] != 3:
                    continue
                recovered += 1
                require(duty_envelope.surviving(proof, budget), "A valid raw recovery was improperly excluded")
                successful.add(budget)
        minimum = sorted(b for b in successful if not any(a != b and all(x <= y for x, y in zip(a, b, strict=True))
                                                         for a in successful))
        records.append(dict(case=kind, trials=checked, valid=valid, full=recovered,
                            minimal=[list(b) for b in minimum], pass_95=None))
    return records
