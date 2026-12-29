"""Build the single-file explorer and GitHub-readable guide from the same checked results."""
from __future__ import annotations

import argparse
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import re

from .data import build, need, verify

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PUBLIC = ROOT / "showcase" / "rights"
PROJECT = "https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System"
BRANCH = "codex/top40-undergrad-scheduling"
DOWNLOAD = PROJECT + "/raw/refs/heads/" + BRANCH + "/showcase/rights/index.html"
EMBED = re.compile(r'<script type="application/json" id="data">([^<]+)</script>')


def encode(value):
    return b64encode(value).decode("ascii")


def hashed(text):
    return "'sha256-" + encode(sha256(text.encode("utf8")).digest()) + "'"


def read_text(path):
    return path.read_text("utf8").strip()


def render(data):
    verify(data)
    plain = json.dumps(data, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    safe = plain.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    safe = safe.replace("\u2028", r"\u2028").replace("\u2029", r"\u2029")
    common = read_text(ROOT/"university"/"ithaca"/"gallery"/"paper.css")
    style = common + "\n" + read_text(HERE/"study.css")
    script = read_text(HERE/"view.js")
    mark = read_text(ROOT/"university"/"web"/"static"/"mark.svg")
    need("</script" not in script.lower() and "</style" not in style.lower(), "Unexpected inline HTML")
    policy = ("default-src 'none'; base-uri 'none'; connect-src 'none'; form-action 'none'; "
              "img-src data:; style-src 'unsafe-inline'; script-src " + hashed(safe) + " " + hashed("\n"+script+"\n"))
    tokens = dict(CSP=policy, URL=PROJECT+"/blob/"+BRANCH, MARK="data:image/svg+xml;base64,"+encode(mark.encode()),
                  JS=script, CSS=style, DATA=safe)
    template = read_text(HERE/"page.html")
    expr = r"@@([A-Z]+)@@"
    need(set(re.findall(expr, template)) == tokens.keys(), "Changed template markers")
    return re.sub(expr, lambda m: tokens[m.group(1)], template) + "\n"


def embedded(text):
    raw, = EMBED.findall(text)
    data = json.loads(raw)
    verify(data)
    return data


def article(data):
    case = data["schools"][data["default"]]
    s = case["summary"]
    group, = [g for g in case["groups"] if [g["axis"], *g["labels"]] == data["focus"]]
    plans = case["plans"]
    ref, alt = plans["blind"], plans[group["total"]["plan"]]
    n, k = s["N"], s["old_verified_K"]
    name = group["labels"][0]
    gained, lost = alt["gained"][0], alt["lost"][0]
    fixed = case["fixed"]
    only = plans[fixed["P"]["request_units"]["plan"]]
    swap = plans[fixed["Q"]["credits"]["plan"]]
    need(k == alt["count"][0] == s["raw"] and lost == gained and lost > 0 and
         ref["student"]["peak"]["p95"] == only["student"]["peak"]["p95"] and
         alt["instructor"]["peak"]["p95"] < ref["instructor"]["peak"]["p95"]
         and not s["others_can_gain"], "Revise the opening example")
    for key in ("P+", "Q+"):
        need(all(v["maximum"] == ref["totals"][field] for field,v in fixed[key].items()),
             "Revise the workload explanation")
    scenarios = [
        ("Reference", ref),
        (f"Prioritize {name}", alt),
        ("Add only · maximize requests", only),
        ("Allow swaps · maximize credits", swap),
        ("Protect workloads · maximize requests", plans[fixed["P+"]["request_units"]["plan"]]),
    ]
    table = "\n".join(
        f'| {label} | {p["count"][0]} | {p["lost"][0]} | {p["totals"]["request_units"]} | '
        f'{p["totals"]["credits"]:,} | {p["student"]["trends"]["peak"]["higher"]} |'
        for label,p in scenarios)
    profiles = list(data["schools"].values())
    return f"""# Who keeps a full schedule?

**{k} full schedules in both plans. {gained+lost} students change sides.** One simulated major, {name}, goes from {group["K"]} complete schedules to {group["total"]["maximum"]} out of {group["N"]}. Every student who gains a full schedule is matched by another who loses one.

[Download the one-file explorer]({DOWNLOAD}) · [Check the schedules and bounds](../../university/coordination/CONDITIONAL-GROUPS.md) · [Reproduce this page](../../university/coordination/rights_ui/)

Open the downloaded HTML in any recent browser. It works offline. The story and figures below are visible directly on GitHub.

![Comparison of two simulated schedules on the Illinois calendar. The total stays at {k}. {lost} students lose a full schedule and {gained} gain one.](comparison.png)

## Why can’t everyone get a place?

The Illinois calendar example has **{n} simulated students**. Each needs a core lecture. The original menu can fit at most {s["raw"]} such places, and the reference reaches that ceiling. A 95% target would take **{s["target"]}** complete schedules. The remaining {case["statuses"]["partial"]} students have partial schedules and stay in the denominator.

The alternative above is a thought experiment before publication. It reduces the full count in {alt["lower"]} overlapping groups. When every other group must keep its original count, no single group can improve. No experiment authorizes taking away an issued course.

## What if nobody gives up a course?

| Alternative plan | Full | Lost full | Requests met | Credits | Students with a higher peak |
| --- | ---: | ---: | ---: | ---: | ---: |
{table}

All changes are measured against the reference. Each row describes one checked plan. The final column counts individual increases in daily peak load, measured as contact minutes weighted by simulated intensity.

**Add courses only.** Keeping every assigned item lets {only["people"]["partial_changed"]} students take an extra course. None completes their package. The 95th percentile of student peaks stays at {only["student"]["peak"]["p95"]}, even as {only["student"]["trends"]["peak"]["higher"]} students take on a higher peak.

**Allow swaps before publication.** The credit-maximizing alternative replaces {swap["people"]["lost_mandatory"]} mandatory items. It preserves the mandatory count per person. {swap["student"]["trends"]["gap_minutes"]["higher"]} students now have more time in gaps between classes.

**Protect individual workloads.** Preserving meeting counts, contact time and the other personal limits leaves no increase on any of the five academic totals with this timetable fixed.

![Daily peak changes for students and instructors under the one-major alternative. The instructor P95 falls but {alt["instructor"]["trends"]["peak"]["higher"]} instructors see a higher peak.](workload.png)

The one-major alternative lowers instructor P95 from {ref["instructor"]["peak"]["p95"]} to {alt["instructor"]["peak"]["p95"]}. Yet {alt["instructor"]["trends"]["peak"]["higher"]} instructors see their personal peak rise. Preparation, grading and homework times are unknown.

## Explore another calendar

Choose a calendar, try any of the six earlier methods and compare it to the same reference solver. For a specific group, try preserving either the total, every full schedule or all other group counts. Each maximum belongs to its own timetable. Overlapping groups and separate maxima cannot be added.

These are **synthetic experiments** on {len(profiles)} Fall 2026 calendar profiles. The explorer covers {sum(p["summary"]["nominal"] for p in profiles):,} group labels and {sum(len(p["fixed"])*len(data["criteria"]) for p in profiles):,} separate fixed-timetable objectives. Real university-wide results remain **unverified**. Calendar profiles do not establish student requests, teaching availability, room rights, eligibility or actual workload.

本页全部为合成实验。Illinois 案例的两个方案都让 {k}/{n} 名学生完整获配，其中 {lost} 人失去完整课表，另有 {gained} 人得到。目标需要 {s["target"]} 人。真实全校验收仍缺完整需求与资源记录。

[Calendar comparisons](../../university/coordination/CALENDAR-ROUTING.md) · [Capacity diagnosis](../../university/coordination/CALENDAR-DIAGNOSIS.md) · [Acceptance protocol](../../university/campus/PROTOCOL.md) · [Other case studies](../README.md)
"""


def files(data):
    return {"index.html": render(data), "README.md": article(data)}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    cli.add_argument("--out", type=Path, default=PUBLIC)
    args=cli.parse_args()
    data=build()
    if not args.check:
        args.out.mkdir(parents=True, exist_ok=True)
    for name, content in files(data).items():
        path=args.out/name
        if not args.check:
            path.write_text(content, encoding="utf8", newline="\n")
        need(content == path.read_text("utf8"), "Rebuild "+name)
        print(name, len(content.encode()), sha256(content.encode()).hexdigest())
    need(embedded((args.out/"index.html").read_text("utf8")) == data, "Stale page data")


if __name__ == "__main__":
    main()
