"""Build the comparison from published receipts and an aggregate source replay."""
from __future__ import annotations

from itertools import combinations
import json
from math import comb

from .replay import ARCHIVE, CLUSTERS, INPUT, ROOT, check_record, digest, need

ORIGIN = ROOT / "ithaca"
SOURCES = {
    "evidence": "6a3bf271a023920068d37a7658d89b9583e6a9a4b87b1835567a8d1356bd0ed5",
    "refinement": "bdc7bc4f8147387a408ce64f7098d0c29627c2cd30e608abb81f69cb2fa7f0b7",
    "weight-results": "925b35575431cacdcdf4c265fa2c8ce5e3618253cfb3e840fb56003361c0bfdd",
    "cluster-results": CLUSTERS,
}
RECOUNT = "ef5b482739477b0053a3df8055a993f9439259cb9260a2cc164fcdadff1c3126"
SCOPES = ("joint", "bracket")
OFFICIAL = dict(N=None, K=None, pass_95=None, hard_violations=None, status="unverified")


def archive(name):
    obj = json.loads((ORIGIN / (name+".json")).read_text("utf8"))
    need(digest(obj) == SOURCES[name], "Unreviewed source " + name)
    protocol = obj["registration"]
    need(protocol["evidence_type"] == "public_simulation" and
         all(protocol.get(k) is None for k in ("N","K","hard_violations","pass_95")) and
         [r["case"] for r in obj["results"]] == protocol["cases"], "Invalid study scope")
    for row in obj["results"]:
        need(not row["error"] and row["in_time"] and digest(row["result"]) == row["receipt"] and
             all(row.get(k) is None for k in ("N","K","hard_violations","pass_95")),
             "Incomplete or rescored historical trial")
    return obj


def check_plan(final, graph):
    k, counts, classes = final["slots"], final["occupancy"], final["simultaneous"]
    t = final["totals"]
    need(len(counts) == len(classes) == k and sum(counts) == t["registrations"] == graph["registrations"]
         and sum(classes) == graph["classes"] and final["occupied"] == sum(n>0 for n in classes)
         and all(v>=n>=0 and bool(v)==bool(n) for v,n in zip(counts,classes,strict=True))
         and max(counts) == final["peak"] and sum(v*v for v in counts) == final["dispersion"]
         and t["people"] == t["affected"]+t["clean"] == graph["people"]
         and 0 <= t["affected"] <= t["weighted"] <= graph["weighted"]
         and (t["affected"]==0) == (final["edges"]==0) == (t["weighted"]==0)
         and 0 <= final["edges"] <= t["weighted"], "Lost registrations or invalid slot counts")
    return dict(slots=k, occupied=final["occupied"], peak=max(counts), affected=t["affected"],
                edges=final["edges"], pairs=t["weighted"], assignment=final["assignment_digest"])


def check_weight(case, result, previous):
    proof = result["proof"]
    w, b = proof["W"], proof["B"]
    need(w>0 and b>0 and proof["exact"] is True and proof["attained"] == b and
         all(proof[q]["exact"] is True and proof[q]["lower"] == proof[q]["upper"] == b
             for q in ("pricing","verifier")) and
         proof["ceiling"] == (w+b-1)//b and proof["prior"] == previous[0] and
         result["interval"] == [max(previous[0], proof["ceiling"]), previous[1]],
         "Incorrect integer lower bound")
    return dict(method=case["rule"], size=case["count"], W=w, B=b, bound=proof["ceiling"],
                master=result["master"]["stop"], positive=proof["positive"])


def check_merges(replay, graph):
    k, pairs = replay["slots"], replay["mergers"]
    if replay["affected"]:
        need(pairs is None, "A colliding assignment cannot be used for merger accounting")
        return
    need(len(pairs) == comb(k,2) and sum(p[0] for p in pairs) == graph["weighted"]
         and sum(p[1] for p in pairs) == graph["edges"], "Lost slot-pair incidences")
    loads, sections = replay["occupancy"], replay["simultaneous"]
    for (i,j), (shared, edges) in zip(combinations(range(k),2), pairs, strict=True):
        need(type(edges) is type(shared) is int and 0<=edges<=shared<=min(loads[i],loads[j]) and
             (shared==0)==(edges==0) and edges<=sections[i]*sections[j] and
             loads[i]+loads[j]-shared<=graph["people"], "Unreconciled slot overlap")


