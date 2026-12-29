"""Generate the English Moody report from the public witness archive without solving."""
from __future__ import annotations

import argparse
from collections import Counter
from itertools import product
from pathlib import Path

from ..campus.protocol import digest
from .incident.archive import ARCHIVE, load, outcomes, threshold, timely
from .incident.source import CFG, HERE, ROOMS

REPORT = HERE / "INTERRUPTION.md"
DURATIONS = dict(zip(CFG["through"], ("Day", "Week", "Remaining classes"), strict=True))
BUILDINGS = CFG["buildings"]
SINGLES = sorted(ROOMS["places"])


def relaxed_bound(cells, sessions, building, duration):
    """A whole-building plan restricts to one admissible plan per source room."""
    terms = [cells[c, duration, "campus"] for c in SINGLES if c.startswith(building + " ")]
    baseline = cells[building, duration, "none"]
    if not all(timely(r, sessions[r["session"]]) for r in [*terms, baseline]):
        return None
    units = baseline["metrics"]["bundles"]
    if sum(r["metrics"]["bundles"] for r in terms) != units:
        raise ValueError("The independent closure units are not additive")
    independent = sum(r["metrics"]["upper"] for r in terms)
    joint = cells[building, duration, "campus"]
    if joint["metrics"] and joint["metrics"]["upper"] > independent:
        raise ValueError("A joint plan exceeded the independent room relaxation")
    return units, independent, (95 * units + 99) // 100


def table(head, lines):
    yield "| " + " | ".join(head) + " |"
    yield "| " + " | ".join("---" for _ in head) + " |"
    for fields in lines:
        if len(fields) != len(head):
            raise ValueError("Different number of table columns")
        yield "| " + " | ".join(map(str, fields)) + " |"
    yield ""


