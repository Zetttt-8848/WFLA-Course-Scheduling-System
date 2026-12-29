"""Public explanation built only from the checked synthetic evidence packet."""
from __future__ import annotations

from . import conditional_groups_study as study, conditional_panel as panel, conditional_rights as rights


def _value(x):
    if x is None:
        return "–"
    if isinstance(x, float):
        return f"{x:.3f}"
    return str(x).replace("|", " / ").replace("\n", " ")


def _range(row):
    return str(row["lower"]) if row["exact"] else f"{row['lower']}–{row['upper']}"


def _tab(lines, header, rows):
    def emit(seq):
        lines.append("| " + " | ".join(map(_value, seq)) + " |")

    emit(header)
    emit(["---"]*len(header))
    for row in rows:
        emit(row)
    lines.append("")


def _group(r):
    return "All" if not r["labels"] else f"{r['axis'].replace('_', ' ')} · {' / '.join(r['labels'])}"


def _control_table(lines, scan, result):
    lines.extend([
        "### Historical comparisons", "",
        "Each entry shows a verified count and the conditional upper at that method’s own total K. "
        "The methods retain the same input. Only a method reaching the reference K can witness A. "
        "The last three columns use student and instructor weights in that order.", "",
    ])
    rows = []
    for g in scan["groups"]:
        values = []
        for k in panel.METHODS:
            ctl = scan["controls"][k]
            j = g["index"]
            values.append(f"{ctl['observed'][j]} / {ctl['upper'][j]}" if ctl else "unresolved")
        rows.append((_group(g), *values))
    _tab(lines, ("Group", "Blind", "Published", "Coverage", "Decomposed", "1 to 1", "2 to 1", "1 to 2"), rows)
    lines.extend(["Historical changes below compare each entire plan with the blind allocation. "
                  "A person counts once per column. Memberships can overlap across groups.", ""])
    observed = []
    for k in panel.METHODS:
        v = result["controls"][k]
        if v:
            c = v["people"]
            observed.append((k, v["counts"][0], c["full_lost"], c["full_gained"], c["partial_changed"],
                             c["removed_items"], v["groups_lower"], v["groups_higher"]))
        else:
            observed.append((k, "unresolved", *([None]*6)))
    _tab(lines, ("Method", "K", "Lost full", "New full", "Changed partial", "Removed items",
                 "Groups lower", "Groups higher"), observed)


def _bounds(lines, grid):
    lines.extend([
        "### Why the placement bound is safe", "",
        "A complete assignment needs a compatible basket of courses and a meeting for every required "
        "component. Project to one chosen course per request, keeping each required component. For this "
        "necessary test only, ignore such constraints as individual qualification, extra units, linked "
        "section restrictions and reservations. The resulting set can be too large. Every lower witness "
        "still goes through the full original audit.", "",
        "All sections are closed or assigned one authorized option. A rejected prefix accounts for every "
        "continuation. A support records exactly which projected baskets remain on one grid. For any "
        "subset of request signatures requiring a particular course component, count at most its reachable "
        "seats once and optimistically serve everyone else with a basket. Take the tightest of these "
        "bounds separately for the full roster and each group. Discard a grid for a given K only if even "
        "its full-roster bound is too low. A maximal superset of baskets can cover a smaller support "
        "because no original feasible allocation loses access in the relaxation.", "",
        "A second implementation enumerates the entire placement product by rank, recomputes dated "
        "collisions and uses integral bipartite matching for the component bounds. It checks each "
        "multiplicity, capacity, covering support and upper before accepting the maxima.", "",
    ])
    failures = grid["failures"]
    _tab(lines, ("Product", "Required closed", "Invalid option", "Room", "Teacher", "Compatible",
                 "Distinct supports", "Maximal", "Grids dominated"),
         [(grid["product"], *(failures[k] for k in ("required_closed", "unavailable", "room", "teacher")),
           grid["compatible"], grid["distinct"], grid["maximal"], grid["dominated_grids"])])
    _tab(lines, ("Whole-roster K floor", "Optimistic grids", "Supports", "Maximal supports"),
         [(r["minimum"], r["possible_grids"], r["retained_supports"], r["maximal_supports"])
          for r in grid["floors"]])
    lines.extend([
        f"The {len(grid['per_signature'])} projected signatures produce {grid['baskets']} distinct "
        "compatible baskets. A retained grid may still be impossible. Reaching an upper requires a "
        "complete, independently checked allocation.", "",
    ])


