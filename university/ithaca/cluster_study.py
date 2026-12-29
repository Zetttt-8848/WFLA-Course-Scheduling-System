"""Search the registered historical slot palettes without changing enrollment baskets."""
from __future__ import annotations

from heapq import heapify, heappop, heappush
import json
from math import isfinite
import os
import shutil
import subprocess
import sys
from time import monotonic, monotonic_ns

from . import balance, coloring, dense, projection
from .audit import audit, ensure, proof
from .resolve import snapshot
from .study import HERE, read, SCOPES

SPEC = read(HERE/"clusters.json")
ARCHIVE = HERE/"cluster-results.json"
FILES = ("clusters.json", "cluster.js", "cluster_study.py")
SECONDS = 180
SEED = 260904
STEPS = 1_500_000
GENERATIONS = 160
METRICS = ("affected", "weighted", "edges", "peak", "dispersion")


def cases():
    for scope, slots in zip(SCOPES, (range(24,32), (*range(15,22),24)), strict=True):
        for k in slots:
            yield dict(scope=scope, slots=k)


def vector(r):
    return [r[k] for k in METRICS]

def saturation(g, k):
    """Use the smallest available slot. If all are blocked, minimize affected pairs."""
    queue = [(0,-len(g.adjacent[v]),v) for v in range(g.nodes)]
    heapify(queue)
    when = [-1]*g.nodes
    seen = [0]*g.nodes
    occupancy = [0]*k
    while queue:
        priority, _, v = heappop(queue)
        if when[v] >= 0 or -priority != seen[v].bit_count():
            continue
        t = coloring.first_available(seen[v])
        if t >= k:
            counts = [0]*k
            for i in g.audience[v]:
                for w in g.baskets[i]:
                    if when[w] >= 0:
                        counts[when[w]] += 1
            t = min(range(k),key=lambda c:(counts[c],occupancy[c],c))
        when[v] = t
        occupancy[t] += g.sizes[v]
        bit = 1 << t
        for w in g.adjacent[v]:
            if when[w] < 0 and not seen[w] & bit:
                seen[w] |= bit
                heappush(queue,(-seen[w].bit_count(),-len(g.adjacent[w]),w))
    ensure(min(when) >= 0, "Uncolored saturation control")
    return tuple(when)