def latest(trial, replay, graph, witness):
    raw, case = trial["result"], trial["case"]
    k = case["slots"]
    end = raw["final"]
    info = check_plan(end,graph)
    need(k == replay["slots"] == info["slots"] and case["scope"] == replay["scope"]
         and raw["status"] == ("clear" if not info["affected"] else "unresolved")
         and raw["certificate"] == witness, "Incorrect assignment identity")
    check_record(replay, graph, raw)
    check_merges(replay, graph)
    control = raw["controls"][raw["selected"]]
    fields = ("affected","weighted","edges","peak","dispersion")
    need(tuple(control[key] for key in fields) ==
         min(tuple(r[key] for key in fields) for r in raw["controls"]), "Changed control choice")
    t = end["totals"]
    keys = ("people","gained","lost","affected","registrations")
    cells = {k: {j: row[j] for j in keys} for k,row in end["by_level_load"].items()}
    need(all(sum(v[k] for v in cells.values()) == t[k] for k in keys) and
         all(0<=row["lost"]<=row["affected"]<=row["people"]-row["gained"] for row in cells.values())
         and control["affected"]-t["gained"]+t["lost"] == t["affected"],
         "Different student changes")
    floor = (graph["registrations"]+k-1)//k
    need(raw["arithmetic"]["peak"] == floor <= info["peak"] and
         info["peak"] <= raw["repaired"]["peak"], "Wrong occupancy floor")
    return dict(**info, load=end["occupancy"], classes=end["simultaneous"], floor=floor,
                selected=("saturation","degree")[raw["selected"]], control=control["affected"],
                gained=t["gained"], lost=t["lost"], cells=cells, unbalanced=raw["repaired"]["peak"],
                merges=replay["mergers"], receipt=trial["receipt"])


def assemble(scope, first, second, weights, cluster, recount):
    def rows(study):
        for item in study["results"]:
            if item["case"]["scope"] == scope:
                yield item["case"], item["result"]

    graph = cluster["graphs"][scope]
    need(graph == first["graphs"][scope]["counts"] == second["graphs"][scope] ==
         weights["graphs"][scope] and sum(graph["levels"].values()) == graph["people"],
         "Historical populations differ")
    early, middle, cliques = [], [], []
    for case, out in rows(first):
        if case["role"] == "bound":
            cliques.append(out)
        else:
            early.append(dict(**check_plan(out, graph), method=case["method"], role=case["role"]))
    for case, out in rows(second):
        if case["slots"] is None:
            cliques.append(out["certificate"])
        else:
            result = out["result"]
            need(case["slots"] == result["slots"], "Mislabelled refinement row")
            middle.append(dict(**check_plan(result, graph), load=result["occupancy"],
                               classes=result["simultaneous"]))
    need(len(cliques) == 3 and len(early) == 34 and len(middle) == 13 and
         all(p["covered_edges"] == comb(p["size"],2) for p in cliques), "Incomplete earlier study")
    low = max(p["size"] for p in cliques[:2])
    high = min(p["occupied"] for p in early if p["affected"] == 0)
    bounds = [[low, high]]
    low = max(low,cliques[-1]["size"])
    high = min(high, min(p["occupied"] for p in middle if p["affected"] == 0))
    bounds.append([low,high])
    proofs = [check_weight(case, value, bounds[-1]) for case,value in rows(weights)]
    need(len(proofs)==8 and cliques[-1]["size"]==low, "Lower-bound coverage changed")
    low = max(low,max(r["bound"] for r in proofs))
    bounds.append([low,high])
    releases = [r for r in cluster["results"] if r["case"]["scope"] == scope]
    rechecks = [r for r in recount["records"] if r["scope"] == scope]
    plans = [latest(t,q,graph,cliques[-1]["digest"]) for t,q in zip(releases,rechecks,strict=True)]
    need(len(plans)==8 and all(r["slots"]==r["occupied"] for r in plans), "Incomplete repair search")
    high = min(high,min(p["occupied"] for p in plans if not p["affected"]))
    bounds.append([low,high])
    need(all(x<=y for x,y in bounds), "Contradictory evidence")
    return dict(graph=graph, bounds=bounds, first=early, refined=middle, weights=proofs, plans=plans,
                clique={k: cliques[-1][k] for k in ("size","covered_edges","digest")})


def build():
    first, second, weights, cluster = [archive(k) for k in SOURCES]
    recount = json.loads(ARCHIVE.read_text("utf8"))
    need(digest(recount) == RECOUNT and recount["input_sha256"] == first["registration"]["sha256"] ==
         weights["registration"]["sha256"] == cluster["registration"]["sha256"] == INPUT and
         recount["published_sha256"] == CLUSTERS and len(recount["records"]) == 16,
         "Unreviewed replay or changed registration source")
    need(second["registration"]["original"] == SOURCES["evidence"] and
         weights["registration"]["basis"] == cluster["registration"]["basis"] ==
         dict(first=SOURCES["evidence"], second=SOURCES["refinement"], scopes=list(SCOPES),
              intervals=[[24,31],[15,21]]), "Disconnected study history")
    return dict(evidence_type="public_simulation", formal=OFFICIAL.copy(), term="2019-fall",
                scopes={s:assemble(s,first,second,weights,cluster,recount) for s in SCOPES},
                source=INPUT, archives=SOURCES.copy(), replay=RECOUNT)
