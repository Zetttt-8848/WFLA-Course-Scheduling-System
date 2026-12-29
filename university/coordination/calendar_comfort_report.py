"""A compact, reproducible report across all synthetic calendars and all weighting choices."""
from __future__ import annotations

from collections import Counter
from . import calendar_comfort as method, calendar_comfort_study as study
from .calendar_comfort_review import extremes
from .oracle import require

LABELS = {"equal": "1∶1", "student": "2∶1", "instructor": "1∶2"}
TERMS = dict(primary_miss="primary", peak_p95_all="peak P95", peak_p95_active="active P95",
             peak="mean peak", adjacent_high="adjacent high", high_same_day="daily high",
             longest_run="continuous minutes", missed_meals="missed meals", early="early",
             late="late", long_gaps="long gaps", gap_minutes="gap minutes",
             travel_minutes="walking", unpopular="unpopular")


def number(x):
    if x is None:
        return "–"
    if type(x) is float:
        return f"{x:,.3f}".rstrip("0").rstrip(".")
    if type(x) is int:
        return f"{x:,}"
    return str(x).replace("|", " / ").replace("\n", " ")


def pair(a, b):
    return number(a) if a == b else f"{number(a)} → {number(b)}"


def ratio(a, b):
    return "–" if a is None or b is None else f"{number(a)}/{number(b)}"


def certificates(rows):
    for row in rows:
        if not row["result"]["candidates"]:
            continue
        details = study.details(row)
        seen = set()
        for name in LABELS:
            candidate = row["result"]["candidates"][name]
            plan = candidate["plan"]
            if plan in seen:
                continue
            seen.add(plan)
            labels = [label for key, label in LABELS.items() if row["result"]["candidates"][key]["plan"] == plan]
            yield row["school"], ("all" if len(labels) == 3 else ", ".join(labels)), candidate, details


def distribution(row, metric):
    return pair(row["before"][metric], row["after"][metric])


def explain(rows):
    reasons = {"hard": Counter(), "personal": Counter()}
    for row in rows:
        veto = row["explanations"]
        counts = row["result"]["coverage"]
        if counts is None:
            require(veto is None, "Reasons without a tested grid")
            continue
        for kind, bucket in (("hard", "hard"), ("personal", "personal_loss")):
            data = veto[kind]
            require(all(type(v) is int and 0 < v <= counts[bucket] for v in data.values())
                    and sum(data.values()) >= counts[bucket], "Inconsistent diagnostic count")
            reasons[kind].update(data)
    return reasons


