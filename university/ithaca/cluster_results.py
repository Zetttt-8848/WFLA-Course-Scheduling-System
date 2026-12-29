"""Validate every historical slot trial, including people harmed by a move."""
from __future__ import annotations

import argparse
from . import cluster_study as study, projection, weight_results, second
from .audit import ensure, fingerprint

OBSERVED = "8a5bb253afefac29edafcce2b2d7b91c69770bb7d9927a2862163b1333db6f3c"
BASE = "8aec6868f1b36247deb4cff0190c7ff3af4a41b8"
DOCUMENT = study.HERE/"CLUSTERS.md"


def load():
    data = confirm(study.read(study.ARCHIVE))
    ensure(fingerprint(data)==OBSERVED,"Changed cluster archive")
    return data


def limits(data, prior, scope):
    low, high = weight_results.limits(prior,scope)
    for row in data["results"]:
        if row["error"] or not row["in_time"] or row["case"]["scope"]!=scope:
            continue
        end = row["result"]["final"]
        if not end["edges"]:
            ensure(not end["totals"]["affected"],"Unverified conflict-free assignment")
            high = min(high,end["occupied"])
    ensure(low<=high,"A returned solution violates the verified exclusion")
    return low,high


def confirm(data):
    projection.validate(study,data)
    prior = weight_results.load()
    for host in [data["host"], *(v["host"] for v in data["sessions"])]:
        ensure(host["commit"]==BASE and host["dirty"] is False,"Different measured revision")
    for row in data["results"]:
        if row["error"]:
            continue
        scope = row["case"]["scope"]
        graph = data["graphs"][scope]
        r = row["result"]
        trace = r["trace"]
        end = r["final"]
        group = end["totals"]
        ensure(trace["edges"]==graph["edges"] and trace["pair_incidences"]==graph["weighted"]
               and sum(end["simultaneous"])==graph["classes"]
               and group["people"]==graph["people"] and group["registrations"]==graph["registrations"]
               and {l:v["people"] for l,v in end["by_level"].items()}==graph["levels"]
               and group["clean"]+group["affected"]==graph["people"]
               and group["clean_share"]==group["clean"]/group["people"]
               and r["certificate"]==data["preparation"][f"{scope}/{row['session']}"]["clique"]
               and r["prior_clique"]==study.SPEC["basis"]["intervals"][study.SCOPES.index(scope)][0],
               "Wrong graph, partition or certificate")
        for cells in ("by_level","by_load","by_level_load"):
            for cell in end[cells].values():
                a,b=cell["clean"],cell["people"]
                ensure(cell["clean_share"]==(a/b if b else None),"False clean share")
    for scope in study.SCOPES:
        limits(data,prior,scope)
    return data


def progress_rows():
    data = load()
    for row in data["results"]:
        scope, k = row["case"]["scope"], row["case"]["slots"]
        info=dict(**data["graphs"][scope], **row["case"], error=row["error"],
                  peak_mib=row.get("peak_mib"), in_time=row["in_time"])
        if not row["error"]:
            r = row["result"]
            end, trace = r["final"], r["trace"]
            info.update(control=("saturation","degree")[r["selected"]], status=r["status"],
                        prior_affected=r["controls"][r["selected"]]["affected"],
                        projected_people=end["totals"]["affected"], gained=end["totals"]["gained"],
                        lost=end["totals"]["lost"], edges_remaining=end["edges"], peak=end["peak"],
                        occupied=end["occupied"], simultaneous=max(end["simultaneous"]),
                        steps_before_balancing=trace["steps"], generations=len(trace["history"]))
        status = "not_evaluable" if row["error"] else "observed_only" if row["in_time"] else "budget_exceeded"
        yield dict(school_id="cornell.edu", term="2019-fall", scenario_id=f"cluster_projection_{scope}_{k}",
                   run_id=study.SPEC["id"], evidence_type="public_simulation",
                   **projection.UNSCORED, coverage=info, status=status,
                   runtime_s=row.get("elapsed_ns")/1e9 if "elapsed_ns" in row else None,
                   blocker="historical_one_slot_projection_without_unmet_demand_or_teaching_permissions",
                   artifact_path="university/ithaca/cluster-results.json")


def by_key(data):
    return {(r["case"]["scope"],r["case"]["slots"]):r for r in data["results"]}


def usable(row):
    return row is not None and row["in_time"] and not row["error"]

