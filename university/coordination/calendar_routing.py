"""Private roster inputs are outside this 41-school, synthetic-only regression."""
from __future__ import annotations

from itertools import islice
import json

from ..campus import metrics
from ..campus.protocol import digest, freeze
from ..campus.witness import compact, unpack
from ..trials import archive as prior, registry
from . import connected_offerings as planner, new_offerings, new_offerings_audit as checks
from . import physical_changes, study
from .allocation import gaps
from .oracle import require

ID = "coordination-calendar-routing-1"
ROLES = ("published", "coverage", "decomposed", "balanced-1-1", "balanced-2-1", "balanced-1-2")
PRIMARY = ("published", "coverage", "balanced-1-1")
SCHOOL_HASH = "7ad7e71ac4d3fb6f002104d1d9a1736c54359b956a39d2ca6db1f3bd4dd5adf6"
ARCHIVE_HASH = "a27e218c8c4922e19bfcad7444f53f64f049b5089e988daccf407e34caaf6d27"
BUDGETS = {"development": (260901, 20), "transfer": (260903, 30)}


def subjects():
    keys = registry.schools()
    require(digest(keys) == SCHOOL_HASH and len(keys) == len(set(keys)) == 41 and
            [len(registry.schools(k)) for k in BUDGETS] == [29, 12] and
            tuple(registry.DESIGN["roles"]) == ROLES and registry.DESIGN["id"] == "policy-grid-v1",
            "Unregistered roster or comparison methods")
    return keys


def blind_input(doc, m):
    require(doc["evidence_type"] == "synthetic" and doc["scenario_id"] == "normal" and
            m == freeze(doc, variant=m["variant"]), "Unregistered source or demand")
    blind = new_offerings.without_hints(doc, seed=m["seed"])
    correspondence = checks.compare(doc, blind)
    frozen = freeze(blind, variant=m["variant"])
    require(frozen == dict(m, input_hash=digest(blind)) and
            new_offerings.without_hints(blind, m["seed"]) == blind,
            "Modified population, variant or option order")
    return blind, frozen, correspondence


def source_checksums():
    values = {k: json.loads((prior.DIRECTORY / (k + ".json")).read_text("utf8"))["checksum"]
              for k in subjects()}
    require(digest(values) == ARCHIVE_HASH, "The reference archive has changed")
    return values


def controls_match(key, archive, rows, checksum):
    require(archive["school_id"] == key and set(archive["normal"]) == set(ROLES)
            and digest([archive, rows]) == checksum, "Changed or missing controls")
    return prior.validate_index(key, rows)[:len(ROLES)]


def prepare(key, checksums):
    require(key in subjects() and digest(checksums) == ARCHIVE_HASH, "Unknown reference")
    doc = prior.generate(key)
    split = registry.variant(key)
    manifest = freeze(doc, variant=split)
    seed, seconds = BUDGETS[split]
    require(doc["school_id"] == key and doc["term"] == "2026-fall" and
            doc["provenance"]["study"] == "policy-grid-v1" and doc["provenance"]["split"] == split and
            manifest["N"] in (64, 96, 128) and manifest["seed"] == seed and
            manifest["limits"] == dict(seconds=seconds, workers=1, memory_mib=768),
            "Wrong term, cohort or split")
    archive, rows = prior.stored(key)
    controls = controls_match(key, archive, rows, checksums[key])
    require(archive["registration"]["frozen"] == manifest, "A registered input has changed")
    blind, m, correspondence = blind_input(doc, manifest)
    identity = dict(school=key, term=doc["term"], split=split, seed=seed, limits=m["limits"],
                    archive=checksums[key], original=digest(manifest), manifest=digest(m),
                    roster=digest(m["member_ids"]), correspondence=correspondence,
                    demand=m["demand_hash"], N=m["N"], calendar=doc["calendar"],
                    provenance=doc["provenance"], pass_95=None)
    return doc, blind, m, archive, controls, identity


def summary(doc, plan, review, bounds):
    if not review or not review["valid"]:
        return None, None, None
    require(review["N"] == len(review["outcomes"]) == len(plan["assignments"]) and
            not review["hard_violations"], "Invalid reference or proposed award")
    fairness = gaps(review, bounds)
    loads = metrics.measure(doc, review, daily=True)
    people = {}
    for role in ("student", "instructor"):
        group = loads[role]
        people[role] = dict(N=len(group["people"]), active=len(group["active_ids"]),
                            personal=digest(group["people"]), active_ids=digest(group["active_ids"]),
                            population=group["all"], served=group["active"])
    stats = {k: review[k] for k in ("N", "K", "groups", "required_met", "required", "teachers_used",
             "first_choices", "approved_alternatives", "choice_total", "open_count", "candidate_sections",
             "hard_violations")}
    stats.update(assignments=digest(plan["assignments"]), outcomes=digest(review["outcomes"]),
                 check=digest(review), positions=digest(plan["open"]), teaching=digest(review["taught"]),
                 fairness=fairness, workload=people, intensity_sources=loads["intensity_sources"],
                 program_peaks=loads["groups"], pass_95=None)
    return stats, loads, physical_changes.build(doc, plan, review)