def table(packet):
    study.validate(packet)
    rows = packet["results"]
    full = [row for row in rows if row["result"]["exhaustive"]]
    reviewed = [row for row in rows if row["result"]["candidates"]]
    examples = list(certificates(rows))
    primary = sum(any(out["primary"] for out in row["result"]["candidates"].values()) for row in reviewed)
    changed = sum(any(out["edits"] for out in row["result"]["candidates"].values()) for row in reviewed)
    sensitivity = sum(len({out["plan"] for out in r["result"]["candidates"].values()}) > 1 for r in reviewed)
    blocked = [r for r in reviewed if r["result"]["source"]["threshold_met"] is False]
    vetoes = explain(rows)
    counts = Counter()
    for row in full:
        counts.update(row["result"]["coverage"])
    total = sum(counts.values())
    incomplete = len(rows)-len(full)
    only_original = not incomplete and counts["protected"] == len(full)
    if only_original:
        opening = (f"**Across {len(rows)} synthetic cohorts, only the original timetable met every "
                   "protection in each menu.** No alternative could improve both students’ and instructors’ "
                   f"peak workloads. All {len(rows)*len(LABELS)} weighting comparisons kept the original "
                   "arrangement. The same restrictions also ruled out gains on the secondary measures.")
    else:
        opening = (f"**Synthetic experiment with {len(rows)} calendars.** All permitted combinations "
                   f"were examined on {len(full)} profiles. Among {len(reviewed)} with verified choices, "
                   f"{primary} improved peak P95 for both roles and {changed-primary} saw only secondary "
                   f"improvements. Changing the weights led to different choices on {sensitivity} profiles.")
    doc = [
        "# How much can a timetable improve after enrollment is fixed?", "",
        opening, "",
        "Each label identifies a calendar used in a small artificial scheduling problem. "
        "All enrollments, facilities, staff and workload levels are synthetic. Four example streams "
        "per institution provide no basis for a campus-wide admission or scheduling success rate. "
        "Each of the three choices uses the same enrollment ledger and finite menu. No person "
        "can be dropped, moved to a different section, or given extra seats in this exercise.", "",
        "[Reference schedules](CALENDAR-ROUTING.md) · [Original failures](CALENDAR-DIAGNOSIS.md) · "
        "[Protocol](calendar-comfort-protocol.json) · [Checked outcomes](calendar-comfort-results.json)", "",
    ]
    say = doc.append
    if only_original:
        say("The requirement that each instructor keep the same number of classes eliminated "
            f"{counts['teaching_count']:,} combinations. Of the remaining alternatives, "
            f"{counts['personal_loss']} cleared the hard constraints but made someone's term worse. "
            "[See all rejected alternatives that preserved faculty section counts](CALENDAR-COMFORT-VETOES.md).")
        say("")

    def line(*args):
        say("| " + " | ".join(number(x) for x in args) + " |")

    def header(*args):
        line(*args)
        line(*(["---"] * len(args)))

    for row in blocked:
        source = row["result"]["source"]
        say(f"**{row['school']} stays below the synthetic target.** "
            f"{source['K']} of {source['N']} people received all required items. The remaining "
            f"{source['N'] - source['K']} people stay in all full-population measures. "
            "An appointment change cannot complete their missing requests.")
        say("")
    if incomplete:
        say(f"{incomplete} profiles lack a complete finite check. They retain their individual status. "
            "Any time-limited incumbent is descriptive and cannot establish optimality.")
        say("")
    say("## Where the options disappear")
    say("")
    say("The first failed check determines a combination's column. Each teacher keeps the same number "
        "of sections, meetings and contact minutes. Every student's own meetings and minutes must also "
        "match. The next check reconstructs the full timetable under all hard constraints. The last veto "
        "rejects any personal loss under the registered term measures. The original schedule counts "
        "as one protected choice. A count of one leaves no alternative within these restrictions.")
    say("")
    if full:
        singleton = sum(r["result"]["coverage"]["protected"] == 1 for r in full)
        say(f"Across the {len(full)} fully examined menus, **{counts['protected']:,} of {total:,}** "
            f"combinations met all checks. In {singleton} menus the original timetable was the only "
            "protected choice. Each count in the six rightmost columns represents appointment combinations.")
        say("")
    header("Calendar", "Source K/N", "Search", "Checked / possible", "Class count", "Staff contact",
           "Student contact", "Hard", "Personal", "Protected")
    for row in rows:
        result = row["result"]
        old = result["source"]
        status = result["status"] if result["status"] != "complete" else "full"
        line(row["school"], ratio(old["K"], old["N"]), status,
             ratio(result["checked"], result["domain"]),
             *((result["coverage"] or {}).get(k) for k in method.BUCKETS))
    say("")
    if vetoes["hard"] or vetoes["personal"]:
        say("### Independent checks on rejected combinations")
        say("")
        say("A combination may have several reasons. Each reason counts once per combination. "
            "Only the examined prefix is counted for a time-limited run.")
        say("")
        header("Check", "Reason", "Combinations")
        for category, reasons in vetoes.items():
            for reason, count in sorted(reasons.items(), key=lambda x: (-x[1], x[0])):
                line(category, reason.replace("_", " "), count)
        say("")

    say("## Three sets of priorities on the same options")
    say("")
    say("Weights are written student to instructor. The primary test requires the peak at the 95th percentile "
        "to fall for **both roles**, in the whole roster and among continuously active individuals. "
        "Here active students receive every requested unit. Active faculty teach at least one section. "
        "Each person keeps their original completion or teaching status. A secondary improvement can "
        "occur without passing the two-sided primary test.")
    say("")
    say("The tie breakers compare weighted full and active P95, mean peak, adjacent intensive sessions, "
        "intensive meetings beyond the first on a date, longest run, missed meals, early sessions, "
        "late sessions, long gaps, gap minutes, directed travel, unpopular sessions and appointment edits "
        "in that order. For totals each role contributes its own per-person mean. Integer fractions "
        "avoid rounding. An exact tie retains the first choice, with the original first.")
    say("")
    say("A cell gives the first improved objective and number of edited classes. Unchanged means that "
        "the original was retained. A dash means no eligible candidate. The last column counts "
        "distinct selected timetables across the three preferences.")
    say("")
    header("Calendar", *LABELS.values(), "Distinct schedules")
    for row in rows:
        outputs = row["result"]["candidates"]
        labels = []
        for key in LABELS:
            chosen = outputs.get(key)
            if chosen is None:
                labels.append(None)
            elif not chosen["first"]:
                labels.append("unchanged")
            else:
                labels.append(f"{TERMS[chosen['first']]} · {chosen['edits']} edits")
        line(row["school"], *labels, len({entry["plan"] for entry in outputs.values()}) or None)
    say("")
    say("## Workload and individual changes")
    say("")
    say("The daily load for one person sums each class duration in minutes times its synthetic intensity. "
        "The largest daily value is their term peak. Percentiles use nearest rank. The arrow shows the "
        "original and selected values. One number means they agree. Identical schedules share one row "
        "per role, marked **all** if all three weights chose it. Full-roster measures include inactive "
        "faculty and students with incomplete enrollments. Unknown homework, grading and preparation "
        "remain unmeasured. The archive retains every paired distribution and day-level check.")
    say("")
    for key, label in (("student", "Students"), ("instructor", "Instructors")):
        say(f"### {label}")
        say("")
        header("Calendar", "Weights", "Active / all", "Peak P95 · all", "Peak P95 · active", "Mean peak",
               "Median", "P90", "Peak lower / higher", "Adjacent Δ", "Gap min Δ", "Travel min Δ")
        for school, weights, chosen, detail in examples:
            role = chosen["roles"][key]
            metrics = detail["schedules"][chosen["plan"]]["roles"][key]["population"]["peak"]
            line(school, weights, ratio(role["active"], role["total"]),
                 pair(role["before"], role["after"]), pair(role["paired_before"], role["paired_after"]),
                 *(distribution(metrics, name) for name in ("mean", "median", "p90")),
                 ratio(role["improved"], role["worse"]), role["adjacent"], role["gap"], role["travel"])
        say("")
    say("### Highest burden among overlapping student groups")
    say("")
    say("For each major and major-year group with at least one complete award, compare the P95 of "
        "those complete students. The highest observed value is shown for each timetable, including "
        "the first tied group, its original K/N and the tie count. A tie can involve one student "
        "in more than one group. Groups with no complete students have missing P95 and remain in "
        "the archive. Synthetic program labels carry no evidence about the students of an institution.")
    say("")
    header("Calendar", "Weights", "Highest P95", "Group reaching it after selection", "Group K/N", "Ties")
    for school, weights, chosen, detail in examples:
        previous = extremes(detail["before"]["groups"])
        group = chosen["worst_peak"]
        if group is None:
            line(school, weights, None, None, None, None)
        else:
            line(school, weights, pair(previous["p95"], group["p95"]), " / ".join(group["labels"]),
                 ratio(group["K"], group["N"]), group["ties"])
    say("")
    say("## What changed on individual dates")
    say("")
    say("Term protection does not require every date to get better. A common person-date can improve "
        "in one metric and worsen in another. Each common date is counted once as better only, "
        "worse only, mixed or unchanged on the measured dimensions. Newly attended and vacated dates "
        "are separate. An unknown measurement contributes to neither direction. The term-level guards "
        "also protect each person's travel, breaks, attendance preference, measured work and preparation.")
    say("")
    header("Calendar", "Weights", "Role", "Common", "Better only", "Worse only", "Mixed", "Unchanged",
           "Started", "Stopped", "People with physical changes")
    for school, weights, chosen, detail in examples:
        for role in method.ROLES:
            days = chosen["roles"][role]["days"]
            moved = chosen["student_changes" if role == "student" else "faculty_changes"]
            line(school, weights, role, days["common"], days["improved_only"], days["worse_only"],
                 days["improved_and_worse"], days["unchanged"], days["added"], days["dropped"], moved)
    say("")
    say("## Reproduction")
    say("")
    say("One child per calendar examines a single product in canonical order. The search clock starts "
        "before constructing the menu. It covers all necessary filters, full campus checks and "
        "scoring. Development uses seed 260901 and 20 seconds. Previously observed transfer cases "
        "use seed 260903 and 30 seconds. The process limit is 768 MiB. All three comparisons share "
        "the same search time. Full replay of the prefix and independent reconstruction of all "
        "rejections happen offline. The time columns below are seconds.")
    say("")
    header("Calendar", "Split", "Preparation", "Original replay", "Search", "Winner audit", "Total", "Peak MiB")
    for row in rows:
        timing = row["timing"] or {}
        line(row["school"], row["attempt"]["identity"]["split"],
             *(timing.get(k) for k in ("preparation_s", "original_s", "proposal_s", "winner_audit_s", "total_s")),
             row["peak_mib"])
    say("")
    doc.extend(["Use the first two commands to replay the published measurements or inspect one full "
                "record. The final commands reproduce the study in a new folder. A started case cannot "
                "be rerun in the same folder.", "", "~~~sh",
                "python -m university.coordination.calendar_comfort_study verify",
                "python -m university.coordination.calendar_comfort_study show --school illinois.edu",
                "python -m university.coordination.calendar_comfort_study run --out output/calendar-comfort",
                "python -m university.coordination.calendar_comfort_study export --out output/calendar-comfort "
                "--archive output/calendar-comfort/checks.json --table output/calendar-comfort/report.md",
                "python -m university.coordination.calendar_comfort_study verify "
                "--archive output/calendar-comfort/checks.json --table output/calendar-comfort/report.md",
                "~~~", "",
                "The [miniature tests](test_calendar_comfort_options.py) include two rank-sensitive choices "
                "and a schedule where total staff contact stays fixed but student contact changes. "
                "A [second example](test_calendar_comfort.py) requires two simultaneous teacher swaps "
                "to improve both roles. These test fixtures are separate from every row above.", ""])
    return "\n".join(doc)
