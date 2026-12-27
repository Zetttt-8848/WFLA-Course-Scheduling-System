"""Reconcile overlapping student outcomes and necessary capacity conditions on fixed menus."""
from __future__ import annotations

from collections import Counter
from copy import copy
from itertools import combinations, islice, product

from ..campus.protocol import cohort, digest
from ..campus.schema import Invalid
from ..trials import cuts
from . import attribution, calendar_routing as routing, calendar_routing_study as previous
from .oracle import require

ID = "coordination-calendar-diagnosis-1"


def _path_blockers(menus, signature):
    """One reproducible first conflict per relaxed combination. Counts refer to baskets, not people."""
    if signature["baskets"]:
        return None
    alternatives = []
    for request in signature["requests"]:
        options = []
        for course in request:
            components = menus.courses[course]["components"]
            options.extend(product(*(menus.by_unit[course, kind] for kind in components)))
        alternatives.append(options)
    blocked = Counter()
    examples = {}
    for row in product(*alternatives):
        basket = tuple(item for group in row for item in group)
        for pair in combinations(basket, 2):
            reason = menus.shared.get(pair, menus.person.get(pair))
            if reason:
                blocked[reason] += 1
                examples.setdefault(reason, [list(choice) for choice in pair])
                break
        else:
            raise Invalid("The raw relaxation missed a compatible basket")
    return dict(requests=signature["requests"], N=signature["size"], choices=list(map(len, alternatives)),
                combinations=sum(blocked.values()), first_conflict=dict(sorted(blocked.items())),
                examples=examples)


