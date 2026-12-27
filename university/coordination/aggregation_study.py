"""Prospective follow-up on every normal and demographic-scaling fixture."""
from __future__ import annotations

import argparse
from collections import Counter
from fractions import Fraction
from math import ceil, floor
from pathlib import Path

from ..campus.disrupt import design, impact
from ..campus.protocol import cohort, digest, freeze
from ..campus.witness import unpack
from . import aggregation, ledger, oracle, study
from .allocation import memberships
from .fixtures import DEVELOPMENT, STRESS, stress, tiny, unequal
from .oracle import require
from .runner import verify

HERE = Path(__file__).parent
ARCHIVE = HERE / "aggregation-results.json"
FILES = ("aggregation-protocol.json", "aggregation-bounds.md", "projection.py",
         "aggregation.py", "aggregation_study.py")


def fingerprint():
    files = {name: (HERE / name).read_text("utf8") for name in FILES}
    return dict(aggregation=digest(files), previous=study.fingerprint(),
                first_release=digest(study.read(ledger.ARCHIVE)))


def units():
    return [*DEVELOPMENT, *(f"stress-{n}" for n in STRESS)]


def get(name):
    require(name in units(), "Unregistered case")
    if name in DEVELOPMENT:
        return DEVELOPMENT[name](), "development"
    return stress(int(name[7:])), "stress"


def _objective(bundle):
    summary = bundle["summary"]
    eq = summary["equity"]
    return [-summary["K"], [-eq["worst"][0], eq["worst"][1]],
            eq["largest_capped_shortfall"], eq["capped_shortfall_sum"], eq["groups_below"]]


def prove(doc, summary, limits, attained, affected=()):
    """Use strict rational inequalities with independent denominator partitions.

    No grid arithmetic or projected decision variables are used in this proof.
    Every possible profile must satisfy the individual ceilings. The proof
    applies conditionally to the already fixed total number of awards.
    """
    if not attained:
        return
    aggregation.check_bounds(summary, attained)
    coverage = summary["equity"]
    guaranteed = Fraction(*coverage["worst"])
    gap = Fraction(*coverage["largest_capped_shortfall"])
    k = summary["K"]
    partition = {"campus", "year", "major", "major_year", "discipline", "affected"}
    for uid, person in cohort(doc)[0].items():
        counts = Counter(key[0] for key in memberships(person, uid in affected))
        partition = {axis for axis in partition if counts[axis] == 1}
    require(sorted(partition) == attained["partition"], "Different disjoint axes")
    rows = {axis: [] for axis in partition}
    impossible_better_floor = False
    for key, n, h in limits:
        if Fraction(h, n) == guaranteed:
            impossible_better_floor = True
        if key[0] in rows:
            rows[key[0]].append((n, min(h, ceil(Fraction(95 * n, 100)))))
    smaller_gap_impossible = gap == 0
    total = 0
    for groups in rows.values():
        require(sum(n for n, _ in groups) == summary["N"], "Incomplete partition")
        impossible_better_floor |= sum(floor(guaranteed * n) + 1 for n, _ in groups) > k
        smaller_gap_impossible |= sum(max(ceil(guaranteed * n), t - ceil(gap * n) + 1)
                                      for n, t in groups) > k
        total += max(0, sum(t for n, t in groups) - k)
    require(impossible_better_floor and smaller_gap_impossible and total == coverage["capped_shortfall_sum"],
            "A claimed tight conditional bound has no independent proof")


def exhaustive():
    ref = oracle.exhaustive()
    results = []
    for cell in ref["groups"]:
        a, b, _ = cell["sizes"]
        d = unequal((a, b), cell["seats"], 1)
        run = aggregation.execute(d)
        require(run["solver"]["complete_search"] and _objective(run) == cell["objective"],
                "Aggregate objective differs from subset enumeration")
        prove(d, run["summary"], study.possible(d), run["solver"].get("attained_bounds"))
        results.append(cell["objective"])
    for cell in ref["joint"]:
        d, p = tiny()
        options = {}
        if cell["disrupted"]:
            event = design(d, p, "instructor_absence", "medium")
            context = impact(d, p, event)
            options = dict(before=p, affected=context["affected"], preserve=context["intact"],
                           change_ceiling=0)
            d = context["changed"]
        run = aggregation.execute(d, **options)
        expected = list(cell["objective"])
        actual = _objective(run)
        selected = run["solver"]["plan"]
        if options:
            edits = sum(selected["open"].get(s) != o for s, o in p["open"].items())
            changes = sum(selected["assignments"][u] != p["assignments"][u] for u in p["assignments"])
            actual = actual[:1] + [edits, changes] + actual[1:]
        seats = sum(o["capacity"] for s in d["sections"] for o in s["options"]
                    if selected["open"].get(s["id"]) == o["id"])
        actual += [len(selected["open"]), seats]
        require(run["solver"]["complete_search"] and actual == expected,
                "Incorrect aggregate joint optimum")
        limits = study.possible(d, options.get("affected", ()))
        prove(d, run["summary"], limits, run["solver"].get("attained_bounds"),
              options.get("affected", ()))
        results.append(actual)
    return dict(checked=len(results), objectives_hash=digest(results))


