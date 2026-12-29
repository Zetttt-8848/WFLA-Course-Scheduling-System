"""Decide conditional intervals from full independent witnesses and necessary bounds."""
from __future__ import annotations

from ..campus import witness
from ..campus.audit import audit
from ..campus.protocol import digest
from . import conditional_panel as panel, conditional_rights as rights, conditional_search as search
from .conditional_effects import effects
from .oracle import require


def _check_partition_cuts(p, scan):
    """Recompute by summing assigned intersection caps on a partition forced to total K."""
    rows = p.cells[1:]
    groups = scan["other_groups"]
    expected = [r["upper"] for r in scan["historical"]]
    for axis in groups["disjoint_axes"]:
        parts = [r for r in rows if r["axis"] == axis]
        require(all(sum(uid in p.members[r["index"]] for r in parts) == 1 for uid in p.members[0])
                and sum(r["K"] for r in parts) == p.baseline["K"], "Unjustified partition")
        caps = [sum(min(r["K"], len(ids & p.members[r["index"]])) for r in parts)
                for ids in p.members]
        require(caps == groups["by_axis"][axis], "Invalid bound for the other groups")
        expected = [min(a, b) for a, b in zip(expected, caps, strict=True)]
    require(expected == groups["protected_upper"], "Protection dropped for another group")


def _result(p, scan, job, attempt, domains):
    report, table = attempt["report"], attempt["table"]
    result = dict(key=job["key"], regime=job["regime"], status=report["status"],
                  earned=False, effects=None, original=None, scrambled=None, hard_violations=None,
                  pass_95=None, reason="no_candidate")
    if table is None:
        return result
    plan = witness.unpack(table, p.manifest)
    require(witness.pack(plan, p.manifest) == table, "Noncanonical witness")
    checked = audit(p.doc, plan, p.manifest)
    both = audit(p.shuffled, dict(plan, input_hash=digest(p.shuffled)))
    result.update(original=digest(checked), scrambled=digest(both), hard_violations=checked["hard_violations"])
    if not checked["valid"] or checked != both:
        return dict(result, reason="failed_original_or_scrambled_replay")
    if checked["K"] < p.baseline["K"]:
        return dict(result, reason="whole_roster_floor")
    regime = job["regime"]
    try:
        observed = effects(p, plan, checked, domain=domains.get(regime), details=True)
    except ValueError:
        return dict(result, reason="academic_or_fixed_rights")
    require(checked["K"] == p.baseline["K"], "A witness violates the original raw upper")
    values = observed["counts"]
    if regime == "A":
        score = values[job["group"]]
        require(all(x <= r["upper"] for x, r in zip(values, scan["historical"], strict=True)),
                "A complete timetable contradicts the placement bound")
    else:
        changes = observed["people"]
        require(values == scan["preserve_complete"] and not changes["full_changed"]
                and not changes["full_lost"] and not changes["full_gained"]
                and all(v["down"] == 0 for v in observed["criteria"].values()), "Academic or full losses")
        require(not regime.startswith("P") or changes["removed_items"] == 0, "An enrolled item changed")
        require(not regime.endswith("+") or observed["workload"]["guarded"], "Term burden increased")
        limits = scan["fixed"][regime]["certificates"]
        require(all(v <= limits[k]["upper"] for k, v in observed["totals"].items()),
                "A complete timetable contradicts a price bound")
        score = observed["totals"][job["criterion"]]
    result["effects"] = observed
    if report["value"] != score:
        return dict(result, reason="score_mismatch")
    if not report["eligible"]:
        return dict(result, reason="outside_budget")
    return dict(result, reason=None, earned=True)


def _interval(start, others):
    """The strongest audited lower may come from a different trial in the same regime."""
    best = start.copy()
    for name, value in others:
        if value > best["lower"]:
            best.update(witness=name, lower=value)
    require(best["upper"] >= best["lower"], "Inverted conditional interval")
    return dict(best, exact=best["lower"] == best["upper"])