def body(p):
    records, sessions = p["records"], p["sessions"]
    cells = {tuple(r["key"]): r for r in records}
    progress = list(outcomes(p))

    def valid(r):
        return timely(r, sessions[r["session"]])

    def evaluated(r):
        return valid(r) and bool(r["metrics"]["bundles"])

    def any_fraction(r):
        if not valid(r):
            return "?"
        a = r["metrics"]
        if not a["bundles"]:
            return "—"
        frac = f'{a["covered"]}/{a["bundles"]}'
        return "**" + frac + "**" if threshold(a) else frac

    def group(where, duration, method):
        return [cells[c, duration, method] for c in where]

    def subset(rows):
        return [r for r in rows if evaluated(r)]

    def shares(rows):
        good = subset(rows)
        if not good:
            return "—"
        return f'{sum(threshold(r["metrics"]) for r in good)}/{len(good)}'

    def by_policy():
        for title, scope in (("One room", SINGLES), ("Whole building", BUILDINGS)):
            for duration, label in DURATIONS.items():
                grouped = [group(scope, duration, method) for method in CFG["policies"]]
                untouched = sum(valid(r) and not r["metrics"]["bundles"] for r in grouped[0])
                yield (title, label, len(scope), untouched, *(shares(batch) for batch in grouped))

    def whole():
        for building, (duration, label) in product(BUILDINGS, DURATIONS.items()):
            r = cells[building, duration, "campus"]
            if not evaluated(r):
                yield [building, label, any_fraction(r), *(["—"] * 6)]
                continue
            a = r["metrics"]
            gap = max(0, (95 * a["bundles"] + 99) // 100 - a["upper"])
            yield (building, label, any_fraction(r), a["upper"], gap,
                   a["ug_component_dates"], a["ug_crossing"], a["ug_unserved"], a["ug_lost_minutes"])

    def causes():
        for building, duration in product(BUILDINGS, DURATIONS):
            r = cells[building, duration, "campus"]
            if evaluated(r):
                a = r["metrics"]
                failures = a["losses"]
                yield (building, DURATIONS[duration], a["unserved"], failures["unresolved_source"],
                       failures["closed_or_policy"], failures["no_equivalent"],
                       failures["preexisting_hold"], failures["competition"])

    def people():
        for building, duration in product(BUILDINGS, DURATIONS):
            r = cells[building, duration, "campus"]
            if evaluated(r):
                a = r["metrics"]
                yield (building, DURATIONS[duration], a["ug_changed_registrations"], a["ug_with_loss"],
                       a["labels_moved"], a["labels_lost"], a["ug_missing_label"], a["other_moved"])

    def details():
        for name in SINGLES:
            yield [name, *(any_fraction(cells[name, d, m])
                           for d, m in product(DURATIONS, ("local", "campus")))]

    yield "# How much teaching can keep its time when a room closes?"
    yield ""
    yield ("**UT Austin, Moody College, Fall 2026. Public timetable simulation.** "
           "No student enrolment, campus recovery rate or formal 95% decision is available. "
           "UT Austin does not endorse this study.")
    yield ""
    yield ("The [registration](interruption.json) fixes 38 individual rooms, three whole buildings and "
           "three interruption lengths starting Monday, October 12. There are 123 distinct incidents "
           "and 369 policy comparisons. The [method and source review](INTERRUPTION_METHOD.md) "
           "describe the equipment conflicts, access limits and independent checks.")
    yield ""
    yield "## Incident results"
    yield ""
    yield ("A **bundle** is one room and date with a connected set of overlapping printed intervals "
           "containing an undergraduate course. One location change preserves every member's time. "
           "A gap in a timetable is only a potential destination. The simulation cannot establish "
           "permission to use it or whether people can reach it.")
    yield ""
    yield ("The three policy columns count incidents covering at least 95% of affected bundles "
           "over applicable, independently checked incidents within budget. The zero-damage count "
           "uses the no-move reference. Durations overlap, so there is no pooled percentage.")
    yield ""
    yield from table(("Closure", "Duration", "Registered", "Zero damage", "No moves",
                      "Within building", "Across three buildings"), by_policy())
    singles = [cells[c, d, "campus"] for c, d in product(SINGLES, DURATIONS)]
    winners = [r for r in subset(singles) if threshold(r["metrics"])]
    if winners:
        longest = max(r["metrics"]["bundles"] for r in winners)
        yield (f"Across the three buildings, {len(winners)} single-room incidents met the bundle threshold. "
               f"The largest of those involved only {longest} affected bundles. "
               "This makes the denominator especially important when interpreting a high percentage.")
        yield ""
    yield "## Whole-building closures"
    yield ""
    yield ("Same-building moves are impossible here. Across-building moves require zero assumed "
           "transfer time. Each row reports a separate loss of one building. The upper bound comes "
           "from a second algorithm. The gap is the number of additional covered bundles needed "
           "beyond that bound to reach 95% under this definition. It does not measure extra rooms.")
    yield ""
    yield from table(("Building", "Duration", "Covered / affected", "Upper bound", "Gap",
                      "UG component-dates", "Moved across buildings", "Unserved UG", "Lost UG minutes"), whole())
    yield ("UG means undergraduate-numbered. Lost minutes sum printed component durations, including "
           "published transition time and parallel listings. They can exceed unique occupied minutes.")
    yield ""
    diagnostics = []
    for building, duration in product(BUILDINGS, DURATIONS):
        certificate = relaxed_bound(cells, sessions, building, duration)
        case = cells[building, duration, "campus"]
        if certificate and not valid(case):
            diagnostics.append((building, duration, *certificate))
    if diagnostics:
        yield "### Post hoc bound for unresolved trials"
        yield ""
        yield ("Any whole-building relocation, restricted to one source room, fits the less restrictive "
               "single-room closure. Summing those separately verified upper bounds allows competition "
               "between rooms to disappear. The sum can only overstate the achievable joint coverage. "
               "This calculation uses existing results and leaves the timed outcome unresolved.")
        yield ""
        for building, duration, units, upper, need in diagnostics:
            yield (f"For {building} through {duration}, the baseline contains {units:,} affected bundles. "
                   f"The single-room bounds sum to {upper:,}. The threshold needs {need:,}. "
                   f"The gap is therefore at least {max(0, need - upper):,} bundles. "
                   "This is a bound under the registered room rules. It supplies no timed assignment.")
            yield ""
    yield "### Why activities remained uncovered"
    yield ""
    yield from table(("Building", "Duration", "Uncovered", "Unresolved source", "Scope exhausted",
                      "No equivalent", "Existing hold", "Competition"), causes())
    yield ("Each loss enters the first applicable category. A source may lack a comparable unit, "
           "capacity or accessibility record or be a specialized studio. An equivalent room may "
           "already have an occupancy hold. Competition means that at least one individually "
           "available replacement was incompatible with the chosen joint allocation.")
    yield ""
    yield "### Which records changed?"
    yield ""
    yield from table(("Building", "Duration", "UG numbers moved", "UG numbers with loss",
                      "Labels moved", "Labels with loss", "UG dates missing labels", "Other component-dates moved"),
                     people())
    yield ("A printed registration number can have both covered and uncovered dates. Distinct teaching "
           "labels include co-occupants at other levels and may also occur on both sides. They are "
           "unverified identifiers. Actual instructor movement, preferences, new travel conflicts and "
           "affected or newly unserved students remain unknown.")
    yield ""
    yield "## Each single-room closure"
    yield ""
    yield ("Entries show covered / affected bundles. Bold indicates the room-only 95% comparison. "
           "A dash indicates no affected undergraduate bundle. A question mark indicates no verified "
           "in-budget result. The day ends October 12, the week October 18 and the remainder December 7. "
           "Without relocation all affected bundles are uncovered.")
    yield ""
    yield from table(("Closed", "Day local", "Day across", "Week local", "Week across",
                      "Remainder local", "Remainder across"), details())
    yield "## Verification"
    yield ""
    assessed = subset(records)
    exact = sum(r["metrics"]["covered"] == r["metrics"]["upper"]
                and r["metrics"]["ug_crossing"] == r["metrics"]["minimum_cross_at_upper"] for r in assessed)
    skipped = sum(valid(r) and not r["metrics"]["bundles"] for r in records)
    unresolved = [r for r in records if not valid(r)]
    yield (f"Of {len(records)} policy cells, {len(assessed)} had damage and a checked plan within budget, "
           f"{skipped} had no damage within budget and {len(unresolved)} remained unresolved or over budget. "
           f"Of the {len(assessed)} applicable checked plans, {exact} attained both independent bounds. "
           "The verifier checked candidate lists, co-occupants, frozen occupancy and replacement minutes.")
    yield ""
    total_s = [r["runtime_s"] for r in progress if r["runtime_s"] is not None]
    peaks = [r["peak_mib"] for r in records if r["peak_mib"] is not None]
    if total_s and peaks:
        times = [r["runtime_s"] for r in progress if r["status"] == "simulation_checked"]
        good = f"The longest checked result took {max(times):.3f} seconds. " if times else ""
        yield (f"The longest measured computation took {max(total_s):.3f} seconds including reference "
               f"preparation. {good}Peak process memory was {max(peaks):.1f} MiB. Each policy had one attempt, "
               "one worker, 30 seconds and 1,024 MiB.")
        yield ""
    yield from table(("Solver or boundary status", "Policy cells"),
                     sorted(Counter(r["status"] for r in records).items()))
    if unresolved:
        yield from table(("Closure", "Through", "Policy", "Status", "Reason"),
                         [(*r["key"], r["status"], r["error"] or "Budget") for r in unresolved])
    for s in sessions.values():
        env = s["environment"]
        yield (f'Analysis commit `{s["freeze"]}`, Python {env["python"]}, OR-Tools {env["ortools"]}, '
               f'{env["system"]} {env["machine"]}. Shared preparation took {s["setup_s"]:.3f} seconds.')
        yield ""
    yield (f'The [published archive](interruption-results.json) has payload SHA-256 `{digest(p)}`. '
           "The public check verifies structure, counts, policy comparisons and exact source and code "
           "fingerprints. Rechecking every minute requires the authorized local sources.")
    yield ""
    yield "~~~sh"
    yield "python -m university.longhorn.interruption check"
    yield "python -m university.longhorn.interruption_report --check"
    yield "~~~"


def render(p):
    return "\n".join(body(p)) + "\n"


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--archive", type=Path, default=ARCHIVE)
    cli.add_argument("--report", type=Path, default=REPORT)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    text = render(load(args.archive))
    if args.check:
        if args.report.read_text("utf8") != text:
            raise SystemExit("Report differs from archive")
        print("Report matches all registered cells")
    else:
        with args.report.open("x", encoding="utf8", newline="\n") as f:
            f.write(text)
