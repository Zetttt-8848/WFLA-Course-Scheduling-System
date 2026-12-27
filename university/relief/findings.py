"""Tables for the sealed follow-up. Every row can be located in the original delivery."""
from __future__ import annotations
from collections import defaultdict
from .experiment import BRANCHES
from ..campus.schema import check


def split(rows):
    by_incident = defaultdict(list)
    for row in rows:
        by_incident[row["arm"]["unit"]].append(row)
    for group in by_incident.values():
        expected = [("original", 0)]
        if group[0]["new_N"]:
            expected += [("lecture", 10), ("laboratory", 10)] + [("pair", q) for q in range(1, 11)]
        check(expected == [(r["arm"]["treatment"], r["arm"]["capacity"]) for r in group],
              "Unexpected incident grid")
    return by_incident


def ratio(n, total):
    return f"{n}/{total}" if total else "n/a"


def cell(branch):
    if branch["status"] == "not_applicable":
        return "n/a"
    if branch["status"] == "certified_empty":
        return "empty"
    return branch.get("K", "open")


def minimum(group, test, *, cap):
    """Return the least authorized offer. Conditional alternatives cannot silently replace a primary."""
    denom = dict(recovery="affected", overall="N", newcomers="new_N")[test]
    if not group[0][denom]:
        return "n/a"
    branch = "capped" if cap else "unrestricted"
    for row in group:
        b = row["branches"][branch]
        if b.get(test) is True and row["in_time"]:
            if not b["added"]:
                return "0"
            return f'{b["added"]} × {row["arm"]["capacity"]}'
    if all(r["branches"][branch]["status"] == "certified_empty" for r in group):
        return "empty"
    if all(r["branches"][branch]["status"] in ("certified_empty", "matched") for r in group):
        return "unmet"
    return "open"