def _rights(lines, scan, report):
    lines.extend([
        "### Partial awards with the physical timetable fixed", "",
        "**P** preserves every enrolled request with its chosen course and components. A previously "
        "absent request may be added. **Q** also allows a hypothetical switch by an incomplete person "
        "before publication, preserving all signed or locked items and the individual floors on all "
        "five criteria. The synthetic reference supplies no issued-item register. Any unsigned treatment "
        "belongs only to this experiment. Equal mandatory totals can conceal a different mandatory course.", "",
        "**P+ and Q+** additionally preserve each person’s completion status, assignment, mandatory and "
        "first-choice counts, meeting count and minutes, attendance direction, measured preferences and "
        "the [term burden limits](calendar-comfort-protocol.json). All four cases keep complete people’s "
        "entire enrollments, open and closed classes, places, staff and times unchanged.", "",
        "Each entry is an independent maximum or a remaining interval. The reference attains every entry "
        "that equals its total. Credits and components measure different aspects of enrollment.", "",
    ])
    old = report["controls"]["blind"]["totals"]
    _tab(lines, ("Criterion", "Reference", *rights.REGIMES),
         [(k.replace("_", " "), old[k], *(_range(report["fixed"][r][k]) for r in rights.REGIMES))
          for k in rights.CRITERIA])
    _tab(lines, ("Case", "People with alternatives", "All paths incl. reference", "Improved by seat pricing",
                 "Exact maxima"),
         [(r, scan["fixed"][r]["with_choice"], scan["fixed"][r]["alternatives"],
           sum(v["upper"] < v["individual"] for v in scan["fixed"][r]["certificates"].values()),
           sum(v["exact"] for v in report["fixed"][r].values())) for r in rights.REGIMES])
    lines.extend([
        "For any nonnegative integer section prices p and positive scale D, charge p once for each "
        "available seat. To that sum add, for each person, the maximum over their allowed paths of "
        "D times the score minus the prices of the sections used. Divide by D and round down. A "
        "feasible solution uses at most the available seats, so this bounds the integral total. The "
        "zero-price case sums individual maxima. GLOP can propose prices. Every charge and upper is "
        "recomputed in integer arithmetic from the actual capacities after external occupancy.", "",
        "The route generator and a separate enumeration of raw section subsets must agree. The latter "
        "checks one person at a time and omits joint minimum sizes, reserves and shared pools only for "
        "that upper calculation. Joint schedules must satisfy them all. Each fixed-grid case protects "
        "the completed people, so a new complete award would contradict the roster ceiling.", "",
    ])