def report(data):
    weights = weight_results.load()
    old = by_key(second.load())
    rows = by_key(data)
    bounds = {s:limits(data,weights,s) for s in study.SCOPES}
    joint, bracket = bounds["joint"], bounds["bracket"]
    doc = ["# Cornell · Can shared registrations fit into fewer slots?", "",
           f"**{joint[0]}–{joint[1]} equal slots** for both registration levels. "
           f"**{bracket[0]}–{bracket[1]}** for the undergraduate code, which includes "
           "pre-baccalaureate continuing education. These intervals combine impossibility "
           "certificates at the lower end with whole-graph assignments at the upper end.", "",
           "Every person and every registration in the relevant Fall 2019 records stays in the "
           "comparison. A class node gets just one label. A clear solution keeps every basket "
           "free of repeated labels. It does not reserve an instructor, place a course on real "
           "teaching dates or measure unserved demand. We leave N, K, hard violations and "
           "university-wide acceptance blank in the main ledger.", "",
           "[Historical data](../provenance/cornell_enrollment/) · [Preregistration](clusters.json) · "
           "[Method](CLUSTER-METHOD.md) · [Weights](WEIGHTS.md) · [Prior results](BOUNDS.md) · "
           "[All counters](cluster-results.json)", ""]
    say = doc.append

    def line(*values):
        say("| " + " | ".join("–" if v is None else str(v) for v in values) + " |")

    for scope, label in zip(study.SCOPES,("Both registration levels","Undergraduate code"),strict=True):
        lo, hi = bounds[scope]
        graph = data["graphs"][scope]
        ordered = [i[1] for i in rows if i[0]==scope]
        say("## "+label)
        say("")
        say(f"{graph['people']:,} people · {graph['registrations']:,} registrations · "
            f"{graph['classes']:,} nodes · {graph['edges']:,} conflicting pairs of classes")
        say("")
        say("The control is the better of two deterministic proposals at the same number of slots. "
            "Gains count people with a clash in the control who finish clear. Losses count people "
            "moving the other way. Earlier affected counts are from the separate second study. "
            "A dash indicates missing observations, including budgets that study did not test.")
        say("")
        line("Slots","Earlier affected","Control","Control affected","Gained","Lost","Final affected",
             "Shared pair occurrences","Edges left","Status")
        line("---:","---:","---",*(["---:"]*6),"---")
        for k in ordered:
            item = rows[scope,k]
            prior = old.get((scope,k))
            before = (prior["result"]["result"]["totals"]["affected"] if usable(prior)
                      and "result" in prior["result"] else None)
            if not usable(item):
                line(k,before,*([None]*7),item["error"] or "late")
                continue
            r = item["result"]
            end = r["final"]
            people = end["totals"]
            line(k,before,("saturation","degree")[r["selected"]],r["controls"][r["selected"]]["affected"],
                 people["gained"],people["lost"],people["affected"],people["weighted"],end["edges"],
                 "excluded by bound" if k<lo else r["status"])
        say("")
        if (scope,hi) in rows and usable(rows[scope,hi]):
            item = rows[scope,hi]["result"]
            if item["status"]=="clear":
                say(f"At {hi} slots, the final assignment has **{item['final']['totals']['clean']:,} "
                    "people without a clash**. The following table measures simultaneous registrations "
                    "and class counts separately. The peak floor follows from arithmetic and the "
                    "largest class. Only equality proves the best possible peak at that specific budget.")
                say("")
        line("Clear slots","Repaired peak","Final peak","Peak floor","Peak gap",
             "Squared gap","Most concurrent classes","Moves","Swaps")
        line(*(["---:"]*9))
        for k in ordered:
            item = rows[scope,k]
            if usable(item) and item["result"]["status"]=="clear":
                s = item["result"]
                t,floor = s["final"],s["arithmetic"]
                line(k,s["repaired"]["peak"],t["peak"],floor["peak"],t["peak"]-floor["peak"],
                     t["dispersion"]-floor["dispersion"],max(t["simultaneous"]),
                     s["balance"]["moves"],s["balance"]["swaps"])
        say("")
        for k in ordered:
            item = rows[scope,k]
            if not usable(item) or k!=hi-1:
                continue
            u = item["result"]["final"]
            say(f"### Who still has a clash at {k} slots?")
            say("")
            say("Counts use enrollment codes and recorded number of classes. They do not identify "
                "academic year, major or degree eligibility. A change of one in a small cell can "
                "move the percentage sharply. We give the counts directly.")
            say("")
            line("Enrollment code","Classes per person","People","Gained","Lost","Still or newly affected")
            line("---","---","---:","---:","---:","---:")
            for name,x in u["by_level_load"].items():
                level,band=name.split("/")
                line(level,band,x["people"],x["gained"],x["lost"],x["affected"])
            say("")
    say("## Compute and replay")
    say("")
    say("One attempt per row. Step counts include two controls, a full placement charge per "
        "generation and actual local moves, before separate balancing. The combined high-water "
        "mark adds the parent and worker peaks. All time and memory limits apply per row.")
    say("")
    line("Scope","Slots","Core","Generations","Steps","Stop","Seconds","Peak MiB","In time")
    line("---","---:","---:","---:","---:","---","---:","---:","---")
    for (scope,k),item in rows.items():
        t = item.get("result",{}).get("trace",{})
        line(scope,k,t.get("core"),len(t["history"]) if t else None,t.get("steps"),
             item["error"] or t["reason"],round(item["elapsed_ns"]/1e9,3) if "elapsed_ns" in item else None,
             round(item["peak_mib"],2) if "peak_mib" in item else None,"yes" if item["in_time"] else "no")
    say("")
    say("Use `python -m university.ithaca.cluster_results` offline. "
        "Use `python -m university.ithaca.cluster_study replay` with the original public source "
        "to rebuild both graphs, re-run the recorded cutoffs and check the fingerprints of "
        "the proposals, control choices and all outcomes. Every conflict-free row provides a "
        "separate complete assignment. No success is assembled from pieces of different runs.")
    say("")
    return "\n".join(doc)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--build",action="store_true")
    args=cli.parse_args()
    data=load()
    text=report(data)
    if args.build:
        DOCUMENT.write_text(text,encoding="utf8",newline="\n")
    ensure(text==DOCUMENT.read_text("utf8"),"Cluster report changed")
    weights=weight_results.load()
    print(study.SPEC["id"],*(limits(data,weights,s) for s in study.SCOPES),OBSERVED)
