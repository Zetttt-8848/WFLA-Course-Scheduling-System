"""Bind the conditional bounds to all archived plans and their complete overlapping groups."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import islice

from ..campus import metrics
from ..campus.protocol import cohort, digest, freeze
from . import attribution, calendar_diagnosis as diagnosis, calendar_diagnosis_study as previous
from . import calendar_routing as routing, calendar_routing_study as source
from . import conditional_rights as rights, conditional_rights_check as price_check
from . import conditional_support as support
from .conditional_support_check import verify_grid
from .oracle import require

ID = "coordination-conditional-groups-1"
METHODS = ("blind", *routing.ROLES)


@dataclass
class Panel:
    doc: dict
    shuffled: dict
    plan: dict
    baseline: dict
    before: dict
    members: list
    keys: list
    cells: list
    references: dict
    manifest: dict
    source: dict


def _columns(people, record):
    labels = {("overall",): set(people), **attribution.groups(people, set())}
    members, keys, cells = [], [], []
    census = record["conditions"]["identities"]
    values = record["outcomes"]["blind"]
    observed = {(g["axis"], *g["labels"]): g for g in [values["overall"], *values["groups"]]}
    for (label, ids), tag in zip(labels.items(), census, strict=True):
        key = digest(sorted(ids))
        row = observed[label]
        require(tag["members"] == key and tag["N"] == len(ids) == row["N"]
                and (tag["axis"], *tag["labels"]) == label, "Changed subgroup or duplicate")
        if key not in keys:
            members.append(ids)
            keys.append(key)
        j = keys.index(key)
        require(members[j] == ids, "Changed membership")
        cells.append(dict(axis=label[0], labels=list(label[1:]), index=j, N=len(ids), K=row["K"],
                          H=row["H"], raw=row["limits"]["raw_upper"], target=(95*len(ids)+99)//100))
    return members, keys, cells


def counts(members, review):
    require(set(review["outcomes"]) == members[0] and review["N"] == len(members[0]),
            "Wrong number of students")
    completed = {uid for uid, row in review["outcomes"].items() if row["complete"]}
    require(len(completed) == review["K"], "K differs from the individual ledger")
    return [len(completed & g) for g in members]


def panel(item, prior, checksums):
    key = item["school"]
    require(prior["school"] == key and prior["prior"] == digest(item) and item["failure"] is None,
            "Mismatched conditional source")
    doc, shuffled, m, archive, rows, identity = routing.prepare(key, checksums)
    require(identity == item["identity"] and doc["evidence_type"] == "synthetic"
            and item["pass_95"] is None and prior["pass_95"] is None, "Unregistered control")
    people = cohort(doc)[0]
    historical = {}
    archived = source.details(item)
    proof = archived["evidence"]
    for name, expected, (actual, result) in zip(routing.ROLES, rows,
            islice(routing.prior.observations(archive), len(rows)), strict=True):
        require(actual == expected and result["document"] == doc and expected["coverage"]["method"] == name,
                "Changed academic menu or method")
        control = proof["controls"][name]
        require(digest(actual) == digest(control["row"]) and digest(result["certificate"]) == control["certificate"],
                "Changed reference receipt")
        inspected = result["audit"]
        if not inspected or not inspected["valid"]:
            require(control["original"] is None, "Inconsistent unresolved control")
            historical[name] = None
        else:
            require(digest(inspected) == control["original"]["check"], "Independent coverage differs")
            historical[name] = result["plan"], inspected
    raw, checked = routing.replay(shuffled, m, archived["certificate"])
    require(proof["original"] == routing.checks.dual(doc, raw["plan"], checked), "Different prior witness")
    primary = dict(raw["plan"], input_hash=digest(doc))
    historical["blind"] = primary, checked
    individual = routing.study.possible(doc)
    require(digest(individual) == digest(proof["bounds"]), "Individual upper changed")
    report = diagnosis.examine(people, individual, diagnosis.conditions(doc, people),
                               {k: x[1] if x else None for k, x in historical.items()})
    stored = previous.details(prior)
    require(all(digest(stored[k]) == digest(v) for k, v in report.items())
            and diagnosis.highlights(stored) == prior["result"], "Archived diagnostic differs from raw sources")
    members, keys, cells = _columns(people, report)
    for name, result in historical.items():
        if result is None:
            continue
        observed = counts(members, result[1])
        for g in report["outcomes"][name]["groups"]:
            r, = [x for x in cells if x["axis"] == g["axis"] and x["labels"] == g["labels"]]
            require(observed[r["index"]] == g["K"], "Subgroup or original plan changed")
    require(cells[0]["K"] == checked["K"] == item["result"]["K"] == cells[0]["raw"],
            "The predeclared saturation argument does not apply")
    return Panel(doc, shuffled, primary, checked, metrics.measure(doc, checked, daily=True), members, keys,
                 cells, historical, freeze(doc, variant=m["variant"]),
                 dict(routing=digest(item), diagnosis=digest(prior), input=digest(doc), plan=digest(primary),
                      roster=identity["roster"], split=identity["split"], demand=identity["demand"]))


def _screen_bounds(p, old, grid):
    bounds = []
    for j in range(len(p.keys)):
        group = [x for x in p.cells if x["index"] == j]
        bound = [old[0], *[g["N"] for g in group], *[g["H"] for g in group],
                 *[g["raw"] for g in group if g["raw"] is not None]]
        bounds.append(min(bound))
    return {item["minimum"]: [min(a, b) for a, b in zip(bounds, item["upper"], strict=True)]
            for item in grid["floors"]} if grid else {k: bounds for k in range(old[0]+1)}


def _preserved(p, upper):
    """Necessary cuts for keeping all other group counts at least at baseline.

    For each partition cell h at least max(0, K_h - |h & target|) of h's
    protected people must be outside the target. Subtract these disjoint
    contributions from the overall upper. If h itself is the target its
    contribution is zero, so dropping that protection changes no cut.
    """
    axes = sorted({c["axis"] for c in p.cells[1:]})
    groups = {axis: [c for c in p.cells if c["axis"] == axis] for axis in axes}
    partitions = [a for a, rows in groups.items()
                  if sum(c["N"] for c in rows) == len(p.members[0]) and
                  set().union(*(p.members[c["index"]] for c in rows)) == p.members[0]]
    limits, cuts = [], {a: [] for a in partitions}
    for j, ids in enumerate(p.members):
        potential = upper[j]
        for a in partitions:
            outside = sum(max(0, c["K"]-len(p.members[c["index"]] & ids)) for c in groups[a])
            cuts[a].append(upper[0]-outside)
            potential = min(potential, upper[0]-outside)
        limits.append(potential)
    return dict(disjoint_axes=partitions, by_axis=cuts, protected_upper=limits)


def _screen(p, grid, prices):
    current = counts(p.members, p.baseline)
    bounds = _screen_bounds(p, current, grid)
    controls = {}
    for label in METHODS:
        ref = p.references[label]
        if ref is None:
            controls[label] = None
            continue
        observed = counts(p.members, ref[1])
        upper = bounds[observed[0]]
        require(all(a <= b for a, b in zip(observed, upper, strict=True)),
                "The conditional upper excluded an independently audited control")
        controls[label] = dict(observed=observed, upper=upper,
                               plan=digest(ref[0]), ledger=digest(ref[1]["outcomes"]))
    # Only full independent plans meeting the *same* whole-roster floor may witness A.
    eligible = [k for k in METHODS if controls[k] and controls[k]["observed"][0] >= current[0]]
    proven = []
    for i, bound in enumerate(bounds[current[0]]):
        name = max(eligible, key=lambda k: controls[k]["observed"][i])
        n = controls[name]["observed"][i]
        require(current[i] <= n <= bound, "Invalid lower endpoints")
        proven.append(dict(lower=n, upper=bound, witness=name))
    # Under B, if any other person became complete then at least K+1 people
    # would be complete, contradicting the verified original-menu upper.
    stable = _preserved(p, bounds[current[0]])
    require(all(x <= y for x, y in zip(current, stable["protected_upper"], strict=True)), "Unsafe complement")
    return dict(source=p.source, keys=p.keys, groups=p.cells, controls=controls, historical=proven,
                preserve_complete=current, other_groups=stable, support=grid, fixed=prices, pass_95=None)


def inspect(p, *, claimed=None):
    """Offline proof construction or separate replay. Replaying never calls GLOP or CP-SAT."""
    floors = sorted({q[1]["K"] for q in p.references.values() if q})
    grid = None
    if p.baseline["K"] < p.baseline["N"]:
        grid = support.covers(p.doc, p.members, floors) if claimed is None else claimed["support"]
        verify_grid(p.doc, p.members, floors, grid)
    args = (p.doc, p.plan, p.baseline, p.before)
    seats, domains = price_check.rebuild(*args, no_new=True)
    if claimed is None:
        capacity, routes = rights.menus(*args, no_new=True)
        require((seats, domains) == (capacity, routes), "Raw section subsets differ from request routes")
    prices = {}
    current = rights.sums(p.baseline)
    for name in rights.REGIMES:
        proof = (rights.price_certificate(domains[name], seats) if claimed is None else claimed["fixed"][name])
        price_check.verify_prices(domains[name], seats, proof)
        require({k: v["current"] for k, v in proof["certificates"].items()} == current,
                "The partial protection audit changed its reference")
        prices[name] = proof
    result = _screen(p, grid, prices)
    require(claimed is None or digest(result) == digest(claimed), "Different prescreen or membership")
    return result, domains


def jobs(scan):
    """One attempt per distinct unresolved objective, with aliases sharing the plan."""
    work = []
    for j, cell in enumerate(scan["historical"]):
        if cell["upper"] > cell["lower"]:
            work.append(dict(key="group-"+str(j), regime="A", group=j))
    for version in rights.REGIMES:
        for k in rights.CRITERIA:
            row = scan["fixed"][version]["certificates"][k]
            if row["upper"] > row["current"]:
                work.append(dict(key=version+"-"+k, regime=version, criterion=k))
    return work