def _trials(lines, packet):
    scan, report = packet["scan"], packet["report"]
    lines.extend([
        "### Single-attempt receipts", "",
        "The screen triggers one timed joint search per unresolved objective. Identical membership "
        "sets share one trial. The group number is the membership index in the certificate. Search "
        "status alone never supplies a ceiling. Rejected, missing or interrupted trials retain their "
        "original interval unless another valid witness meets that same objective’s conditions.", "",
    ])
    rows = []
    for record in packet["attempts"]:
        job = record["stamp"]["identity"]["objective"]
        r = record["report"]
        candidate = report["candidates"][job["key"]]
        ident = job["key"]
        if job["regime"] == "A":
            ident += " · " + next(_group(g) for g in scan["groups"] if g["index"] == job["group"])
        rows.append((ident, r["status"], r["value"], r["candidate_s"], r["runtime_s"], r["peak_mib"],
                     candidate["hard_violations"], candidate["reason"] or "audited"))
    _tab(lines, ("Objective", "Status", "Claim", "Candidate s", "Total s", "Peak MiB",
                 "Hard violations", "Independent decision"), rows)
    lower = {k: v for k, v in report["controls"].items() if v and v["workload"]}
    lower.update({record["stamp"]["identity"]["objective"]["key"]: report["candidates"][
        record["stamp"]["identity"]["objective"]["key"]]["effects"] for record in packet["attempts"]
        if report["candidates"][record["stamp"]["identity"]["objective"]["key"]]["earned"]})
    lines.extend([
        "### Who would be affected", "",
        "These are independent hypothetical timetables. Every column is relative to the blind reference. "
        "Changed partial counts people whose initial incomplete enrollment changes. Exchanges both remove and add an enrolled "
        "item. Gross mandatory losses and additions compare request IDs even when the net total is unchanged. "
        "An item binds a request, course label and the complete set of linked sections.", "",
    ])
    sides = []
    for k, v in lower.items():
        c = v["people"]
        sides.append((k, v["counts"][0], c["full_lost"], c["full_gained"], c["partial_changed"],
                      c["partial_exchange"], c["removed_items"], c["added_items"], c["lost_mandatory"],
                      c["gained_mandatory"], v["groups_lower"]))
    _tab(lines, ("Plan", "K", "Lost full", "New full", "Changed partial", "Exchanges", "Items removed",
                 "Items added", "Lost mandatory", "New mandatory", "Groups lower"), sides)
    lines.extend([
        "A higher load is counted even when someone newly receives a course. Peak is the all-person "
        "95th percentile of the largest daily intensity-weighted contact minutes. The intensity weights "
        "are synthetic. Guard failures count people violating at least one personal term limit. No "
        "inference is made about actual well-being.", "",
    ])
    workload = []
    for k, v in lower.items():
        w = v["workload"]
        a, b = w["student"], w["instructor"]
        workload.append((k, a["peak_after"]["p95"], b["peak_after"]["p95"],
                         a["term"]["peak"]["higher"], b["term"]["peak"]["higher"],
                         a["guard_violators"], b["guard_violators"],
                         a["term"]["homework_minutes"]["after_missing"],
                         b["term"]["prep_minutes"]["after_missing"],
                         b["term"]["grading_minutes"]["after_missing"]))
    _tab(lines, ("Plan", "Student P95", "Staff P95", "Students higher", "Staff higher",
                 "Students outside guards", "Staff outside guards", "Unknown homework", "Unknown prep",
                 "Unknown grading"), workload)
    lines.extend(["The next table counts **people** whose individual term results deteriorate, "
                  "even if the roster total stays the same. Assignment losses count lower totals "
                  "per person. Changes in course identity appear in the gross measures above.", ""])
    _tab(lines, ("Plan", "Fewer mandatory", "Fewer units", "Fewer credits", "Fewer components",
                 "Fewer first choices", "Students with more high pairs", "Staff with more high pairs",
                 "Students with larger gaps", "Students with more class minutes"),
         [(k, *(v["criteria"][c]["down"] for c in rights.CRITERIA),
           *(v["workload"][role]["term"]["adjacent_high"]["higher"] for role in ("student", "instructor")),
           v["workload"]["student"]["term"]["gap_minutes"]["higher"],
           v["workload"]["student"]["term"]["class_minutes"]["higher"]) for k, v in lower.items()])
    daily = []
    for k, v in lower.items():
        for role in ("student", "instructor"):
            w = v["workload"][role]
            dates = w["paired_dates"]
            daily.append((k, role, w["people"], w["shared_dates"], dates["intensity_minutes"]["lower"],
                          dates["intensity_minutes"]["higher"], dates["high_same_day"]["higher"],
                          dates["adjacent_high"]["higher"], w["started"], w["stopped"]))
    _tab(lines, ("Plan", "Role", "People", "Shared person-dates", "Intensity lower", "Intensity higher",
                 "More same-day high load", "More adjacent high load", "New dates", "Removed dates"), daily)
    lines.extend(["Dates with newly scheduled or removed meetings are listed separately from the "
                  "before/after comparisons on shared dates. All paired term measurements, missing "
                  "values and other changes are available in the certificate.", ""])


def _school(lines, row):
    s = row["result"]
    data = study.details(row)
    scan, report = data["scan"], data["report"]
    lines.extend([
        "## " + row["school"] + " · synthetic calendar", "",
        f"The ceiling for the {s['N']} fictional people is **{s['raw']}** complete packages. "
        f"The exact integer target is **{s['target']}**, a gap of **{s['target']-s['raw']}**. "
        f"At the same total, {s['A_can_gain']} of {s['nominal']} group labels could gain separately, "
        f"including {s['A_new_targets']} that could cross their target. The upper remains below target "
        f"for {s['A_below_upper']} groups. Protecting every other group’s count leaves "
        f"{s['others_can_gain']} demonstrated gains.", "",
        "**A** keeps the total K and permits a different allocation before publication. **B** protects "
        "all previously complete people and all their assigned courses. If anyone new became complete "
        "under B the roster upper would be exceeded. The original schedule attains all B bounds at once.", "",
        "**Others** is an additional bound when all other group counts must stay at least at baseline. "
        "On a disjoint partition of the full roster every unchanged lower count is forced to equality "
        "because their sum already reaches K. In a target group, count at most the smaller of each "
        "partition’s K and its overlap with the target. Sum within each partition and take the tightest "
        "bound. This applies to overlapping majors too. The partition axes here are " +
        ", ".join(scan["other_groups"]["disjoint_axes"]) + ".", "",
        "H permits each student a separate schedule. Raw gives the earlier capacities and conflicts "
        "projection. An interval retains a gap between the best audited lower and a necessary upper. "
        "A single value has an attaining witness. Each row keeps its own denominator and target.", "",
    ])
    rows = []
    for g in scan["groups"]:
        j = g["index"]
        a = report["A"][j]
        rows.append((_group(g), g["N"], g["target"], g["K"], g["H"], g["raw"], _range(a),
                     a["witness"], report["B"][j], _range(report["others"][j])))
    _tab(lines, ("Group", "N", "Target", "K", "H", "Raw", "A", "A witness", "B", "Others"), rows)
    _bounds(lines, scan["support"])
    _rights(lines, scan, report)
    _trials(lines, data)
    _control_table(lines, scan, report)


