"""The conditional results table is driven by the paired, independently checked schedules."""
from __future__ import annotations

from collections import Counter
from statistics import median

from ..campus.schema import check
from .authority import POLICIES
from .experiment import VIEWS


def display(*values):
    return "| " + " | ".join("—" if v is None else str(v) for v in values) + " |"


def rate(a,b):
    return f"{a}/{b}" if b else "n/a"


def compact(v):
    return "—" if v.get("K") is None else str(v["K"])


def ratio(v):
    return "—" if not v else f'{v["K"]}/{v["N"]}'


def impact(v):
    return "—" if v is None else "+"+str(len(v["gained"]))+" / −"+str(len(v["lost"]))


def render(summary,archive):
    rows=summary["rows"]
    first=[r for r in rows if r["required"] and not r["policy"]["late_pair"]]
    optional=[r for r in rows if r["policy"]["late_pair"]]
    check(len(rows)==112 and len(first)==84 and len(optional)==24,"Changed analysis set")
    dims={key:[r for r in first if (r["policy"]["rooms"],r["policy"]["start"])==key]
          for key in POLICIES}
    focus=dims["west","separated"]
    counts=Counter(v["solver"] for r in rows for v in r["visits"].values())
    secs=sorted(r["elapsed_ns"]/1e9 for r in rows)
    m=max(r["peak_mib"] for r in rows)
    base=[r["visits"]["capped"]["control"] for r in focus]
    check(len(base)==21 and sum(bool(b.get("service")) for b in base)==7,"Reference changed")
    out=["# When a different start prevents a disruption", "",
         "**Synthetic development study.** In the previous timetable, all 100 students had to move "
         "from lecture to lab on Monday. A 15-minute gap left little room for delay. Moving the "
         "labs to Tuesday before publication preserved all 100 schedules in each of the three "
         "travel shocks. It also doubled the number of teaching days for every active student and "
         "instructor over the two modeled weeks.", "",
         "在 21 个必测事故中，旧权限和原表有 7 个满足合成服务条件。事前分开讲座和实验，"
         "再允许使用原有备用教室的三个周一时段，增加到 12 个。"
         "同时要求各分组和新增学生也达标时，由 5 个增加到 10 个。"
         "新增时段需要明确许可。所有记录均为合成，真实全校验收字段留空。", "",
         "[Prespecified study](../relief/windows.json) · [Model and assumptions](README.md) · "
         "[Original results](../relief/FINDINGS.md) · [Timing and assignments](dispatch.json) · "
         "[Paired comparisons](effects.json) · [Edit certificates](hall.py)", "",
         "## The same 21 required incidents", "",
         "Each row keeps 100 existing students, any stated entrants, 20 original sections, "
         "11 teachers, 22 rooms, all contact minutes, the same seat caps and first-week histories "
         "appropriate to its own calendar. Home allows two extra patterns per original room. West "
         "also permits three Monday patterns in the existing spare rooms. Neither permission is an "
         "observed right at a university. The two spare rooms serve different purposes.", "",
         "Service requires an audited schedule by the deadline with at least 95% complete overall, "
         "at least 95% recovery where applicable, no lost intact student and no excess changes. "
         "The final column adds all audited subgroups plus the new arrivals as a group. Each row "
         "counts incidents independently. No combination of policies counts as one result.", "",
         display("Rights","Opening","Under edit limit","No legal plan","Service","Also every group"),
         display("---","---","---:","---:","---:","---:"),
         display("Original","Monday",16,5,7,5)]
    for (a,b),group in dims.items():
        v=[r["visits"]["capped"] for r in group]
        n=sum("K" in z for z in v)
        out.append(display(a.title(),b.title(),n,len(v)-n,sum(bool(z.get("service")) for z in v),
                           sum(bool(z.get("group_service")) for z in v)))
    out += ["","The split opening moves all 10 labs and leaves the 10 lectures unchanged before "
            "publication and touches all 100 students. Its incident edit count is relative to "
            "that different opening. It cannot be substituted for a repair after students have "
            "already attended. An empty result means there is no admissible schedule under the "
            "edit cap. A valid plan serving nobody has a numeric zero.", "",
            "### Complete student counts under the edit ceiling", "",
            "H and W denote Home and West permissions, respectively. M keeps the Monday opening. "
            "T opens laboratories on Tuesday. The last columns describe W/T, with gains and losses "
            "relative to the original capped control, restricted to paired valid schedules. "
            "Recovery uses that calendar’s own directly affected group. The final line is extreme.", "",
            display("Incident","N","Original","H/M","H/T","W/M","W/T","Recovered","New served",
                    "Changes / cap","Gained / lost","Missed groups"),
            display("---",*(["---:"]*11))]
    for i in range(22):
        subset=[rows[28*j+i] for j in range(4)]
        r=subset[-1]
        check(len({z["control"] for z in subset})==1,"Wrong pairing")
        x=[s["visits"]["capped"] for s in subset]
        p=x[-1]
        ok="K" in p
        out.append(display(r["policy"]["unit"],r["N"],compact(p["control"]),*map(compact,x),
                           rate(p["recovered"],r["affected"]) if ok else None,
                           rate(p["new_K"],r["new_N"]) if ok else None,
                           rate(p["edited"],r["cap"]) if ok else None, impact(p["paired"]),
                           p.get("missed_groups")))
    out += ["","Unchanged total coverage can hide different people. At medium instructor absence, "
            "10 students regain a complete package and another 10 lose one in the W/T comparison. "
            "In the medium arrival case, 100 of 105 finish and all five new students remain without "
            "the required course. In the severe building incident, 50 of 50 recover under W/T, "
            "compared with 30 of 50 previously. A delay alone leaves nobody directly affected under W/T. "
            "Where no one was injured the recovery fraction is undefined.", "",
            "## What happened to the work day?", "",
            "Opening comparisons cover both teaching weeks. One hour at the assumed intensity of "
            "four contributes 240 load units. Schoolwork outside class, grading, preparation and "
            "personal preferences were unavailable. No credit is taken for removing anyone. "
            "The additional instructor has no initial teaching in either opening.", "",
            display("Role","Metric","P95 Monday","P95 split","Higher","Lower","Median change"),
            display("---","---","---:","---:","---:","---:","---:")]
    opening=archive["initial"]["west/separated"]["welfare"]
    for who in ("student","instructor"):
        for k in ("peak","adjacent_high","longest_run","days","travel_minutes","class_minutes"):
            d=opening[who]["matched"][k]
            out.append(display(who,k,d["before"]["p95"],d["after"]["p95"],d["higher"],d["lower"],
                               d["difference"]["median"]))
    out += ["","The campus-day tradeoff is material for anyone who prefers fewer trips. "
            "Travel minutes here measure the required walk between classes on the same date. "
            "Travel from home is unobserved. After a shock, the comparison uses the remaining week "
            "on both sides and separately records continuing students, continuing teachers and the "
            "full teacher roster, including the reserve.", "",
            "## After removing only the edit ceiling", "",
            "These are diagnostics. Each W/T entry is compared with its corresponding original "
            "unrestricted schedule. The no-repair, local and global columns show earlier attempts "
            "from the initial study, with their individual timing and edit flags available in the "
            "export. Gains and losses below count all identities, including new entrants.", "",
            display("Event","None","Local","Global","Original","W/T","Gained / lost",
                    "Old affected now served","W/T recovered","Minimum edits","Cap"),
            display("---",*(["---:"]*10))]
    for r in focus:
        v=r["visits"]["unrestricted"]
        p=v["paired"]
        out.append(display(r["policy"]["unit"],*(compact(r["historical"][key])
                           for key in ("none","local","global")),compact(v["control"]),v["K"],
                           impact(p),rate(len(p["previous_affected_but_now_served"]),r["control_affected"]),
                           rate(v["recovered"],r["affected"]),v["edited"],r["cap"]))
    out += ["","### Why the medium compound incident needs an extra change", "",
            "In the two West policies the initial relaxation permits 80 students to finish. "
            "Both the published and split calendars realize this number. The direct count of "
            "forced edits gives 13 and 11, respectively. Neither count can suffice.", "",
            "1. Cancellations exclude two cohorts of ten. To retain 80 incumbents every one of the "
            "eight remaining cohorts must keep its full package. Those cohorts include the "
            "obligatory laboratories L4, L5, L6 and L7. Their usual rooms are closed.",
            "2. The provisional floor already charges one change to each of those laboratories. "
            "At this floor its lecture must stay at 09:00–10:00 Monday. In the single spare lab, "
            "09:00 overlaps and 10:00 leaves no time for the required 30-minute walk.",
            "3. The four laboratories have only Monday at 11:00 and Tuesday or Wednesday at "
            "09:00. Three room-times for four groups force at least one more lecture change. "
            "The verified schedules use exactly 14 and 12 changes. The same proof applies to the "
            "two variants with late-offering rights. All four exceed the original cap of eight.", "",
            "The table retains the original four loose bounds. The additional argument was developed "
            "after observing the gaps. It changes the certificate only. It does not improve a measured "
            "deadline or meeting assignment.", "",
            "## A separate late-start offer", "",
            "The same new students are registered before each comparison. A separate linked pair "
            "can require 240 additional teaching minutes, four room meetings and two extra openings "
            "within existing limits. Even an authorized offer can fail to open.", "",
            display("Rights","Opening","Incident","New N","Capped K","Unrestricted K","New served",
                    "Extra minutes","Minimum edits","Cap"),
            display("---","---","---",*(["---:"]*7))]
    for r in optional:
        p=r["policy"]
        a,b=[r["visits"][key] for key in VIEWS]
        out.append(display(p["rooms"],p["start"],p["unit"],r["new_N"],compact(a),b["K"],
                           b["new_K"],b["additional_duty_minutes"],b["edited"],r["cap"]))
    out += ["", "All three demand-only cases take the new students when the extra pair is "
            "authorized. Every compound case fails the edit ceiling. Even outside that ceiling the "
            "incumbent-first objective leaves the arrivals unserved. The reserve teacher can take at "
            "most three distinct duties. Replacing both classes for an absent colleague and teaching "
            "both new components would require at least four.", "",
            "## Timing and audit", "",
            f'The four openings were prepared and checked in {archive["preparation_ns"]/1e9:.3f} seconds. '
            f'All {sum(r["in_time"] for r in rows)} of {len(rows)} trials returned their two views '
            f'within 20 seconds. Median {median(secs):.3f} seconds, maximum {max(secs):.3f}. '
            f'The process high-water mark was {m:.2f} MiB against a 768 MiB ceiling. A single worker '
            "ran on a shared Windows host. Receipt creation includes both solves, independent checks "
            "and serialization. Subsequent replay time is separate.", "",
            f'CP-SAT returned {counts["OPTIMAL"]} optimal, {counts["FEASIBLE"]} feasible and '
            f'{counts["INFEASIBLE"]} infeasible statuses. The independent upper bounds certify total '
            "coverage and the first three priorities for all 196 valid plans. Combining the direct "
            "and room-time bounds also certifies their minimum edit counts at these priorities. "
            "This does not certify every lower-priority preference. The 28 empty capped cases require "
            "more changes than allowed even before optimizing service.", "",
            "A separate replay checked each recorded candidate and reran both optimizations with "
            "matching decisions, scores, bounds and statuses. Runs near the time limit may vary "
            "across machines. Use the assignment replay to check the evidence independently of "
            "search repeatability.", "",
            "~~~sh","python -m university.windows.publication",
            "python -m university.windows.publication --replay --out output/window-reconstruction",
            "python -m university.windows.experiment replay --solve-again",
            "python -m pytest -q university/windows","~~~","",
            "The expanded comparison contains all 112 cases in registration order. Each includes "
            "the synthetic exposure lists, old controls, paired wins and losses when both plans "
            "exist, every subgroup and reason, daily profiles and whole-roster and paired means, "
            "medians, P90, P95 and extremes. No actual individual record is used.", ""]
    return "\n".join(out)