def run_child(data, timeout):
    """Only two local pipes. Discard diagnostic output, including on worker failure."""
    engine = shutil.which("node")
    ensure(engine, "Install Node.js to run the historical projection")
    env = {k:v for k,v in os.environ.items() if k.upper() in {"SYSTEMROOT","WINDIR","PATH"}}
    payload = json.dumps(data,separators=(",",":"),allow_nan=False).encode("ascii")
    try:
        child = subprocess.run([engine,"--max-old-space-size=448",str(HERE/"cluster.js")],
                               input=payload,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                               timeout=timeout,env=env,
                               creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
    except subprocess.TimeoutExpired:
        raise TimeoutError("Worker limit") from None
    ensure(child.returncode == 0, "Unusable local worker result")
    try:
        raw = json.loads(child.stdout)
    except (ValueError,UnicodeError):
        raise ValueError("Missing worker payload") from None
    ensure(isinstance(raw,dict) and set(raw) == {"assignment","trace","worker_mib"}, "Worker schema")
    return raw


def quota(n):
    # Charge even reused seeds and reinsertion. Leave at least 24 balance sweeps.
    reserve = min(180_000,24*(n+2))
    ensure(2*n+reserve <= STEPS, "Graph outside registered palette sizes")
    return STEPS-reserve


def execute(g,ref,basis,case, *, start=None,record=None):
    def seconds_left(seconds):
        return None if start is None or record is not None else seconds-(monotonic_ns()-start)/1e9

    k = case["slots"]
    ensure(2<=k<=31,"Unsupported number of slots")
    claim = proof(ref,basis,[k])
    slots = [saturation(g,k),coloring.greedy(g,k)]
    checks = [audit(ref,r,k,proofs=(claim,)) for r in slots]
    controls = [snapshot(pair[0]) for pair in checks]
    picked = min(range(2),key=lambda i:vector(controls[i]))
    _, hits = checks[picked]
    core, removed = dense.core(g,k)
    available = seconds_left(156)
    args = dict(n=g.nodes,k=k,baskets=g.baskets,order=removed,first=slots[0],second=slots[1],
                rngSeed=SEED,stepLimit=quota(g.nodes),generationLimit=GENERATIONS,
                wallMilliseconds=1e12 if available is None else max(0,int(available*1000)),
                replay=None if record is None else record["trace"]["history"])
    left = seconds_left(168)
    worker = run_child(args, None if left is None else max(.001,left))
    initial = tuple(worker["assignment"])
    repaired, new_hits = audit(ref,initial,k,prior=hits,proofs=(claim,))
    t = worker["trace"]
    ensure(t["picked"]==picked and t["controls"]==list(map(vector,controls))
           and t["score"]==vector(snapshot(repaired)) and t["core"]==len(core)
           and t["peeled"]==len(removed) and t["edges"]==len(ref.weight)
           and t["pair_incidences"]==sum(ref.weight.values())
           and t["core_edges"]==induced(g,core), "Local graph or paired outcomes disagree")
    ensure(0 <= t["steps"] <= quota(g.nodes), "Overspent local steps")
    final, improvement = repaired, None
    if not repaired["edges"]:
        extra = (STEPS-t["steps"])//(g.nodes+2)
        sweeps = min(512,extra)
        left = seconds_left(174)
        deadline = None if left is None else monotonic()+left
        timed = record is not None and record["balance"]["stop"]=="wall"
        if timed:
            sweeps = record["balance"]["sweeps"]
        adjusted, improvement = balance.balance(g,initial,k,max_steps=sweeps,deadline=deadline)
        if timed:
            ensure(improvement["stop"]=="steps" and improvement["sweeps"]==sweeps, "Balance replay mismatch")
            improvement["stop"]="wall"
        final, final_hits = audit(ref,adjusted,k,prior=hits,proofs=(claim,))
        ensure(not any(final_hits) and final_hits == new_hits, "Balance created a collision")
    return dict(controls=controls,selected=picked,trace=t,worker_mib=worker["worker_mib"],
                prior_clique=claim["size"],certificate=claim["digest"],
                arithmetic=balance.floors(sum(ref.sizes),max(ref.sizes),k),
                repaired=snapshot(repaired),balance=improvement,final=final,
                status="unresolved" if final["edges"] else "clear")


def induced(g,vertices):
    kept = frozenset(vertices)
    return sum(1 for v in kept for u in g.adjacent[v] if u<v and u in kept)


def _digest(value):
    return isinstance(value,str) and len(value)==64 and not set(value)-set("0123456789abcdef")


def verify_trace(t, control, initial, n, k):
    ensure(type(t["steps"]) is int and t["step_limit"]==quota(n) and 2*n<=t["steps"]<=t["step_limit"]
           and t["generation_limit"]==GENERATIONS and len(t["history"])<=GENERATIONS
           and 0<=t["core"]<=n and t["peeled"]==n-t["core"]
           and 0<=t["core_edges"]<=t["edges"]<=t["pair_incidences"], "Worker accounting")
    ensure(t["controls"]==list(map(vector,control)) and t["picked"]==initial and
           initial==min(range(2),key=lambda j:t["controls"][j]),"Incorrect initial control")
    cost = 2*n
    best, position = t["controls"][initial], -1
    length = len(t["history"])
    for i, row in enumerate(t["history"]):
        v = row["score"]
        ensure(len(v)==5 and all(type(x) is int and x>=0 for x in v)
               and v[0]<=v[1] and v[2]<=v[1] and (v[0]==0)==(v[1]==0)==(v[2]==0)
               and v[2]<=t["core_edges"] and v[1]<=t["pair_incidences"]
               and row["mode"]==[0,2,0,1,0,2,0][i%7] and best[0]>0
               and (row["method"]==("saturation","degree")[i] if i<2 else
                    row["method"] in ("partition","seeded_saturation","seeded_degree")),
               "Invalid generation")
        allocated = min(t["step_limit"]-cost-n,24000 if i<6 else 95000 if i%7==0 else 35500)
        ensure(0<=row["improved"]<=row["moves"]<=allocated and 0<=row["override"]<=row["moves"]
               and (not row["wall"] or i+1==length)
               and (row["moves"]==allocated or row["wall"] or not v[0]), "Truncated walk")
        cost += n+row["moves"]
        if v<best:
            best, position = v,i
    ensure(t["steps"]==cost and t["score"]==best and t["source"]==position,
           "An inferior checkpoint replaced a better one")
    ensure(t["reason"] in ("clear","steps","generations","wall") and
           (t["reason"]=="clear")== (best[0]==0) and
           (t["reason"]!="steps" or cost+n>t["step_limit"]) and
           (t["reason"]!="generations" or length==GENERATIONS) and
           (not any(h["wall"] for h in t["history"]) or t["reason"]=="wall"), "Inconsistent stop")


def check(result,case):
    r,t = result["final"],result["trace"]
    k = case["slots"]
    n = sum(r["simultaneous"])
    picked = result["selected"]
    controls = result["controls"]
    ensure(type(result["worker_mib"]) in (int,float) and isfinite(result["worker_mib"])
           and result["worker_mib"]>0 and k==r["slots"]==len(r["occupancy"])==len(r["simultaneous"])
           and r["occupied"]==sum(x>0 for x in r["simultaneous"])
           and all(type(a) is int and type(b) is int and a>=b>=0 and (a>0)==(b>0)
                   for a,b in zip(r["occupancy"],r["simultaneous"],strict=True))
           and r["peak"]==max(r["occupancy"]) and r["dispersion"]==sum(x*x for x in r["occupancy"])
           and len(controls)==2 and _digest(result["certificate"]) and r["compared"],
           "Incomplete occupancy")
    verify_trace(t, controls, picked, n, k)
    start = controls[picked]
    end = snapshot(r)
    raw = result["repaired"]
    ensure(all(_digest(x["assignment_digest"]) for x in [*controls,end,raw]) and
           vector(end)<=vector(raw)==t["score"]<=vector(start)
           and raw["peak"]>=r["peak"]>=result["arithmetic"]["peak"]
           and raw["dispersion"]>=r["dispersion"]>=result["arithmetic"]["dispersion"],
           "Bad retention or load claim")
    totals = r["totals"]
    ensure(totals["registrations"]==sum(r["occupancy"]) and
           totals["affected"]==start["affected"]-totals["gained"]+totals["lost"] and
           totals["gained"]<=start["affected"] and totals["lost"]<=totals["affected"]
           and (end["edges"]==0)==(totals["affected"]==0)==(totals["weighted"]==0),
           "Paired burdens do not reconcile")
    levels = list(r["by_level"])
    bands = ("1-3","4-5","6-7","8+")
    require_cells = {l+"/"+b for l in levels for b in bands}
    ensure(set(r["by_load"])==set(bands) and set(r["by_level_load"])==require_cells,"Missing cells")
    metrics = ("people","registrations","affected","clean","weighted","gained","lost")
    for group in [r["by_level"],r["by_load"],r["by_level_load"]]:
        for m in metrics:
            ensure(sum(rec[m] for rec in group.values())==totals[m],"Population margin")
        for rec in group.values():
            ensure(rec["clean"]+rec["affected"]==rec["people"] and
                   0<=rec["gained"]<=rec["clean"] and 0<=rec["lost"]<=rec["affected"]<=rec["weighted"],
                   "Impossible paired change")
    for l in levels:
        for m in metrics:
            ensure(r["by_level"][l][m]==sum(r["by_level_load"][l+"/"+b][m] for b in bands),
                   "Mismatched level totals")
    for b in bands:
        for m in metrics:
            ensure(r["by_load"][b][m]==sum(r["by_level_load"][l+"/"+b][m] for l in levels),
                   "Mismatched load totals")
    balance_row = result["balance"]
    if end["edges"]:
        ensure(result["status"]=="unresolved" and raw==end and balance_row is None,"False success")
    else:
        ensure(result["status"]=="clear" and k>=result["prior_clique"] and balance_row
               and balance_row["stop"] in ("steps","balanced","stalled","wall")
               and 0<=balance_row["sweeps"]<=512 and 0<=balance_row["swaps"]<=balance_row["sweeps"]
               and 0<=balance_row["moves"]<=n*balance_row["sweeps"]
               and t["steps"]+(n+2)*balance_row["sweeps"]<=STEPS,"Bad balancing charge")


def summary(result):
    v = result["final"]
    return dict(status=result["status"], affected=v["totals"]["affected"], residual=v["edges"],
                steps=result["trace"]["steps"], generations=len(result["trace"]["history"]))


if __name__=="__main__":
    projection.main(sys.modules[__name__])