def registration():
    cases = {}
    for name in units():
        d, v = get(name)
        cases[name] = digest(freeze(d, variant=v))
    return dict(source=fingerprint(), cases=cases, id=aggregation.VERSION,
                evidence_type="synthetic", pass_95=None)


def run_unit(name, registration):
    d, v = get(name)
    m = freeze(d, variant=v)
    require(registration["cases"][name] == digest(m), "Input changed")
    bundle = aggregation.execute(d, variant=v, manifest=m)
    run = bundle["solver"]
    bounds = [list(x) for x in study.possible(d)]
    checked = study.seal_result(d, bundle, bounds)
    row = ledger.compact(name, "aggregation", checked)
    row.update(attained=run.get("attained_bounds"), fallback=run.get("fallback"),
               bound_hash=digest(bounds), environment=bundle["environment"])
    return row


def verify_unit(row, reg):
    name = row["name"]
    d, variant = get(name)
    m = freeze(d, variant=variant)
    T = row["log"]
    require(reg["cases"][name] == digest(m) and m["seed"] == T["seed"] and
            all(T[key] == value for key, value in m["limits"].items()),
            "Different test or solver budget")
    limits = [list(x) for x in study.possible(d)]
    require(row["bound_hash"] == digest(limits), "Individual limits changed")
    raw = dict(T, plan=unpack(row["table"], m), individual_bounds=limits)
    review, summary = verify(d, m, raw)
    require(row["outcomes"] == digest(review["outcomes"] if review else None),
            "Full student roster changed")
    prove(d, summary, limits, row["attained"])
    b = dict(audit=review, solver=raw, summary=summary)
    require(ledger.brief(study.score(d, b, limits)) == row["score"], "Changed metrics")
    print(name, row["score"]["K"], row["score"]["solver"], row["score"]["fairness"],
          f"{row['score']['runtime_s']:.3f}s", flush=True)


def validate(packet):
    reg = packet["registration"]
    require(reg["id"] == aggregation.VERSION and reg["pass_95"] is None and
            reg["evidence_type"] == "synthetic" and list(reg["cases"]) == units() and
            [row["name"] for row in packet["results"]] == units() and packet["oracle"]["checked"] == 47,
            "Incomplete follow-up matrix")
    for row in packet["results"]:
        require(row["score"]["pass_95"] is None and row["method"] == "aggregation",
                "Wrong evidence category")


def run(folder):
    reg = registration()
    registration_path = folder / "suite-manifest.json"
    if not registration_path.exists():
        study.store(registration_path, reg)
    require(reg == study.read(registration_path), "Different registration")
    oracle_stats = exhaustive()
    results = []
    for name in units():
        key = "registration-case" if name == "registration" else name
        path = folder / (key + ".json")
        if not path.exists():
            study.store(path, run_unit(name, reg))
        row = study.read(path)
        verify_unit(row, reg)
        results.append(row)
    packet = dict(registration=reg, oracle=oracle_stats, results=results)
    validate(packet)
    return packet


def replay(packet):
    validate(packet)
    require(packet["registration"] == registration(), "Source or input changed")
    require(packet["oracle"] == exhaustive(), "Reference disagreement")
    for row in packet["results"]:
        verify_unit(row, packet["registration"])


def rows():
    packet = study.read(ARCHIVE)
    validate(packet)
    for item in packet["results"]:
        name, result = item["name"], item["score"]
        school = "demographics.example" if name.startswith("stress-") else DEVELOPMENT[name]()["school_id"]
        yield dict(school_id=school, term="2026-fall", scenario_id="coordination_" + name,
                   run_id=aggregation.VERSION, evidence_type="synthetic", pass_95=None,
                   status=result["status"], blocker="synthetic_development_only",
                   artifact_path="university/coordination/aggregation-results.json",
                   coverage=dict(fairness=result["fairness"], solver=result["solver"],
                                 attained=item["attained"], fallback=item["fallback"],
                                 raw_arithmetic=result["raw_arithmetic"], flow_arcs=result["flow_arcs"]),
                   **{k: result.get(k) for k in ("N", "K", "hard_violations", "runtime_s",
                                                 "student_load_p95", "instructor_load_p95")})


progress_rows = rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("run", "verify", "export"))
    parser.add_argument("--out", type=Path)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    if args.operation == "verify":
        replay(study.read(args.archive))
    else:
        if not args.out:
            parser.error("Provide --out for the local checkpoint directory")
        archive = run(args.out)
        if args.operation == "export":
            study.store(args.archive, archive)