def _coverage(values, n):
    for v in values.values():
        count = v["difference"]["n"]
        require(count <= n, "More paired measurements than people")
        v["missing_both_or_either"] = n - count
        if not count:
            v.update(worse=None, improved=None, higher=None, lower=None)
    return values


def comparison(old, new, before, after, original, candidate):
    if before is None or after is None:
        return None
    physical = physical_changes.paired(original, candidate)
    paired = metrics.comparison(old, new, before, after)
    gained = sorted(candidate.complete - original.complete)
    require(len(gained) == physical["students"]["complete_gain"] and
            len(paired["lost"]) == physical["students"]["complete_loss"] and
            paired["K_before"] + len(gained) - len(paired["lost"]) == paired["K_after"],
            "A roster or comparison changed")
    people = {}
    for role in ("student", "instructor"):
        data = paired[role]
        left, right = before[role]["people"], after[role]["people"]
        paired_all = {k: metrics.paired(left, right, sorted(left), k) for k in metrics.METRICS}
        people[role] = dict(population=_coverage(paired_all, len(left)),
                            common_active=_coverage(data["paired"], data["common"]),
                            common_active_n=data["common"], paired_deltas=digest(data["deltas"]))
    return dict(physical=physical, gained=gained, lost=paired["lost"],
                mandatory_losses=paired["mandatory_losses"], workload=people,
                no_loss_guard=paired["no_loss_guard"], both_primary_improved=paired["both_primary_improved"],
                pass_95=None)


def candidate(doc, blind, m, raw, checked):
    verified = checks.dual(doc, raw["plan"], checked)
    # Expressions use actual student paths without the pooled physical or flow representation.
    bounds = study.possible(doc)
    if "individual_bounds" in raw:
        require(digest(bounds) == digest(raw["individual_bounds"]), "Different individual eligibility limits")
    restored = dict(raw["plan"], input_hash=digest(doc)) if raw["plan"] is not None else None
    result, loads, view = summary(doc, restored, checked, bounds)
    evidence = dict(correspondence=checks.compare(doc, blind), original=verified, bounds=bounds,
                    eligible_full=sum(h for key, _, h in bounds if key[0] == "campus"),
                    candidate=result, controls={}, pass_95=None)
    require(sum(n for key, n, _ in bounds if key[0] == "campus") == m["N"],
            "The campus population is not a partition")
    return evidence, loads, view


def paired_controls(doc, archive, controls, checked, evidence, loads, view):
    normal = islice(prior.observations(archive), len(ROLES))
    for role, control, (row, prior_state) in zip(ROLES, controls, normal, strict=True):
        require(row == control and role == row["coverage"]["method"] and
                doc == prior_state["document"] and row["pass_95"] is None, "Different comparison record")
        old = prior_state["audit"]
        stats, before, previous = summary(doc, prior_state["plan"], old, evidence["bounds"])
        delta = comparison(old, checked, before, loads, previous, view)
        evidence["controls"][role] = dict(row=row, certificate=digest(prior_state["certificate"]),
                                           original=stats, difference=delta, pass_95=None)
    return evidence


def certificate(bundle):
    proof = compact(bundle)
    proof.update(physical_certificate=bundle["proof"], campus=digest(bundle["audit"]))
    return proof


def replay(blind, m, proof):
    require(proof["manifest_hash"] == digest(m) and proof["input_hash"] == m["input_hash"] and
            proof["roster_hash"] == m["demand_hash"] and proof["variant"] == m["variant"],
            "Different archived input")
    raw = dict(proof["log"], plan=unpack(proof["table"], m))
    require(raw["seed"] == m["seed"] and all(raw[k] == v for k, v in m["limits"].items()),
            "Changed budget")
    checked, totals, physical = planner.review(blind, m, raw)
    require(totals == proof["summary"] and physical == proof["physical_certificate"] and
            digest(checked) == proof["campus"] and
            digest(checked["outcomes"] if checked else None) == proof["outcomes_hash"],
            "Different personal outcomes or timetable")
    return raw, checked