def _headline(lines, row):
    data = study.details(row)
    a = data["report"]["candidates"]
    groups = data["scan"]["groups"]
    ref = data["report"]["controls"]["blind"]
    summary = row["result"]
    lines.extend(["## What changes if the number of complete schedules cannot fall?", "",
                  f"The **{row['school']}** synthetic case reaches **{summary['old_verified_K']} of "
                  f"{summary['N']}** complete schedules in the blind reference. The exact ceiling is "
                  f"{summary['raw']}. The target requires {summary['target']}. Each comparison below "
                  "keeps every person and request in the audit.", ""])
    for trial in data["attempts"]:
        job = trial["stamp"]["identity"]["objective"]
        obs = a[job["key"]]
        if job["regime"] != "A" or not obs["earned"]:
            continue
        g = next(g for g in groups if g["index"] == job["group"])
        effects = obs["effects"]
        size = effects["counts"][g["index"]]
        losses = effects["people"]["full_lost"]
        pairs = effects["workload"]["student"]["term"]["adjacent_high"]["higher"]
        lines.extend([
            f"**{_group(g)}** rises from {g['K']} to {size} complete students out of {g['N']} "
            f"in one prepublication experiment. The roster stays at {row['result']['old_verified_K']}. "
            f"This gain requires at least {size-g['K']} displaced full awards. The witness displaces "
            f"{losses}, lowers {effects['groups_lower']} group counts and reduces assigned request "
            f"units from {ref['totals']['request_units']} to {effects['totals']['request_units']}. "
            f"{pairs} students have more adjacent high-intensity meetings. This is a diagnostic of "
            "competing claims. It grants no authority to revoke an enrollment.", "",
        ])
    if "P-request_units" in a and a["P-request_units"]["earned"]:
        p = a["P-request_units"]["effects"]
        n = p["people"]["additions_only"]
        lines.extend([
            f"**Keeping every selected item** allows {n} people with partial schedules to receive an extra "
            f"course. Served requests rise from {ref['totals']['request_units']} "
            f"to {p['totals']['request_units']} across the roster. None gains a "
            f"complete package. {p['workload']['student']['term']['peak']['higher']} students see a higher "
            "personal peak even though the overall student P95 stays unchanged.", "",
        ])
    if "Q-credits" in a and a["Q-credits"]["earned"]:
        q = a["Q-credits"]["effects"]
        lines.extend([
            f"**Allowing hypothetical unsigned switches** raises total credits from "
            f"{ref['totals']['credits']} to {q['totals']['credits']}. "
            f"This allocation replaces {q['people']['lost_mandatory']} previously held mandatory requests. "
            f"It increases personal peak load for {q['workload']['student']['term']['peak']['higher']} students "
            f"and gap minutes for {q['workload']['student']['term']['gap_minutes']['higher']}. Every per-person "
            "mandatory count survives, but some original courses are lost. No issued change is proposed.", "",
        ])
    if all(result["exact"] and result["upper"] == ref["totals"][k] for reg in ("P+", "Q+")
           for k, result in data["report"]["fixed"][reg].items()):
        lines.extend(["**With all academic and workload guards** none of the five fixed-grid totals can "
                      "improve. This conclusion depends on the exact reference menu and protections.", ""])


