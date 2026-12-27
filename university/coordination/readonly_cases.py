"""Differential tests spanning complete, incomplete, contradictory and malformed ledgers."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from itertools import product

from ..campus.audit import audit
from ..campus.disrupt import impact
from ..campus.horizon import remaining_term
from ..campus.protocol import digest, freeze
from . import fresh_audit, online, placement_cases, readonly
from .oracle import require

FAULTS = (
    "unknown request", "unknown instructor", "unknown assigned identity", "missing identity",
    "duplicate student", "conflicting duplicate", "input digest", "invalid primary label",
    "empty allocation", "incomplete package", "wrong linked section", "teacher clash",
    "room clash", "unqualified", "missing reserve tag", "wrong credit floor", "unknown lock"
)


def miniatures():
    for name in fresh_audit.TINY:
        doc = fresh_audit.miniature(name)
        sections = doc["sections"]
        options = [[None, *(o["id"] for o in s["options"])] for s in sections]
        frozen = digest(doc)
        for placement, present in product(product(*options), product((True, False), repeat=3)):
            opened = {s["id"]: key for s, key in zip(sections, placement, strict=True) if key}
            roster = {}
            for student, yes in zip(doc["students"], present, strict=True):
                request = student["requests"][0]
                course = request["courses"][0]
                used = [s["id"] for s in sections if s["course"] == course]
                record = {request["id"]: [dict(course=course, sections=used)]}
                roster[student["id"]] = record if yes else {}
            yield name, doc, dict(open=opened, assignments=roster, input_hash=frozen)


def fault(name, original, original_plan):
    d, p = deepcopy(original), deepcopy(original_plan)
    first = d["students"][0]
    uid = first["id"]
    chosen = p["assignments"][uid]
    if name == "unknown request":
        first["requests"][0]["courses"] = ["not-in-catalogue"]
    elif name == "unknown instructor":
        d["sections"][0]["options"][0]["teachers"] = ["not-employed"]
    elif name == "unknown assigned identity":
        p["assignments"]["not-enrolled"] = {}
    elif name == "missing identity":
        del p["assignments"][uid]
    elif name == "duplicate student":
        d["students"].append(deepcopy(first))
    elif name == "conflicting duplicate":
        d["students"].append(dict(first, year="4"))
    elif name == "input digest":
        p["input_hash"] = "different"
    elif name == "invalid primary label":
        first["requests"][0]["primary"] = ["different"]
    elif name == "empty allocation":
        p["assignments"][uid] = {}
    elif name == "incomplete package":
        del chosen["R3"]
    elif name == "wrong linked section":
        chosen["R2"][0]["sections"][-1] = "B0-H1-D1"
    elif name == "teacher clash":
        p["open"]["B0-C0-L"] = "C-0-1"
    elif name == "room clash":
        p["open"]["B0-C0-L"] = "C-1-0"
    elif name == "unqualified":
        d["teachers"][1]["qualified"] = []
    elif name == "missing reserve tag":
        first["tags"].remove("priority")
    elif name == "wrong credit floor":
        first["min_credits"] = 10
    elif name == "unknown lock":
        first["locked_sections"] = ["different"]
    else:
        raise ValueError(name)
    if name != "input digest":
        p["input_hash"] = digest(d)
    return d, p


def fixtures():
    d, p = placement_cases.system(400)
    yield "valid", d, p, freeze(d), ()
    for name in FAULTS:
        a, b = fault(name, d, p)
        yield name, a, b, None, ()
    event = placement_cases.incident(d, p, 1)
    projected = remaining_term(d, p, event["cutoff"])
    earlier = dict(p, input_hash=digest(projected))
    yield "projected", projected, earlier, freeze(projected), ()
    malformed = deepcopy(projected)
    malformed["students"][0]["continued_sections"] = ["absent"]
    yield "invalid attendance", malformed, dict(p, input_hash=digest(malformed)), None, ()
    context = impact(d, p, event)
    yield "withdrawals", context["changed"], context["baseline"], None, context["affected"]
    prepared = online.prepare(d, p, event["cutoff"])
    changed, _, affected, result, _, _ = online.repair(prepared, event)
    yield "restored", changed, result, freeze(changed), affected


def compare(doc, plan, manifest=None, affected=()):
    """Compare the original result and every field of a new keyed replay."""
    original = audit(doc, plan, manifest, affected)
    candidate, cache = readonly.check(doc, plan, manifest, affected)
    require(original == candidate and digest(original) == digest(candidate), "Indexed and raw outputs differ")
    require(cache["input_in"] == cache["input_out"] and cache["source_in"] == cache["source_out"],
            "Source or input changed")
    return dict(valid=original["valid"], K=original["K"], N=original["N"],
                violations=original["hard_violations"], hash=digest(original), hits=cache["hits"],
                indices=cache["indices"], fields_equal=True)


def controls():
    """Deliberately inconsistent values must be rejected, without changing modules."""
    raised = []
    for action in ("source", "different key", "extra key", "reuse"):
        cache = readonly.ReadOnce()
        mapping = {i: i for i in range(readonly.MIN_KEYS)}
        require(cache(mapping) is cache(mapping), "Failed reuse")
        try:
            if action == "source":
                readonly._source_guard({**readonly.PIN, **readonly.ADAPTER, "campus/audit.py": "wrong"})
            elif action == "different key":
                mapping[-1] = mapping.pop(0)
                cache.finish()
            elif action == "extra key":
                mapping[-1] = 0
                cache(mapping)
            elif action == "reuse":
                cache.finish()
                cache(mapping)
        except readonly.IntegrityError:
            raised.append(action)
    require(len(raised) == 4, "A guard failed to detect a change")
    return raised


def differential():
    counts, valid, samples = Counter(), Counter(), []
    for name, doc, plan in miniatures():
        score = compare(doc, plan)
        counts[name] += 1
        valid[name] += int(score["valid"])
        samples.append(score)
    require(len(samples) == 408, "Missing miniature")
    cases = {name: compare(d, p, m, affected) for name, d, p, m, affected in fixtures()}
    require(len(cases) == len(FAULTS) + 5 and cases["valid"]["hits"] and cases["projected"]["hits"],
            "Missing differential case or no cache exercise")
    require(cases["restored"]["K"] == 400 and not cases["withdrawals"]["valid"],
            "Missing repair examples")
    return dict(tiny=dict(counts=dict(counts), valid=dict(valid), attempts=len(samples),
                          all_equal=True, hash=digest(samples)), roster=cases,
                rejected=controls(), pass_95=None)
