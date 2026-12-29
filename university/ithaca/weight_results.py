"""Audited aggregate publication of the historical integer-weight bounds."""
from __future__ import annotations

import argparse
from . import projection, weight_study as study
from .audit import ensure, fingerprint

OBSERVED = "925b35575431cacdcdf4c265fa2c8ce5e3618253cfb3e840fb56003361c0bfdd"
COMMIT = "9626d37f6fbf9a3df4c352f01b903c60639aa495"
DOCUMENT = study.HERE / "WEIGHTS.md"


def confirm(data):
    projection.validate(study, data)
    for a in [data["host"], *(s["host"] for s in data["sessions"])]:
        ensure(a["commit"] == COMMIT and a["dirty"] is False, "Wrong source version")
    for item in data["results"]:
        if item["error"]:
            continue
        p = item["result"]["proof"]
        lower = max(x["lower"] for x in (p["pricing"], p["verifier"]))
        if p["exact"]:
            ensure(all(t["exact"] and t["upper"] == t["lower"] == lower == p["B"]
                       for t in [p["pricing"], p["verifier"]]), "Two price calculations disagree")
        ensure(p["ceiling"] == -(-p["W"] // p["B"]), "Incorrect integer ceiling")
    return data


def load():
    data = confirm(study.read(study.ARCHIVE))
    ensure(fingerprint(data) == OBSERVED, "Changed historical observations")
    return data


def limits(data, scope):
    lo, hi = study.interval(scope)
    for row in data["results"]:
        if row["case"]["scope"] == scope and row["in_time"] and not row["error"]:
            lo = max(lo, row["result"]["proof"]["ceiling"])
    ensure(lo <= hi, "Conflicting endpoints")
    return lo, hi


def progress_rows():
    data = load()
    for row in data["results"]:
        scope, rule, size = (row["case"][k] for k in ("scope", "rule", "count"))
        meta = dict(**data["graphs"][scope], **row["case"], in_time=row["in_time"],
                    peak_mib=row.get("peak_mib"), error=row["error"])
        state = "not_evaluable" if row["error"] else "observed_only" if row["in_time"] else "budget_exceeded"
        if not row["error"]:
            p, m = row["result"]["proof"], row["result"]["master"]
            meta.update(W=p["W"], B=p["B"], exact=p["exact"], weighted_bound=p["ceiling"],
                        prior=p["prior"], improvement=p["improvement"], rounds=m["rounds"], stop=m["stop"])
        yield dict(school_id="cornell.edu", term="2019-fall",
                   scenario_id=f"weighted_projection_{scope}_{rule}_{size}",
                   run_id=study.SPEC["id"], evidence_type="public_simulation",
                   **projection.UNSCORED, coverage=meta, status=state,
                   runtime_s=row["elapsed_ns"]/1e9 if "elapsed_ns" in row else None,
                   blocker="historical_one_slot_projection_missing_demand_and_teaching_permissions",
                   artifact_path="university/ithaca/weight-results.json")


def report(data):
    joint, small = (limits(data, scope) for scope in study.SCOPES)
    improved = [r for r in data["results"] if r["in_time"] and not r["error"]
                and r["result"]["proof"]["improvement"] > 0]
    ensure((joint, small) == ((24,31),(16,21)) and len(improved) == 2, "Revisit release narrative")
    top, other = [r["result"]["proof"] for r in improved]
    ensure(all(r["case"]["scope"] == "bracket" and r["case"]["count"] == 144 for r in improved)
           and top["B"] == other["B"] == 1_000_001 and min(top["W"],other["W"]) > 15*top["B"],
           "Incorrect example")
    text = [
        "# Cornell · Why fifteen slots cannot work in one historical projection", "",
        "For the 14,811 people in the undergraduate-coded subset of the Fall 2019 records, "
        "any clash-free assignment of the 4,209 observed class nodes to equal slots needs "
        f"**at least {small[0]} slots**. The best verified interval in this experiment is "
        f"**{small[0]}–{small[1]}**, up from 15–21. With both enrollment levels together "
        f"(22,051 people and 6,072 nodes), the interval stays at **{joint[0]}–{joint[1]}**.", "",
        "A node receives exactly one abstract slot. Keeping all recorded class combinations intact "
        "is the sole scheduling constraint here. The undergraduate code includes pre-baccalaureate "
        "continuing education. Real meeting patterns, unserved requests, room and instructor "
        "availability, travel and eligibility are outside this model. No whole-school success rate "
        "can be computed from these results.", "",
        "[Source and coverage](../provenance/cornell_enrollment/) · [Earlier assignments](BOUNDS.md) · "
        "[Method](WEIGHT-METHOD.md) · [Preregistration](fractional.json) · [Aggregate records](weight-results.json)",
        "", "## What changed", "",
        f"With weights on 144 nodes, the first selection gives a total of **{top['W']:,}**. Two "
        f"separate searches verify that any slot can hold at most **{top['B']:,}**. Fifteen slots "
        f"would hold at most **{15*top['B']:,}**, leaving {top['W']-15*top['B']:,} units of weight "
        "unplaced. The other selection independently clears the same threshold with "
        f"{other['W']:,} total units. Every node outside the selection has weight zero. This argument "
        "still applies to the complete graph. The weights are dimensionless and say nothing about "
        "class capacity or the number of people left without seats.", "",
        "## All registered attempts", "",
        "Each row starts from the original graph. The integer lower bound is the ceiling of total weight "
        "W divided by B, the upper bound on the weight of one slot. A weak row leaves the previous "
        "lower bound in force. The upper endpoints come from previously audited complete assignments.", "",
        "| Scope | Selection | Nodes | W | B | Lower bound | Increase | LP rounds | End of LP search | Seconds |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |",
    ]
    unresolved = []
    for row in data["results"]:
        ensure(row["in_time"] and not row["error"] and row["result"]["proof"]["exact"], "Incomplete archive")
        c, p, m = row["case"], row["result"]["proof"], row["result"]["master"]
        if m["stop"] != "no_found_violation":
            unresolved.append(c)
        scope = "Both" if c["scope"] == "joint" else "Undergraduate code"
        text.append(f"| {scope} | {c['rule']} | {c['count']} | {p['W']:,} | {p['B']:,} | "
                    f"{p['ceiling']} | {p['improvement']} | {m['rounds']} | "
                    f"{m['stop'].replace('_',' ')} | {row['elapsed_ns']/1e9:.3f} |")
    ensure(unresolved == [dict(scope="joint", rule="core", count=144)], "Unexpected LP stop")
    peak = max(r["peak_mib"] for r in data["results"])
    text += [
        "", "## What the two audits certify", "",
        "The linear program on the 144-node core for both levels stopped unresolved. Its last weights "
        "were checked anyway and supplied only 14, below the existing 24. Both exact integer searches "
        "agreed on B in all 16 rows, including that case. Agreement concerns the maximum weight of a "
        "single slot for the chosen weights. It does not establish the best possible weights or the "
        "minimum number of slots.", "",
        f"All 16 runs finished within 90 seconds each. Peak memory reached {peak:.2f} MiB under a "
        "1,024 MiB limit. Timings include the second integer calculation. The archive logs shared "
        "source retrieval, graph reconstruction and prior clique verification separately.", "",
        "Run `python -m university.ithaca.weight_results` to verify the archive and report offline. "
        "Run `python -m university.ithaca.weight_study replay` to rebuild from the checksum-pinned "
        "public file and check the fingerprints of both integer calculations. Detailed weights and "
        "individual registrations remain in process memory.", ""
    ]
    return "\n".join(text)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--build", action="store_true")
    args = cli.parse_args()
    data = load()
    body = report(data)
    if args.build:
        DOCUMENT.write_text(body, encoding="utf8", newline="\n")
    ensure(body == DOCUMENT.read_text("utf8"), "Weighted results table differs")
    print(study.SPEC["id"], *(limits(data, s) for s in study.SCOPES), OBSERVED)
