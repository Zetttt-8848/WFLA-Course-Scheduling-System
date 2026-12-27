"""Cross-check the two aggregate files, export all 72 projections and the public ledger."""
from __future__ import annotations

import argparse

from ..campus.runner import read
from .audit import ensure, fingerprint
from .study import ARCHIVE, HERE, SPEC, SCOPES, LIMITS, validate

OBSERVED = "6a3bf271a023920068d37a7658d89b9583e6a9a4b87b1835567a8d1356bd0ed5"
COMPARISON = "d901750ac8eaf8780f855a1e488df86c93e9bdeb5e5b302c777fda24927720ff"
PAIRS = HERE / "paired.json"
DOC = HERE / "RESULTS.md"
BANDS = ("1-3","4-5","6-7","8+")


def index(data):
    return {(v["case"]["scope"], v["case"]["role"], v["case"]["method"], v["case"]["slots"]):v
            for v in data["results"]}


def cuts(data, scope):
    rows = [r for r in data["results"] if r["case"]["scope"] == scope and not r["error"]]
    return max(r["result"]["size"] for r in rows if r["case"]["role"] == "bound"), min(
        r["result"]["slots"] for r in rows if r["case"]["role"] == "free")


def compare(row, a, b):
    ensure(a["people"] == b["people"] == row["people"] and a["affected"] == row["prior"]
           and b["affected"] == row["after"], "Unmatched people")
    ensure(0 <= row["gained"] <= min(a["affected"],b["clean"])
           and 0 <= row["lost"] <= min(b["affected"],a["clean"])
           and row["prior"] - row["gained"] + row["lost"] == row["after"], "Bad paired changes")


def reconcile(data, counterpart):
    validate(data)
    results = index(data)
    ensure(len(results) == len(data["results"]) and counterpart["study"] == SPEC["id"]
           and counterpart["release"] == fingerprint(data)
           and counterpart["evidence_type"] == "public_simulation"
           and all(counterpart[k] is None for k in ("N","K","pass_95")), "Wrong evidence source")
    for row in data["results"]:
        ensure(row["in_time"] and row["error"] is None, "This summary requires the full timed grid")
        if row["case"]["role"] == "bound":
            continue
        r = row["result"]
        for section in ("by_load","by_level","by_level_load"):
            for k in ("people","registrations","affected","weighted","clean","gained","lost"):
                ensure(sum(slot[k] for slot in r[section].values()) == r["totals"][k], "Margin changed")
        for cell in (r["totals"], *r["by_level_load"].values(), *r["by_level"].values(),
                     *r["by_load"].values()):
            ensure(cell["clean"] == cell["people"] - cell["affected"] and
                   cell["clean_share"] == (cell["clean"]/cell["people"] if cell["people"] else None)
                   and cell["weighted"] >= cell["affected"] >= 0, "Clash summary changed")
    paired = counterpart["paired"]
    within = paired["between_objectives"]
    cross = paired["without_other_levels"]
    ensure(len(within) == 2*len(LIMITS) and len(cross) == 3*len(LIMITS), "Missing comparisons")
    for n in LIMITS:
        def get(s,m):
            return results[s,"limited",m,n]["result"]
        for scope in SCOPES:
            a, b = get(scope,"pairs"), get(scope,"people")
            cells = within[f"{scope}/{n}"]
            compare(cells["any"], a["totals"], b["totals"])
            for band in BANDS:
                compare(cells[band], a["by_load"][band], b["by_load"][band])
        for method in ("greedy","pairs","people"):
            a, b = get("joint",method), get("bracket",method)
            cells = cross[f"{method}/{n}"]
            compare(cells["any"], a["by_level"]["0"], b["totals"])
            for band in BANDS:
                compare(cells[band], a["by_level_load"]["0/"+band], b["by_load"][band])
    for item in (*within.values(), *cross.values()):
        for field in item["any"]:
            ensure(sum(item[k][field] for k in BANDS) == item["any"][field], "Paired totals differ")
    return data, paired


def load():
    data, counterpart = read(ARCHIVE),read(PAIRS)
    ensure(fingerprint(data) == OBSERVED and fingerprint(counterpart) == COMPARISON,
           "Retrieve the two matching published releases")
    return reconcile(data, counterpart)


def progress_rows():
    data, _ = load()
    for row in data["results"]:
        c, r = row["case"], row["result"]
        scope = c["scope"]
        tag = str(c["slots"]) if c["slots"] is not None else c["role"]
        cov = dict(scope=scope, method=c["method"], role=c["role"], in_time=row["in_time"],
                   peak_mib=row["peak_mib"], **data["graphs"][scope]["counts"])
        if c["role"] == "bound":
            cov.update(clique=r["size"], certified_edges=r["covered_edges"])
        else:
            cov.update(slots=r["slots"], people_with_clash=r["totals"]["affected"],
                       clean_baskets=r["totals"]["clean"], weighted_clashes=r["totals"]["weighted"],
                       colliding_edges=r["edges"], busiest=r["peak"])
        yield dict(school_id="cornell.edu", term="2019-fall", scenario_id=f"recorded_baskets_{scope}_{tag}",
                   run_id=SPEC["id"]+"."+c["method"], evidence_type="public_simulation",
                   coverage=cov, N=None, K=None, hard_violations=None, pass_95=None,
                   runtime_s=row["elapsed_ns"]/1e9, status="observed_only",
                   blocker="abstract_slots_observed_enrollment_incomplete_demand_no_faculty_or_rooms",
                   artifact_path="university/ithaca/evidence.json")


def main():
    from .report import table
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--build", action="store_true")
    args = cli.parse_args()
    data, paired = load()
    text = table(data,paired)
    if args.build:
        DOC.write_text(text, encoding="utf8", newline="\n")
    ensure(DOC.read_text("utf8") == text, "Stale projection report")
    print(SPEC["id"], len(data["results"]), OBSERVED, COMPARISON)


if __name__ == "__main__":
    main()
