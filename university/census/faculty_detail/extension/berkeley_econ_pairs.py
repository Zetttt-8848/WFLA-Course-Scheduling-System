"""Lecture/discussion co-registration bounds. No joint requests are inferred from counts."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict, deque
from itertools import combinations, product
import json
import re

from . import berkeley_econ_current as snapshot
from . import berkeley_econ_paths as routes
from .audit import read
from ..common import check, digest

FILE = "berkeley_econ_pairs.json"
POLICY = ("https://www.registrar.berkeley.edu/faculty-staff-resources/"
          "aacademic-classroom-scheduling/academic-scheduling-policies/")
GAPS = (None, 0, 10, 15)
MODELS = ("posted_and_enrolled", "fixed_discussion_counts", "posted_only")
THEORY = ("ECON 100A", "ECON 101A", "ECON 100B", "ECON 101B")
METRICS = ("ECON 140", "ECON 141")
SOURCE, SINK = "S", "T"


def _data():
    plan = routes.pathways()["transfer"]
    term = plan["sample_terms"][1]
    core = plan["cores"]
    check(tuple(code for k in term["one_core_of"] for code in core[k] if code.startswith("ECON ")) == THEORY
          and tuple(core[term["also_core"]]) == METRICS, "Advising sample")
    rows = {r["ccn"]: r for r in snapshot.class_rows() if r["course"] in THEORY+METRICS}
    facts = read(snapshot.FILE)["facts"]
    full = {c["class_number"]: c for f in facts.values() for c in [f["parent"], *(f["associated"] or [])]}
    check(len(rows) == 71 and {full[i]["mode"] for i in rows} == {"In-Person Instruction"}, "Six-course set")
    for code in THEORY+METRICS:
        sub = [r for r in rows.values() if r["course"] == code]
        lec, = [r for r in sub if r["component"] == "LEC"]
        check(all(r["parent"] == lec["ccn"] and len(r["meetings"]) == 1 and
                  r["room_ceiling_p61"] >= r["displayed"]["limit"] for r in sub), "Lecture or nominal room")
        check(all(m["days"] and m["end"] % 30 == 29 and m["start"] % 30 == 0 and
                  re.fullmatch(r".+ [A-Z]?\d+", m["room"]) for r in sub for m in r["meetings"]),
              "Unknown room suffix or weekly clock")
    return rows


def _contexts():
    for a, b in product(THEORY, METRICS):
        yield (a,), (b,)
    yield THEORY, METRICS


def _capacity(row, model):
    d = row["displayed"]
    if model == "fixed_discussion_counts":
        return d["enrolled"]
    if model == "posted_only" or row["component"] == "DIS":
        return d["limit"]
    return min(d["enrolled"], d["limit"])


def _compatible(rows, ccns, gap):
    if gap is None:
        return True
    for i, j in combinations(ccns, 2):
        m, n = (rows[c]["meetings"][0] for c in (i, j))
        if not set(m["days"]) & set(n["days"]):
            continue
        early, late = sorted([m, n], key=lambda x: x["start"])
        same = m["room"].rsplit(" ", 1)[0] == n["room"].rsplit(" ", 1)[0]
        if early["end"]+1+(0 if same else gap) > late["start"]+10:
            return False
    return True


def _graph(rows, left, right, gap, model):
    """Source -> theory lectures -> left sections -> right sections -> econometrics lectures -> sink."""
    edges = {}
    a, b = [], []
    for i, row in sorted(rows.items()):
        if row["course"] not in left+right:
            continue
        lecture = row["component"] == "LEC"
        if row["course"] in left:
            edge = (SOURCE, i) if lecture else (row["parent"], i)
            if not lecture:
                a.append(i)
        else:
            edge = (i, SINK) if lecture else (i, row["parent"])
            if not lecture:
                b.append(i)
        edges[edge] = _capacity(row, model)
    big = 1+sum(n for (i, j), n in edges.items() if i == SOURCE)
    compatible = []
    for u, v in product(a, b):
        if _compatible(rows, (rows[u]["parent"], u, rows[v]["parent"], v), gap):
            edges[u, v] = big
            compatible.append((u, v))
    return edges, compatible, len(a)*len(b)


def _flow(edges, compatible):
    residual = defaultdict(int, edges)
    adjacent = defaultdict(list)
    for u, v in edges:
        adjacent[u].append(v)
        adjacent[v].append(u)
    while True:
        parent = {SOURCE: None}
        queue = deque([SOURCE])
        while queue and SINK not in parent:
            i = queue.popleft()
            for j in adjacent[i]:
                if residual[i, j] and j not in parent:
                    parent[j] = i
                    queue.append(j)
        if SINK not in parent:
            break
        path, v = [], SINK
        while v != SOURCE:
            path.append((parent[v], v))
            v = parent[v]
        q = min(residual[e] for e in path)
        for u, v in path:
            residual[u, v] -= q
            residual[v, u] += q
    pairs = [[u, v, edges[u, v]-residual[u, v]] for u, v in compatible if residual[u, v] < edges[u, v]]
    return pairs, sorted(parent)


def _inputs():
    return {"school_id": "berkeley.edu", "term": "Fall 2026", "evidence_type": "public_simulation",
            "input_sha256": {k: digest(read(k)) for k in (snapshot.FILE, snapshot.CHECKS, routes.FILE)},
            "policy": POLICY, "minimum_possible_joint_enrollment_without_other_data": 0,
            "observed_joint_enrollment": None, "actual_student_paths": None}


def _scenario(rows, left, right, gap, model):
    edges, admissible, count = _graph(rows, left, right, gap, model)
    info = {"theory": list(left), "econometrics": list(right), "different_building_minutes": gap, "model": model,
            "candidate_pairs": count, "compatible_pairs": len(admissible)}
    return info, edges, admissible


def collect():
    rows = _data()
    cases = []
    for (left, right), gap, model in product(_contexts(), GAPS, MODELS):
        info, edges, admissible = _scenario(rows, left, right, gap, model)
        flows, cut = _flow(edges, admissible)
        cases.append({**info, "upper": sum(p[2] for p in flows), "flows": flows, "source_side": cut})
    return {**_inputs(), "cases": cases}

def _pair_valid(rows, ccns, gap):
    """Recheck by sorting a one-week attendance calendar, independent of pair generation."""
    if gap is None:
        return True
    weekly = defaultdict(list)
    for i in ccns:
        m, = rows[i]["meetings"]
        building = re.sub(r" [A-Z]?\d+$", "", m["room"])
        for day in m["days"]:
            weekly[day].append((m["start"]+10, ((m["end"]+29)//30)*30, building))
    for day in weekly.values():
        day.sort()
        for prev, nxt in zip(day, day[1:]):
            if nxt[0] < prev[1] or (prev[2] != nxt[2] and nxt[0]-prev[1] < gap):
                return False
    return True


def _certificate(rows, case, left, right, gap, model):
    info, edges, admissible = _scenario(rows, left, right, gap, model)
    upper, flows, source_side = (case[k] for k in ("upper", "flows", "source_side"))
    check(digest(case) == digest({**info, "upper": upper, "flows": flows, "source_side": source_side}),
          "Model metadata")
    check(type(upper) is int and upper >= 0 and isinstance(flows, list), "Model result")
    nodes = set(v for edge in edges for v in edge)
    side = set(source_side)
    check(isinstance(source_side, list) and source_side == sorted(side) and
          SOURCE in side and SINK not in side and side <= nodes, "Invalid cut")
    bound = sum(q for (i, j), q in edges.items() if i in side and j not in side)
    # Check every possible middle edge including those with no flow.
    a = [i for i in nodes if i in rows and rows[i]["course"] in left and rows[i]["component"] == "DIS"]
    b = [i for i in nodes if i in rows and rows[i]["course"] in right and rows[i]["component"] == "DIS"]
    allowed = {(i, j) for i, j in product(a, b)
               if _pair_valid(rows, [i, rows[i]["parent"], j, rows[j]["parent"]], gap)}
    check(allowed == set(admissible) and all(j in side or i not in side for i, j in allowed),
          "Compatibility or cut crosses an unbounded edge")
    used, distinct = Counter(), set()
    for i, j, n in flows:
        check(type(n) is int and n > 0 and (i, j) in allowed and (i, j) not in distinct, "Invalid pair")
        distinct.add((i, j))
        for key in [i, rows[i]["parent"], j, rows[j]["parent"]]:
            used[key] += n
    for i, n in used.items():
        r = rows[i]
        if model != "fixed_discussion_counts":
            check(n <= r["displayed"]["limit"], "Exceeded posted capacity "+i)
        if model == "fixed_discussion_counts" or (model == "posted_and_enrolled" and r["component"] == "LEC"):
            check(n <= r["displayed"]["enrolled"], "Exceeded registration count "+i)
    check(sum(x[2] for x in flows) == upper == bound, "Flow does not match upper cut")


def validate(d):
    check(digest({k: v for k, v in d.items() if k != "cases"}) == digest(_inputs()), "Model inputs")
    rows = _data()
    grid = list(product(_contexts(), GAPS, MODELS))
    check(len(d["cases"]) == len(grid), "Coverage")
    report = {"term": d["term"], "certificate_count": len(grid), "core_registration_instances": 1892,
              "theory_lecture_enrolled": sum(r["displayed"]["enrolled"] for r in rows.values()
                                             if r["course"] in THEORY and r["component"] == "LEC"),
              "metrics_lecture_enrolled": sum(r["displayed"]["enrolled"] for r in rows.values()
                                              if r["course"] in METRICS and r["component"] == "LEC")}
    check(report["theory_lecture_enrolled"] + report["metrics_lecture_enrolled"] ==
          report["core_registration_instances"], "Scope denominator")
    for ((left, right), gap, model), case in zip(grid, d["cases"], strict=True):
        _certificate(rows, case, left, right, gap, model)
        if left == THEORY:
            report[model + ("_untimed" if gap is None else "_gap_"+str(gap))] = case["upper"]
    return [report]


def cases():
    data = read(FILE)
    validate(data)
    return data["cases"]


def _conditional(rows, demand):
    """Fixed per-course-pair requests. Sum of individual maxima and joint maximum are both relaxations."""
    domain = set(product(THEORY, METRICS))
    check(isinstance(demand, dict) and set(demand) <= domain and all(type(x) is int and x >= 0 for x in demand.values()),
          "Expected {(theory, econometrics): nonnegative count}")
    individual = {(r["theory"][0], r["econometrics"][0]): r["upper"] for r in rows if len(r["theory"]) == 1}
    shared, = [r["upper"] for r in rows if len(r["theory"]) > 1]
    check(set(individual) == domain, "Pair coverage")
    bound = min(shared, sum(min(n, individual[p]) for p, n in demand.items()))
    return {"requests": sum(demand.values()), "pair_upper": bound, "pair_deficit_lower": sum(demand.values())-bound}


def conditional_upper(demand, *, gap, model="posted_and_enrolled"):
    check((gap is None or type(gap) is int) and gap in GAPS and model in MODELS, "Gap or model")
    rows = [r for r in cases() if r["different_building_minutes"] == gap and r["model"] == model]
    return _conditional(rows, demand)


def progress_rows():
    summary = validate(read(FILE))[0]
    yield {"school_id": "berkeley.edu", "term": summary.pop("term"),
           "scenario_id": "berkeley_econ_core_overlap_bounds", "run_id": "theory-econometrics-v1",
           "evidence_type": "public_simulation", "status": "reference_only", "coverage": summary,
           "blocker": "no_observed_pairs_choose_one_of_each_core_weekly_times_and_hypothetical_travel",
           "artifact_path": "university/census/faculty_detail/extension/" + FILE}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "replay"))
    args = parser.parse_args()
    d = read(FILE)
    result = validate(d)[0]
    if args.mode == "replay":
        check(digest(collect()) == digest(d), "Changed bounds or witness")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