def table(packet):
    cases = packet["results"]
    scores = [x["result"] for x in cases]
    incomplete = [x for x in cases if x["result"]["old_verified_K"] < x["result"]["N"]]
    total = sum(r["nominal"] for r in scores)
    finished = sum(r["A_exact"] for r in scores)
    num = sum(r["fixed_objectives"] for r in scores)
    proven = sum(r["protected_fixed_exact"] for r in scores)
    attempts = sum(r["attempts"] for r in scores)
    verified = sum(r["accepted"] for r in scores)
    missing = sum(r["unavailable_controls"] for r in scores)
    lines = [
        "# Who can gain when the timetable is full?", "",
        "**Synthetic diagnostic · Fall 2026 · No institutional acceptance.** The 41 labels link to the "
        "[archived calendar comparison](CALENDAR-ROUTING.md) and [earlier capacity analysis]"
        "(CALENDAR-DIAGNOSIS.md). Students, academic requests, instructors, seats and approvals in these "
        "experiments are fictional. Inspect every denominator separately. No schedule may combine the "
        "best results from different trials.", "",
        f"本页核验 41 份合成日历。保持全体完整获配总人数时，{finished}/{total} 个分组已有通过独立核验的方案"
        f"达到该组的理论上界。固定课表后，{proven}/{num} 个单项目标得到精确界。"
        "各自达到的上限不能合并计分。真实全校 95% 尚无法验证。", "",
    ]
    for row in incomplete:
        _headline(lines, row)
    for row in incomplete:
        _school(lines, row)
    lines.extend([
        "## Complete panel", "",
        f"All {len(cases)} calendars retain the blind allocation and six archived controls. "
        f"{missing} historical entries were unavailable. The original 29 development and 12 transfer "
        "assignments are preserved. The outcomes were already visible, including the incomplete "
        "Illinois case. Neither split is an independent holdout. No inference of institutional demand, "
        "transfer success or population rates follows from this panel.", "",
        "The 40 saturated rosters need no extra placement search. Their original schedules attain "
        "every group size and every person’s assignment is protected in the four fixed-grid cases. "
        "A and Others count group labels with matching upper and lower endpoints. Fixed counts the "
        "five goals in four protection cases. Memberships overlap across labels.", "",
    ])
    _tab(lines, ("Calendar", "Split", "N", "K", "Target", "Below target groups", "A exact",
                 "Others exact", "Fixed exact", "Trials audited"),
         [(x["school"], s["split"], s["N"], s["old_verified_K"], s["target"], s["below"],
           f"{s['A_exact']}/{s['nominal']}", f"{s['others_exact']}/{s['nominal']}",
           f"{s['protected_fixed_exact']}/{s['fixed_objectives']}", f"{s['accepted']}/{s['attempts']}"
           if s["attempts"] else "none needed") for x, s in zip(cases, scores, strict=True)])
    lines.extend([
        "## Audit and reproduction", "",
        f"Across the panel, {verified} of {attempts} timed attempts supplied an independently audited "
        "witness within budget. All official pass fields are null. Each trial uses one worker, at most "
        "768 MiB process peak, and the original registered seed and wall limit. Development uses 260901 "
        "and 20 seconds. Transfer uses 260903 and 30 seconds. Saved failures and interrupted attempts "
        "cannot trigger retries. Offline source reconstruction, bound construction and final checks "
        "are timed separately. The recorded peak is a process high-water mark.", "",
        "The [protocol](conditional-groups-protocol.json) and [lossless evidence]"
        "(conditional-groups-results.json) retain all group memberships by digest, all six comparisons, "
        "integer prices, covering supports, source hashes, compact anonymous allocations and timing "
        "receipts. Replaying reconstructs raw enrollment and every retained witness without optimization. "
        "Fresh replications may differ in timings or tie choices. Use a separate empty directory.", "",
        "~~~sh",
        "python -m pytest university/coordination/test_conditional_groups.py "
        "university/coordination/test_conditional_replay.py university/coordination/test_conditional_release.py",
        "python -m university.coordination.conditional_groups_study verify",
        "python -m university.coordination.conditional_groups_study show --school illinois.edu",
        "python -m university.coordination.conditional_groups_study screen --out output/conditional-repeat",
        "python -m university.coordination.conditional_groups_study run --out output/conditional-repeat",
        "python -m university.coordination.conditional_groups_study export --out output/conditional-repeat "
        "--archive output/conditional-repeat/results.json --table output/conditional-repeat/summary.md",
        "python -m university.coordination.conditional_groups_study verify "
        "--archive output/conditional-repeat/results.json --table output/conditional-repeat/summary.md",
        "~~~", "",
    ])
    return "\n".join(lines)
