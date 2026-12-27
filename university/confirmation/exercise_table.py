"""English report for the exact synthetic trial, derived from independently verified records."""
from __future__ import annotations

from .registration import ACTIONS, REPAIRS, UNITS
from ..campus.schema import check


def portion(k, n):
    return "—" if not n else f"{k}/{n}"


def table(bundle, report):
    trial, study = bundle["trial"], bundle["study"]
    check(report["pass_95"] is None and report["evidence_type"] == "synthetic", "Exercise only")
    rows = {(x["scenario_id"], x["arm"]):x for x in report["arms"]}
    choices = report["choices"]
    periods = [choices[k] for k in report["required"]]
    fails = sum(not x["threshold_met"] for x in periods)
    excess = sum(x.get("within_change_limit") is False for x in periods)
    d = choices["demand_surge.medium"]
    j = report["comparisons"]["published/balanced"]
    paired = report["comparisons"]["coverage/balanced"]
    lines = [
        "# A timetable can meet the overall target and miss every new student", "",
        "**Fictional campus · 100 students at the start · no university acceptance results**", "",
        f"Consider the medium demand increase. All {d['incumbent_K']} existing students kept "
        f"a complete schedule. None of the {d['new_N']} newcomers received one. "
        f"The total was **{d['K']}/{d['N']}**, above 95%. "
        f"{d['groups_below']} overlapping groups remained below target. "
        "The original students and the new arrivals are counted separately below.", "",
        "## What was fixed before the run", "",
        "Ten cohorts each need a linked lecture and lab. The original term uses one instructor "
        "per cohort. All share one reserve instructor, one spare hall and one spare lab. The "
        "published schedule was selected before the trial as the starting point. Within each "
        "incident, compare no action, a local repair and a global repair of that same starting point. "
        "Only the preselected global repair is used for the detailed results. Each incident starts "
        "anew and locks teaching before September 14.", "",
        f"The {len(periods)} required conditions comprise a normal week and seven incidents at three "
        f"levels each. Of those, **{fails} fell below the overall count** and **{excess} exceeded "
        "the change allowance**. These categories can overlap. An additional extreme case closes "
        "every teaching site. The 95% thresholds apply separately to all students and to students "
        "whose prior assignments became invalid. No loss among the previously unaffected is "
        "permitted. Empty recovery and newcomer groups are shown with a dash.", "",
        "## One attempt per strategy", "",
        "Compare the three actions on the same demand. The remaining columns describe global "
        "repair. New and Recovered give complete assignments within the new and affected cohorts "
        "respectively. Lost counts previously unaffected students who lost full service. "
        "Edits count changed sections, with ∗ for a breach of the registered allowance. "
        "Groups counts overlapping groups below 95%. Delivery includes reconstruction and checking.", "",
        "| Incident | No action | Local | Global | New | Recovered | Lost | Edits | Groups | Seconds |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    def label(s):
        return s.replace("_"," ").replace(".", " · ").capitalize()
    check(d["new_K"] == 0 and d["incumbent_K"] == d["incumbent_N"] and
          all(r["within_memory"] and r["within_budget"] and r["hard_violations"] == 0
              for r in report["arms"]), "Frozen example changed")
    for unit in UNITS[1:]:
        a = choices[unit]
        check(a["arm"] == study["remedy"] == "global", "Changed repair nomination")
        edits = str(a["changed_sections"]) + ("" if a["within_change_limit"] else "∗")
        methods = [rows[unit,m] for m in REPAIRS]
        line = [label(unit), *(portion(x["K"],x["N"]) for x in methods),
                portion(a["new_K"],a["new_N"]), portion(a["recovered"],a["affected"]),
                str(a["newly_unserved"]), edits, str(a["groups_below"]), f"{a['runtime_s']:.3f}"]
        lines.append("| " + " | ".join(line) + " |")
    lines += ["", "## Where the losses fall", "",
              "Each row gives one group with the lowest rate under the global action. "
              "A major and a major-by-year cell can include the same people. "
              "The full file includes every group, all reasons, the affected identifiers, individual "
              "changes and teacher impacts for all three methods.", "",
              "| Incident | Group dimension | Group | Complete | Previously unaffected students changed | Previously unaffected instructors changed |",
              "|---|---|---|---:|---:|---:|"]
    for unit in UNITS[1:]:
        a = choices[unit]
        w = a["worst"]
        def total(k):
            v = a["previously_unaffected_" + k + "_changed"]
            return len(v) if isinstance(v,list) else v
        lines.append("| " + " | ".join([label(unit),w["axis"].replace("_"," "),
                         " / ".join(w["labels"]), portion(w["K"],w["N"]),
                         str(total("students")), str(total("instructors"))]) + " |")
    lines += ["", "## Who experienced a lighter peak day?", "",
              "One intensity unit per classroom minute contributes one unit to a day's load. "
              "Course intensity in this exercise is synthetic. No survey or homework data were "
              "used. The student and instructor columns show the 95th percentile of each person's "
              "highest daily load. All five normal methods use the same demand and resources.", "",
              "| Normal policy | Complete | Student P95 | Instructor P95 | Open sections | Teachers | Seconds |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for method in ACTIONS:
        a = rows["normal",method]
        lines.append("| " + " | ".join([method, portion(a["K"],a["N"]),
            *(str(a[k]) for k in ("student_load_p95","instructor_load_p95","open_count","teachers_used")),
            f"{a['runtime_s']:.3f}"]) + " |")
    lines += ["", f"The balanced proposal reduced peak load for "
              f"{j['student']['paired']['peak']['improved']} of {j['student']['common']} students "
              f"and {j['instructor']['paired']['peak']['improved']} of {j['instructor']['common']} "
              "instructors active under both that proposal and the published plan. Neither P95 fell. "
              f"Compared with the coverage-only proposal, {paired['instructor']['paired']['peak']['worse']} "
              "instructor had a higher peak. The primary comfort criterion was not met.", "",
              "Every count below uses only people active in both schedules. The first and last "
              "numbers in each cell count people with a lower or higher peak respectively. "
              "The middle number counts people whose peak stayed the same.", "",
              "| Comparison | Students ↓ / same / ↑ | Instructors ↓ / same / ↑ |",
              "|---|---:|---:|"]
    for ref, pair in report["comparisons"].items():
        def triple(role):
            change = pair[role]["paired"]["peak"]
            same = pair[role]["common"] - change["lower"] - change["higher"]
            return f"{change['lower']} / {same} / {change['higher']}"
        lines.append(f"| {ref.replace('/', ' → ')} | {triple('student')} | {triple('instructor')} |")
    lines += ["", "## Reproduce the evidence", "",
              f"All {len(trial['actions'])} delivered plans were independently audited with zero hard "
              "violations. Each action had one solver worker, a 20-second delivery budget and a "
              f"768 MiB cap. Maximum delivery was {max(r['runtime_s'] for r in rows.values()):.3f} s. "
              f"Maximum observed memory was {max(r['memory_mib'] for r in rows.values()):.1f} MiB. "
              "An unrelated offline replay was running on the same computer. Results describe "
              "this single attempt. No timing inference is made for other computers.", "",
              "The download includes the exact simulated inputs, the original ordered actions, the "
              "public verification keys for the fictional exercise and its full report. Two "
              "test roles in one process emulate the checks. No university signed the exercise.", "",
              "```sh", "python -m university.confirmation.publication --expand output/exercise-copy",
              "python -m university.confirmation check-demo output/exercise-copy", "```", "",
              "Use a new directory for extraction. The first command also works without "
              "`--expand` to verify the trial in place. The second command reads the expanded data "
              "and checks every action against the original input and the recorded report.", "",
              "[Archive](exercise.json) · [Protocol](protocol.json) · "
              f"[Execution revision](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/commit/{study['machine']['commit']}) · "
              "[Independent study requirements](README.md)", ""]
    return "\n".join(lines)