def conditions(doc, people):
    """Project only the weights for a group. No access, contract, calendar or occupancy changes."""
    require(people == cohort(doc)[0] and doc["evidence_type"] == "synthetic", "Changed subject")
    rosters = {("overall",): set(people), **attribution.groups(people, set())}
    full = cuts.Relaxation(doc)
    cache = {}
    projections = []
    for label, ids in rosters.items():
        marker = digest(sorted(ids))
        if marker not in cache:
            model = copy(full)
            model.people = {uid: people[uid] for uid in sorted(ids)}
            try:
                proof = model.certificate()
            except Invalid as exc:
                if "too large" not in str(exc) and "Cut budget" not in str(exc):
                    raise
                proof = dict(proof="unresolved", N=len(ids), K_upper=None,
                             input_hash=digest(doc), target=(95 * len(ids) + 99) // 100)
            require(proof["input_hash"] == digest(doc) and proof["N"] == len(ids),
                    "The raw resource inventory changed")
            proof["no_bundle"] = [_path_blockers(model, rule) for rule in proof.get("signatures", ())
                                  if not rule["baskets"]]
            cache[marker] = proof
        projections.append(dict(axis=label[0], labels=list(label[1:]), members=marker, N=len(ids)))
    require(full.people == people and len(projections) == len(rosters), "Different projection population")
    return dict(identities=projections, relaxed=cache)


def classify(outcome, certificate):
    n, k, h, target = (outcome[x] for x in ("N", "K", "H", "target"))
    raw = certificate["K_upper"]
    require(n == certificate["N"] and target == certificate["target"] and 0 <= h <= n and
            (raw is None or 0 <= raw <= n) and
            (k is None or (0 <= k <= h and (raw is None or k <= raw))),
            "Award exceeds a necessary envelope")
    if certificate["proof"] == "mandatory_supply_contradiction":
        require(k is None, "A verified assignment contradicts the raw supply check")
    ceiling = h if raw is None else min(h, raw)
    return dict(N=n, K=k, H=h, target=target, raw_upper=raw, raw_status=certificate["proof"],
                raw_below=raw < target if raw is not None else None, individual_below=h < target,
                raw_tight=k == raw if k is not None and raw is not None else None,
                shortfall=max(0, target - k) if k is not None else None,
                missing_path=n - h, more_excluded=max(0, h - ceiling),
                unresolved_gap=ceiling - k if k is not None else None,
                pass_95=None)


def examine(people, bounds, checks, methods):
    require(tuple(methods) == (*routing.ROLES, "blind"), "Changed historical panel")
    references, assessments, differences = {}, {}, {}
    for name, checked in methods.items():
        review = checked if checked and checked["valid"] else None
        accounting = attribution.report(people, review, bounds)
        references[name] = accounting
        record = accounting[0]
        outcomes = {(r["axis"], *r["labels"]): r for r in [record["overall"], *record["groups"]]}
        require(len(outcomes) == len(checks["identities"]), "Different groups")
        for group in checks["identities"]:
            cell = outcomes[(group["axis"], *group["labels"])]
            proof = checks["relaxed"][group["members"]]
            cell["limits"] = classify(cell, proof)
            if cell["K"] is not None:
                limits = cell["limits"]
                require(limits["missing_path"] + limits["more_excluded"] +
                        limits["unresolved_gap"] == cell["N"] - cell["K"],
                        "Unclassified duplicate memberships or missing service")
        assessments[name] = record
    for name in routing.ROLES:
        differences[name] = attribution.paired(references[name], references["blind"], people=people)
    return dict(conditions=checks, outcomes=assessments, changes=differences, pass_95=None)


def derive(item, checksums):
    key = item["school"]
    doc, blind, manifest, archive, rows, identity = routing.prepare(key, checksums)
    people = cohort(doc)[0]
    methods = {}
    for name, row, (actual, reference) in zip(routing.ROLES, rows,
            islice(routing.prior.observations(archive), len(rows)), strict=True):
        require(actual == row and reference["document"] == doc and row["coverage"]["method"] == name,
                "The registered control changed")
        methods[name] = reference["audit"]
    expected = None
    if item["failure"] is None:
        require(item["identity"] == identity, "Changed calendar input")
        bundle = previous.details(item)
        raw, checked = routing.replay(blind, manifest, bundle["certificate"])
        original = routing.checks.dual(doc, raw["plan"], checked)
        expected = bundle["evidence"]
        bounds = expected["bounds"]
        require(original == expected["original"], "Changed unblinded identities")
        methods["blind"] = checked
    else:
        bounds = routing.study.possible(doc)
        methods["blind"] = None
    require(digest(bounds) == digest(routing.study.possible(doc)), "Changed eligibility graph")
    result = examine(people, bounds, conditions(doc, people), methods)
    if expected:
        for role, change in result["changes"].items():
            prior = expected["controls"][role]
            require(digest(prior["row"]) == digest(rows[routing.ROLES.index(role)]),
                    "Revised original baseline")
            if change["comparable"]:
                require(change["gained"] == len(prior["difference"]["gained"]) and
                        change["lost"] == len(prior["difference"]["lost"]), "Paired control changed")
            else:
                require(prior["difference"] is None, "Missing or unverifiable comparison")
        require(result["outcomes"]["blind"]["overall"]["K"] == item["result"]["K"],
                "New award count changed")
    prior = item["result"]
    candidate = prior.get("candidate_s")
    result["prior_status"] = prior["status"]
    result["budget_ok"] = None if candidate is None else bool(
        prior.get("within_memory") and 0 <= candidate <= manifest["limits"]["seconds"])
    return result


def highlights(report):
    values = report["outcomes"]["blind"]
    all_students = values["overall"]
    labels = values["groups"]
    raw = report["conditions"]
    whole = raw["relaxed"][raw["identities"][0]["members"]]
    award = all_students["K"]
    return dict(N=all_students["N"], old_verified_K=award, statuses=all_students["statuses"],
                prior_status=report.get("prior_status"), budget_ok=report.get("budget_ok"),
                limits=all_students["limits"], groups=len(labels), reasons=all_students["reasons"],
                reasons_exclusive=all_students["exclusive_reasons"],
                groups_below=sum(r["local_95"] is False for r in labels) if award is not None else None,
                groups_zero_paths=sum(r["H"] == 0 for r in labels),
                groups_raw_excluded=sum(r["limits"]["raw_below"] is True for r in labels),
                groups_no_raw_limit=sum(r["limits"]["raw_upper"] is None for r in labels),
                no_compatible_basket=sum(t["N"] for t in whole["no_bundle"]),
                raw_capacity_limits=[[u["course"], u["component"], u["K_limit"]]
                                     for u in whole.get("units", []) if u["K_limit"] < all_students["N"]],
                group_below_memberships=sum(r["N"] - r["K"] for r in labels if r["local_95"] is False)
                                        if award is not None else None,
                baseline_statuses={role: values["overall"]["statuses"] for role, values in report["outcomes"].items()},
                pass_95=None)