def adjudicate(p, scan, domains, attempts, study_hash):
    jobs = search.check_receipts(scan, attempts, study_hash)
    _check_partition_cuts(p, scan)
    original = panel.counts(p.members, p.baseline)
    require(scan["preserve_complete"] == original
            and p.baseline["K"] == p.cells[0]["raw"] == original[0],
            "No exact bound under continuing complete entitlements")
    # A blinded witness, verified against the original input, attains B and
    # also attains any equal upper under the additional group protections.
    historical = {}
    used = {row["witness"] for row in scan["historical"]} | {"blind"}
    for label, reference in p.references.items():
        historical[label] = None
        if reference:
            change = effects(p, *reference, details=label in used)
            require(scan["controls"][label]["observed"] == change["counts"],
                    "Changed control or subgroup result")
            historical[label] = change
    candidates = {job["key"]: _result(p, scan, job, a, domains)
                  for job, a in zip(jobs, attempts, strict=True)}

    def eligible(regime):
        for job in jobs:
            code = job["key"]
            row = candidates[code]
            if row["regime"] == regime and row["earned"]:
                yield code, row["effects"]

    whole, protected = [], []
    for i, old in enumerate(scan["historical"]):
        first = _interval(old, ((k, v["counts"][i]) for k, v in eligible("A")))
        whole.append(first)
        all_controls = ((k, historical[k]) for k in panel.METHODS if historical[k])
        sources = [*all_controls, *eligible("A")]
        stable = ((k, v["counts"][i]) for k, v in sources if v["counts"][0] >= original[0] and
                  all(v["counts"][g["index"]] >= g["K"] for g in p.cells if g["index"] != i))
        upper = scan["other_groups"]["protected_upper"][i]
        protected.append(_interval(dict(lower=original[i], upper=upper, witness="blind"), stable))
    partial = {}
    for key in rights.REGIMES:
        by_criterion = {}
        for name, bound in scan["fixed"][key]["certificates"].items():
            ranked = sorted(eligible(key), key=lambda pair: pair[0] != key+"-"+name)
            by_criterion[name] = _interval(dict(lower=bound["current"], upper=bound["upper"], witness="blind"),
                                           ((k, v["totals"][name]) for k, v in ranked))
        partial[key] = by_criterion
    return dict(controls=historical, candidates=candidates, A=whole, B=original, B_witness="blind",
                others=protected, fixed=partial, pass_95=None)


def summary(scan, report):
    roster, *groups = scan["groups"]
    a = [report["A"][r["index"]] for r in groups]
    protected = [report["others"][r["index"]] for r in groups]
    bounds = [v for row in report["fixed"].values() for v in row.values()]
    paired = list(zip(groups, a, strict=True))
    trials = report["candidates"].values()
    return dict(N=roster["N"], old_verified_K=roster["K"], target=roster["target"], raw=roster["raw"],
                split=scan["source"]["split"], nominal=len(groups), distinct_including_overall=len(report["A"]),
                below=sum(r["K"] < r["target"] for r in groups),
                A_exact=sum(i["exact"] for i in a), A_can_gain=sum(i["lower"] > r["K"] for r, i in paired),
                A_new_targets=sum(r["K"] < r["target"] <= i["lower"] for r, i in paired),
                A_below_upper=sum(i["upper"] < r["target"] for r, i in paired),
                B_exact=len(groups), others_exact=sum(v["exact"] for v in protected),
                others_can_gain=sum(i["lower"] > r["K"] for r, i in zip(groups, protected, strict=True)),
                protected_fixed_exact=sum(v["exact"] for v in bounds), fixed_objectives=len(bounds),
                unavailable_controls=sum(v is None for v in report["controls"].values()),
                attempts=len(trials), accepted=sum(r["earned"] for r in trials),
                failures=[r["key"] for r in trials if not r["earned"]], pass_95=None)