def render(rows):
    all_groups = split(rows)
    original = [g[0] for g in all_groups.values()]
    required = [g for g in original if g["required"]]
    extra = [g for g in all_groups.values() if g[0]["new_N"]]
    def main(r):
        return r["branches"]["unrestricted"]
    def old(r, key="global"):
        return r["previous"][key]
    def name(r):
        return r["arm"]["unit"]
    def injury(r, branch):
        return ratio(branch["recovered"], r["affected"])
    def cost(b):
        return f'{b["added"]} / {b["additional_duty_minutes"]} / {b["extra_room_meetings"]}'

    whole = [g for g in required if main(g)["service"]]
    all_groups_above = sum(main(r)["missed_groups"] == 0 for r in whole)
    too_many = sum(not main(r)["within_edits"] for r in required)
    delivered = [r for r in rows if r["in_time"]]
    check(len(delivered) == len(rows) and all("K" in main(r) for r in rows),
          "Table is specific to this fully delivered release")
    certs = [b for r in rows for b in r["branches"].values() if "K" in b]
    check(all(b["score_matched"] and b["absolute_K_exact"] and not b["hard_violations"] for b in certs)
          and all(main(r)["K"] == old(r)["K"] and main(r)["edited"] == old(r)["changed_sections"]
                  for r in original), "Reference findings changed")
    changed = [main(r) for r in original if main(r)["lost_again"] or main(r)["newly_saved"]]
    lines = []
    def note(*values):
        lines.extend(values)
        lines.append("")
    def line(*values):
        lines.append("| " + " | ".join(str(x) for x in values) + " |")
    def head(*labels):
        line(*labels)
        line("---", *(["---:"] * (len(labels) - 1)))

    note("# Which students can still finish after a disruption?",
         "",
         "**Synthetic experiment · 100 incumbents · 10 linked lecture–lab cohorts.** "
         "Each runtime covers an entire treatment, including all conditional views. "
         "No row is an observed university service rate.",
         "",
         f"**{len(whole)} of {len(required)} required events** kept at least 95% complete, "
         "restored at least 95% of the injured group where present, kept all previously intact people, "
         f"and met the original change and time limits. Only **{all_groups_above}** also cleared "
         "every reported subgroup. In two demand surges everyone who arrived late missed out.",
         "",
         f"原始 {len(required)} 个必测事件中，综合服务条件有 {len(whole)} 个达标，"
         f"所有分组也达标的有 {all_groups_above} 个。{too_many} 个事件维持硬约束所需的最低变动已超过上限。"
         "原先全局重排的完整人数和变更班次数均未提高。新结果给出了固定条件下的上界，并核实哪些人会受到不同影响。"
         "所有测试均为合成数据，校级真实结果仍未知。")
    note("[Design and assumptions](README.md) · [Registration](../confirmation/frontier.json) · "
         "[Previous trial](../confirmation/EXERCISE.md) · [Raw deliveries](evidence.json) · "
         "[Paired outcomes](analysis.json)")
    note("## Original incidents",
         "",
         "The first three methods are the frozen controls. K is the number of complete schedules. "
         "The next solution prioritizes intact incumbents, then recovery and overall completion. "
         "The independent upper bound on total K was attained in every row. The edit floor includes "
         "withdrawals required even when a student can no longer complete. "
         "An empty capped set has no hard-valid plan, even with zero students served. "
         "The last row is a separate stress test.")
    head("Incident", "N", "No repair", "Local", "Global", "K / ceiling", "Recovered",
         "Added people served", "Edits / limit", "K under limit", "Groups below 95%", "Service")
    for r in original:
        a = main(r)
        line(name(r), r["N"], *(old(r,k)["K"] for k in ("none","local","global")),
             f'{a["K"]} of {a["bound"]["total"]}',
             injury(r,a), ratio(a["new_K"],a["new_N"]), ratio(a["edited"],r["cap"]),
             cell(r["branches"]["capped"]), a["missed_groups"], "yes" if a["service"] else "no")
    note("", "Both the count and upper bound are zero at total closure. Actual demand remains 100. "
         "n/a indicates an empty comparison group. Groups overlap across campus, discipline, major, year, "
         "major by year and the directly injured cohort. The newcomer test is tracked independently.")
    note("## Why the original shortfalls persist", "",
         "- **Faculty absence** costs two substitute duties per linked cohort. The one reserve can cover three duties. Two or three absences leave at least one or two cohorts incomplete.",
         "- **Rooms and buildings** have two spare hall and two spare laboratory windows. The largest lab closure needs a third lab window. The largest building closure exceeds the specific spare-room limits.",
         "- **Cancellation** prevents a required linked component from continuing. Its recorded first week cannot be transferred to a different class.",
         "- **Travel delays** require at least one change in each of ten pairs, including the instructor's own transfer. Four spare opportunities can protect at most four cohorts. An all-sites closure leaves no eligible meeting.",
         "- **New arrivals** cannot earn retroactive credit. A single late component leaves a required component missing. See the separate curriculum change below.")
    note("## Minimum authorized additions within the registered catalog", "",
         "Entries show the number of extra sections × seats **in each component**, beginning with no change. "
         "A pair with five seats per section can serve five people. Zero means the original meets that one measure. "
         "The priority rule stays fixed. Unmet means no registered offer reached that measure under the rule. "
         "Empty means the limit prevents even a hard-valid repair. Completion, recovery and newcomers are separate 95% tests.")
    head("Incident","Entrants","Overall","Recovery","Newcomers","Capped overall","Capped recovery","Capped newcomers")
    for g in extra:
        line(name(g[0]),g[0]["new_N"],
             *(minimum(g,t,cap=cap) for cap in (False,True) for t in ("overall","recovery","newcomers")))
    note("", "仅需求增长时，重度的 110 人至少需要 105 人获配才能达到整体门槛。新增一对各 5 席的班次即可，"
         "但保障这 10 名新生的 95% 仍需每班 10 席。单独新增讲授班或实验班均无法解决联选要求。"
         "复合事件中，原有变更上限已不足，新增班次不能解除这一矛盾。")
    note("### Who gives up a place if late registration is required?", "",
         "Both views below authorize ten seats in each late section and ignore the edit ceiling for diagnosis. "
         "The second additionally requires all newcomers to finish. The reserve needs four one-hour meetings, "
         "including two of the four spare opportunities. In the compound cases this reduces injured incumbents "
         "restored from 40 to 20. It also uses two more section edits. All 100 incumbent requests remain.")
    head("Incident","K first","K if required","Recovered first","Recovered if required","New first","New if required",
         "Edits first","Edits if required","Added sections / duty min / room meetings if required")
    for g in extra:
        r = g[-1]
        a, b = main(r), r["branches"]["require_entrants"]
        line(name(r),a["K"],b["K"],injury(r,a),injury(r,b),a["new_K"],b["new_K"],a["edited"],b["edited"],cost(b))
    note("")
    note("## Distribution and change of beneficiaries", "",
         f"The previous global solution and the new one serve the same counts. In {len(changed)} original events, "
         f"{sum(a['newly_saved'] for a in changed)} injured person–event pairs gained a full schedule and "
         f"{sum(a['lost_again'] for a in changed)} lost one relative to that solution. "
         "These are exchanges within the injured cohort. No intact student newly lost a complete schedule. "
         "A deterministic tie break has distributional consequences.",
         "",
         "Peak is the day's sum of class minutes times synthetic intensity. Student pairs include only incumbents "
         "complete both before the shock and after repair. All 11 instructors stay, including the reserve, "
         "those absent and those without any remaining work. A drop due to lost teaching is not a welfare gain. "
         "The distributions below show changes within pairs, relative to the same remaining days of the uninjured timetable. "
         "Full files also give active and all-population peaks, student and staff dates, group counts, preferred time, "
         "gaps, travel and reasons for every incomplete assignment.")
    for role in ("student","instructor"):
        note("### " + ("Students" if role == "student" else "Instructors"))
        head("Incident","Pairs","All P95","Active P95","Mean Δ","Median Δ","P90 Δ","P95 Δ","Max Δ",
             "Lower","Higher","Longer run","More class time","More adjacent highs")
        for r in original:
            m = main(r)[role]
            delta = m["matched_peak"]["difference"]
            def fmt(x):
                return "—" if x is None else f"{x:.2f}".rstrip("0").rstrip(".")
            line(name(r),m["paired"],fmt(m["p95"]),fmt(m["active_p95"]),
                 *(fmt(delta[k]) for k in ("mean","median","p90","p95","max")),
                 *(m[k] for k in ("lower","higher","longer_run","workload_increased","adjacent_higher")))
        note("")
    note("Across the original events, 390 of 1,600 matched student–event pairs have a lower daily peak. "
         "No matched student's daily peak rose. Fifteen of 242 instructor–event pairs have a higher peak. "
         "The additional late pairs also concentrate the reserve instructor's teaching. "
         "Counting every offered cap as independent evidence of benefit would be misleading.",
         "",
         "原时段中，学生确有受益，但代课教师承担了额外集中负荷。全关停时，零课时会使全体峰值为零，"
         "共同获配学生为空，不能把这一结果解释为体验改善。")
    note("### People, groups and costs", "",
         "Exchanges compare the new solution to the earlier global method. Spillover counts previously unaffected "
         "students and instructors whose timetable changed relative to the published normal. "
         "The displayed major is the first among the lowest ratios, then the largest group, then by label. "
         "Several groups can tie. Each required request needs a full linked pair.")
    head("Incident","Gained / lost","Student / teacher spillover","Lowest major","Lowest year",
         "Lowest major × year","Required served","First choices","Alternatives","Open / candidates","Teachers")
    for r in original:
        a = main(r)
        def worst(k):
            q = a["group_counts"][k]["worst"]
            return "/".join(q["labels"]) + " " + ratio(q["K"],q["N"])
        line(name(r),f'{a["newly_saved"]} / {a["lost_again"]}',f'{a["spillover"]} / {a["staff_spillover"]}',
             *(worst(k) for k in ("major","year","major_year")), ratio(a["required_met"],a["required"]),
             a["first_choices"],a["approved_alternatives"],ratio(a["open_count"],a["candidate_sections"]),
             a["teachers_used"])
    note("")
    note("## Every delivery", "",
         f"All {len(rows)} treatments were recorded once. The largest time was "
         f"{max(r['elapsed_ns'] for r in rows)/1e9:.4f} s and the process peak was "
         f"{max(r['peak_mib'] for r in rows):.2f} MiB. "
         f"{len(certs)} nonempty views matched their bound and independent audit. "
         "The views share the treatment clock and can share an identical solution. "
         "Unrestricted means only the section edit ceiling is set aside. "
         "Conditional views require serving as many new people as the authorized pair can seat. "
         "All denominators and historical attendance requirements remain fixed. "
         "File numbers correspond to the expansion commands below.")
    head("File","Event / offer / seats","K / N","Restored","Entrants","Edits / cap",
         "Extra sections / min / meetings","Capped K","Conditional K","Both K","Seconds","Peak MiB")
    for i,r in enumerate(rows):
        b = main(r)
        line(f"{i:03}",r["name"],ratio(b["K"],r["N"]),injury(r,b),ratio(b["new_K"],r["new_N"]),
             ratio(b["edited"],r["cap"]),cost(b),*(cell(r["branches"][k]) for k in BRANCHES[1:]),
             f'{r["elapsed_ns"]/1e9:.4f}',f'{r["peak_mib"]:.2f}')
    note("")
    note("## Independent reconstruction", "",
         "The delivery contains every plan and its edit frontier. The analysis binds a second reconstruction "
         "to the archived input and each plan digest. Use a fresh folder to inspect each anonymous synthetic "
         "assignment, pre-event timetable for rollback, incident, remaining teaching history, paired distribution "
         "and group. The recorded times are observations. The commands below never replace a timing.",
         "",
         "~~~sh",
         "python -m university.relief.experiment verify --recalculate",
         "python -m university.relief.experiment expand --out output/relief/inputs",
         "python -m university.relief.ledger --details output/relief/effects",
         "python -m pytest -q university/relief",
         "~~~", "",
         "[Bound calculation](ceiling.py) · [Optimization](planner.py) · [Reconstruction](reconstruction.py) · "
         "[Integrity checks](ledger.py)")
    return "\n".join(lines).rstrip() + "\n"
