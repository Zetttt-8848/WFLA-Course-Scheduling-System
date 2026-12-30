"""Regenerate the local Cornell casebook without external requests."""
from __future__ import annotations

import argparse
from base64 import b64encode
from hashlib import sha256
from itertools import combinations
import json
import re

from .data import ROOT, build, need
from .replay import HERE

PUBLIC = ROOT.parent / "showcase" / "cornell"
PROJECT = "https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System"
BRANCH = "codex/top40-undergrad-scheduling"
BLOB = PROJECT + "/blob/" + BRANCH
DOWNLOAD = PROJECT + "/raw/refs/heads/" + BRANCH + "/showcase/cornell/index.html"
EMBED = re.compile(r'<script id="study" type="application/json">([^<]+)</script>')


def encoded(value):
    return b64encode(value).decode("ascii")


def render(data):
    raw = json.dumps(data, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    for ch in "<>&":
        raw = raw.replace(ch, "\\u%04x" % ord(ch))
    script = (HERE / "view.js").read_text("utf8").strip()
    style = (HERE / "study.css").read_text("utf8").strip()
    logo = (ROOT / "web" / "static" / "mark.svg").read_text("utf8").strip()
    need("</script" not in script.lower() and "</style" not in style.lower(), "Unsafe resource")
    values = dict(DATA=raw, JS=script, CSS=style, SHA=encoded(sha256(script.encode("utf8")).digest()),
                  REPO=PROJECT + "/tree/" + BRANCH + "/showcase/cornell",
                  LOGO="data:image/svg+xml;base64," + encoded(logo.encode("utf8")),
                  I=BLOB + "/university/ithaca", REPLAY=BLOB + "/university/showcase/cornell/replay.py",
                  DATAREF=BLOB + "/university/provenance/cornell_enrollment/README.md")
    template = (HERE / "page.html").read_text("utf8")
    need(set(re.findall(r"@@(\w+)@@",template)) == set(values), "Template drift")
    page = re.sub(r"@@(\w+)@@", lambda m: values[m[1]], template)
    need(EMBED.findall(page)==[raw] and "@@" not in page, "Invalid aggregate embedding")
    return page


def merge_row(plan):
    trials = [dict(shared=v, edges=e, a=i+1, b=j+1, total=plan["load"][i]+plan["load"][j])
              for (i,j),(v,e) in zip(combinations(range(plan["slots"]),2),plan["merges"],strict=True)]
    return dict(slots=plan["slots"], count=len(trials),
                fewest=min(trials,key=lambda z:z["shared"]), most=max(trials,key=lambda z:z["shared"]),
                edges=min(trials,key=lambda z:z["edges"]))


def article(data):
    joint, code = data["scopes"].values()
    jplans = [merge_row(p) for p in joint["plans"] if p["merges"]]
    uplans = [merge_row(p) for p in code["plans"] if p["merges"]]
    allplans = jplans+uplans
    j, u = jplans[0], uplans[0]
    a, b = j["fewest"], j["edges"]
    near = next(p for p in joint["plans"] if p["slots"]==27)
    near_u = next(p for p in code["plans"] if p["slots"]==19)
    need(min(z["fewest"]["shared"] for z in allplans)>0 and
         near["affected"]==near_u["affected"]==2 and a["shared"]<b["shared"],
         "Changed conclusions in the merge experiment")
    table = "\n".join(
        f'| {"Both levels" if r in jplans else "Undergraduate code"} | {r["slots"]} | {r["count"]} | '
        f'{r["fewest"]["a"]} + {r["fewest"]["b"]} | {r["fewest"]["shared"]:,} | {r["most"]["shared"]:,} |'
        for r in allplans)
    methods = ("Initial search","Refinement","Integer weights","Cluster repair")
    intervals = "\n".join(f'| {method} | {x[0]}–{x[1]} | {y[0]}–{y[1]} |'
                          for method,x,y in zip(methods,joint["bounds"],code["bounds"],strict=True))
    p = next(p for p in joint["plans"] if p["slots"]==28)
    old = next(p for p in joint["refined"] if p["slots"]==31)
    new = next(p for p in joint["plans"] if p["slots"]==31)
    proof = next(w for w in code["weights"] if w["method"]=="anchored" and w["size"]==144)
    return f"""# One fewer slot?

**Cornell · Fall 2019 registrations · Simulated equal-length slots**

A 28-slot plan separates every recorded class combination. The least disruptive way to merge two whole slots still double-books **{a['shared']:,} people**. An independent search that moves individual classes leaves just **{near['affected']}** with clashes at 27 slots. Whether everyone could fit in 27 remains open.

[Download the interactive HTML]({DOWNLOAD}) · [Earlier comparison of pairs and people](../ithaca.md) · [Inspect the source replay](../../university/showcase/cornell/)

Open the downloaded file in a browser. Try any of the {sum(t['count'] for t in allplans):,} mergers, set a hypothetical seat limit or test the checks with a deliberately damaged copy. Every comparison works offline.

![Combining two slots in the joint 28-slot schedule. The chart shows how many people a second slot shares with the first.](merge.png)

## What if no other class can move?

Pick slots {a['a']} and {a['b']}. Together they carry {a['total']:,} registrations. Exactly {a['shared']:,} people appear in both, leaving {a['total']-a['shared']:,} distinct people in the proposed slot. No registration disappears. Minimizing the number of conflicting class pairs instead picks slots {b['a']} and {b['b']}. That reduces the pair count from {a['edges']} to {b['edges']} while raising the number of people affected to {b['shared']}.

Each anonymous course basket forms a **hyperedge** linking all classes a person took. Each starting plan gives those classes distinct slots. A person with a class in each selected slot therefore contributes exactly one new collision when the slots merge. The source replay checks the count by intersecting registrant sets and independently by counting class pairs inside each basket.

| Population | Starting slots | Every possible pair | Least disruptive pair | Fewest affected | Most affected |
| --- | ---: | ---: | --- | ---: | ---: |
{table}

This follow-up calculation covers all seven clear assignments from the [cluster repair study](../../university/ithaca/CLUSTERS.md). None allows a clash-free direct merger. This statement holds when every other assignment stays fixed. In the undergraduate-code group, even the best direct merger at 20 slots affects {u['fewest']['shared']:,} people. Reassigning individual classes at 19 slots leaves {near_u['affected']} affected.

## How the evidence changed

| Cumulative evidence | Both levels | Undergraduate code |
| --- | ---: | ---: |
{intervals}

![Earlier bounds remain visible beside newer whole-assignment results and the two-person counterexample at 27 slots.](versions.png)

**Lower bounds** exclude smaller budgets. The joint graph contains a 24-class clique with all 276 pairs linked by at least one shared registrant. For the undergraduate code, integer weights on {proof['size']} classes total {proof['W']:,}. The verified maximum weight per slot is {proof['B']:,}. Fifteen slots fall short by {proof['W']-15*proof['B']:,} units. These weights are dimensionless.

**Upper bounds** require one complete clash-free schedule. A failed search cannot erase an earlier clear plan. An early undergraduate-code schedule used 21 slots. The separate refinement attempt at 21 slots left 294 people with clashes. The newer study achieved 20.

At 27 slots the joint repair control affected {near['control']} people. The repair cleared {near['gained']} of them and newly affected {near['lost']} others. Both remaining clashes are in code 1 among people registered for at least eight classes. The two people affected at 19 slots in the undergraduate subset appear in the six-to-seven class group. Registration counts cannot identify individual workload, academic year or course difficulty.

## What about seats?

At 28 slots, the joint plan’s busiest slot falls from {p['unbalanced']:,} to {p['peak']:,} registrations after balancing. The rounded average is {p['floor']:,}. Capping each slot at that average leaves {sum(max(0,v-p['floor']) for v in p['load']):,} excess registrations across {sum(v>p['floor'] for v in p['load'])} slots. Those counts describe this assignment. A different assignment might distribute the load more evenly.

![A hypothetical per-slot limit equal to the rounded average leaves two overloaded slots in the joint plan.](loads.png)

At 31 slots the earlier plan reaches the arithmetic floor of {old['peak']:,}. The newer 31-slot plan peaks at {new['peak']:,}. Both are clash-free. There is no evidence here that actual rooms can hold those classes.

**Campus-wide acceptance remains unverified.** Both levels include 22,051 people and 118,314 registrations. The undergraduate code covers 14,811 people and 83,024 registrations, including pre-baccalaureate continuing education. These are historical registrations. Unmet demand, eligibility, teaching permissions, real meeting lengths, travel and reservable seats remain unknown.

[Public-source review](../../university/provenance/cornell_enrollment/) · [Initial study](../../university/ithaca/RESULTS.md) · [Earlier bounds](../../university/ithaca/BOUNDS.md) · [Integer checks](../../university/ithaca/WEIGHTS.md) · [Latest trials](../../university/ithaca/CLUSTERS.md) · [Aggregate replay](../../university/showcase/cornell/replay.json)
"""


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true", help="Compare regenerated text with the tracked release")
    check = cli.parse_args().check
    data = build()
    for filename, body in (("index.html",render(data)),("README.md",article(data))):
        file = PUBLIC / filename
        if check:
            need(file.read_text("utf8")==body, "Outdated "+filename)
        else:
            PUBLIC.mkdir(parents=True,exist_ok=True)
            file.write_text(body,encoding="utf8",newline="\n")
    print("Verified" if check else "Built", "Cornell comparison from four releases and one source replay.")


if __name__=="__main__":
    main()
