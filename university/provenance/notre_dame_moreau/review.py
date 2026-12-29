"""Audit Notre Dame's public Moreau clocks, conditions and multiple-credit activities."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, timedelta
from itertools import combinations
from pathlib import Path

from ..relocations.review import NONE, digest, official, read, require

HERE = Path(__file__).resolve().parent
FROZEN = "3c71b57250600f0ab62d7bd7bbccf2db619e041ca44a92b3bbd18678e22e9d65"


def load():
    x = read(HERE / "facts.json")
    require(digest(x) == FROZEN, "Review new term, source or rules before replacing public facts")
    for key, url in x["sources"].items():
        require(official("hcc-nd.edu" if key == "gateway" else "nd.edu", url), "Review source domain")
    require(all(e["source"].startswith(x["sources"]["events"]) and official("nd.edu", e["source"])
                for e in x["options"]), "Review event source")
    return x


def clock(label):
    require(type(label) is str and len(label) == 5 and label[2] == ":"
            and label[:2].isdigit() and label[3:].isdigit(), "Expected HH:MM")
    h, m = map(int, label.split(":"))
    require(0 <= h <= 23 and 0 <= m <= 59, "Bad clock")
    return h * 60 + m


def campus_time(day, label):
    return date.fromisoformat(day).toordinal() * 1440 + clock(label)


def overlap(left, right):
    """Half-open local intervals, sufficient for classes and same-day events here."""
    return left[0] < right[1] and right[0] < left[1]


def classify(admission):
    """Never infer admission standing from residence, high-school credit or a program label."""
    if admission == "first_year_degree":
        return dict(mor10101="required", senior_capstone="required_later")
    if admission == "degree_seeking_transfer":
        return dict(mor10101="exempt", senior_capstone="required")
    if admission == "formal_cooperative_transfer":
        return dict(mor10101="check_agreement", senior_capstone="check_agreement")
    if admission == "holy_cross_gateway_first_year":
        return dict(mor10101="check_partner_and_south", senior_capstone="review_at_transfer")
    return dict(mor10101="review", senior_capstone="review")


def school_calendar(x):
    start, end = map(date.fromisoformat, x["fall_break"])
    mondays = list(map(date.fromisoformat, x["week_starts"]))
    require(len(mondays) == 11 and mondays[0] == date(2026, 8, 24) and start <= end, "Review term")
    expected = [mondays[0] + timedelta(weeks=i) for i in range(12)]
    require(mondays == [d for d in expected if d > end or d + timedelta(days=4) < start]
            and date(2026, 9, 7) in mondays, "Keep Labor Day and check break")
    return mondays


def build_groups(x):
    mondays = school_calendar(x)
    weeks = len(mondays)
    owners, claims = {}, defaultdict(list)
    by_tag = {}
    times, dated, labs = {}, {}, {}
    for g in x["groups"]:
        tag = g["tag"]
        require(tag not in by_tag and g["members"], "Duplicate tag or missing membership")
        by_tag[tag] = g
        lo, hi = g["heading"]
        require(type(lo) is int and type(hi) is int and 0 < lo <= hi, "Bad section range")
        for i in range(lo, hi + 1):
            claims[i].append(tag)
        for i, weekday, start, end in g["rows"]:
            require(type(i) is int and i > 0 and i not in owners, "Bad or duplicate section")
            require(weekday in tuple("MTWRF"), "Bad weekday")
            a, b = clock(start), clock(end)
            require(b - a == x["weekly_minutes"] == 75, "Review session length")
            owners[i] = tag
            times[i] = (weekday, start, end)
            days = [d + timedelta(days="MTWRF".index(weekday)) for d in mondays]
            dated[i] = [(campus_time(d.isoformat(), start), campus_time(d.isoformat(), end)) for d in days]
            labs[i] = {name: days[week - 1].isoformat() for name, week in x["labs"].items()}
            labs[i]["letter"] = (days[-1] + timedelta(days=x["final_letter_days"])).isoformat()
    require(set(claims) <= set(owners), "A heading includes an unlisted section")
    require(len(by_tag) == 5 and len({a for g in x["groups"] for a in g["members"]}) ==
            sum(len(g["members"]) for g in x["groups"]), "Review neighborhood overlap")
    disputed = [dict(section=i, detail=t, heading=claims.get(i, []))
                for i, t in owners.items() if claims.get(i) != [t]]
    groups = []
    for tag, g in by_tag.items():
        body = [i for i in owners if owners[i] == tag]
        title = [i for i in owners if tag in claims.get(i, [])]
        agreed = [i for i in body if claims.get(i) == [tag]]
        groups.append(dict(tag=tag, quad=g["quad"], members=len(g["members"]),
                           detail=stats(body, times), heading=stats(title, times),
                           unambiguous=stats(agreed, times)))
    demand = Counter(times.values())
    busiest = max(demand.values())
    scheduled = len(times) * weeks
    out = dict(details=len(owners), unique_clocks=len(demand), meetings=scheduled,
               minutes=scheduled * x["weekly_minutes"], peak_concurrent=busiest,
               peak_clocks=[list(k) for k, n in demand.items() if n == busiest],
               disputed=disputed, neighborhoods=groups, due_by_section=labs)
    # The printed clock grid has no overlapping distinct intervals on a given weekday.
    # Recompute concurrency independently without relying on this coincidence.
    sweep = Counter()
    for repeated in dated.values():
        for a, b in repeated:
            sweep[a] += 1
            sweep[b] -= 1
    current = peak = 0
    for t in sorted(sweep):
        current += sweep[t]
        peak = max(current, peak)
    require(peak == busiest and current == 0, "Review simultaneous section grid")
    return out, dated


def stats(ids, times):
    return dict(sections=len(ids), distinct_clocks=len({times[i] for i in ids}),
                distinct_weekdays=len({times[i][0] for i in ids}))


def event_slots(x):
    """Separate event-level and per-slot caps and return the bounded, fixed-time alternatives."""
    fixed, unresolved, table = [], [], []
    total = 0
    count_cap = Counter()
    for e in x["options"]:
        n, cap, rows = e["number"], e["limit"], e["clock_rows"]
        require(n == len(table) + 1 and e["credit_units"] in (1, 2), "Review event identity or units")
        require(len(rows) == len(set(map(tuple, rows))), "Duplicate event slot")
        extra = []
        for k, (day, a, b) in enumerate(rows, 1):
            start = campus_time(day, a)
            end = None if b is None else campus_time(day, b)
            total += 1
            require(end is None or start < end, "Empty event interval")
            if "heading_end" in e and day > e["heading_end"]:
                extra.append([day, a, b])
            if "flex" in e:
                step, repetitions = e["flex"]
                require((end - start) % step == 0 and step * repetitions <= end - start,
                        "Review flexible attendance window")
                unresolved.append(dict(event=n, reason="drop_in_window",
                                       possible_arrivals=1 + (end - start) // step - repetitions))
            elif end is None:
                unresolved.append(dict(event=n, reason="end_time_unspecified_by_program"))
            else:
                fixed.append((n, k, start, end))
        if not rows:
            unresolved.append(dict(event=n, reason="dates_or_general_hours_only"))
        subtotal = None
        if e["basis"] == "single" or e["basis"] == "per_slot" and rows:
            require(type(cap) is int and cap > 0 and e["unit"] in
                    {"students", "first_year_students", "attendees"}, "Check cap unit")
            subtotal = cap if e["basis"] == "single" else cap * len(rows)
            count_cap[e["unit"]] += subtotal
        table.append(dict(event=n, listed=len(rows), limit=cap, population=e["unit"],
                          basis=e["basis"], nominal_subtotal=subtotal, after_heading=extra))
    return dict(listed_clocks=total, bounded_fixed=len(fixed), exceptions=unresolved,
                nominal_by_population=dict(count_cap), details=table), fixed


def credit_route(x, event_numbers, *, called_assignment=False, signature_conflict=False):
    """Conditional requirement accounting. Keep all three units when the signature event is missed.

    Each index names one completed topic. The interface does not infer whether repeat
    attendance at a topic is permitted. It establishes neither dates nor enrollment.
    """
    events = {e["number"]: e for e in x["options"]}
    require(isinstance(event_numbers, tuple) and all(type(n) is int and n in events for n in event_numbers),
            "Expected a tuple of recognized topics")
    require(len(set(event_numbers)) == len(event_numbers), "Repeated topics require review")
    require(type(called_assignment) is bool and type(signature_conflict) is bool, "Bad option")
    attended = 1 in event_numbers
    require(not signature_conflict or not attended, "Contradictory signature status")
    chosen = [events[n] for n in event_numbers]
    require(not called_assignment or any(e.get("assignment_option") == "called" for e in chosen),
            "Associated assignment needs the associated event")
    units = sum(e["credit_units"] for e in chosen)
    return dict(participations=len(chosen), event_units=units,
                remaining_units=max(0, x["required_event_units"] - units),
                signature="attended" if attended else "check_conflict" if signature_conflict else "expected",
                called_path="volunteer" if any(e.get("also_satisfies") == "called" for e in chosen)
                else "associated_assignment" if called_assignment else "independent",
                beloved_path="independent", final_credit=None)


def screen(x, dated, fixed):
    """Cross all published bounded alternatives against all printed sections.

    Repeated alternatives with the same weekly clock share a calculation. Their
    section counts remain separate. Do not infer any seats, attendees or eligibility.
    """
    called_idx = x["labs"]["called"] - 1
    cutoff = campus_time(x["recommended_extra_before"], "00:00")
    early = {i for i, (_, _, a, _) in enumerate(fixed) if a < cutoff}
    volunteers = {i for i, (n, _, _, _) in enumerate(fixed) if n == 18}
    after_heading = {i for i, (n, _, a, _) in enumerate(fixed)
                     if "heading_end" in x["options"][n - 1] and
                     a >= campus_time(x["options"][n - 1]["heading_end"], "00:00") + 1440}
    require(all(n != 1 and x["options"][n - 1]["credit_units"] == 1 for n, *_ in fixed),
            "Conditional two-event pairs need review")
    anchor_dates = {day for day in x["options"][0]["dates_only"]}
    require(all(date.fromordinal(a // 1440).isoformat() not in anchor_dates for _, _, a, _ in fixed),
            "Recheck unknown signature time")
    # Enumerate events as alternatives. Repeated themes have no published equivalence rule.
    all_pairs, pairs = [], []
    for i, j in combinations(range(len(fixed)), 2):
        ei, ej = fixed[i], fixed[j]
        if not overlap(ei[2:], ej[2:]):
            all_pairs.append((i, j))
            if ei[0] != ej[0]:
                pairs.append((i, j))
    cache, detail = {}, {}
    walk = x["options"][17]["main_circle_walk_minutes"]
    for section, series in dated.items():
        signature = tuple(series)
        if signature in cache:
            detail[section] = cache[signature]
            continue
        blocked = set()
        walk_blocked = set()
        due = series[called_idx][0]
        for i, (_, _, a, b) in enumerate(fixed):
            if any(overlap((a, b), course) for course in series):
                blocked.add(i)
            if i in volunteers and any(overlap((a - walk, b + walk), course) for course in series):
                walk_blocked.add(i)
        by_deadline = {i for i in volunteers if fixed[i][3] <= due}
        valid_pairs = [(i, j) for i, j in pairs if i not in blocked and j not in blocked]
        rows = dict(overlaps=len(blocked), volunteer_overlaps=len(blocked & volunteers),
                    volunteer_predeadline=len(by_deadline),
                    volunteer_predeadline_no_overlap=len(by_deadline - blocked),
                    volunteer_predeadline_walk_sensitivity=len(
                        {i for i in by_deadline - walk_blocked if fixed[i][3] + walk <= due}),
                    distinct_topic_pairs=len(valid_pairs),
                    pairs_excluding_title_discrepancy=sum(
                        i not in after_heading and j not in after_heading for i, j in valid_pairs),
                    pairs_with_recommended_early_event=sum(i in early or j in early for i, j in valid_pairs),
                    pairs_allowing_topic_repeat=sum(i not in blocked and j not in blocked for i, j in all_pairs))
        cache[signature] = rows
        detail[section] = rows
    bounds = {k: [min(r[k] for r in detail.values()), max(r[k] for r in detail.values())]
              for k in next(iter(detail.values()))}
    pairs_unit = len(fixed) * len(dated)
    volunteer_pairs = len(volunteers) * len(dated)
    pre = sum(r["volunteer_predeadline"] for r in detail.values())
    valid = sum(r["volunteer_predeadline_no_overlap"] for r in detail.values())
    walk_valid = sum(r["volunteer_predeadline_walk_sensitivity"] for r in detail.values())
    return dict(section_event_pairs=pairs_unit,
                overlaps=sum(r["overlaps"] for r in detail.values()),
                sections_with_any_overlap=sum(r["overlaps"] > 0 for r in detail.values()),
                volunteer_slots=len(volunteers), section_volunteer_pairs=volunteer_pairs,
                end_after_class_starts=volunteer_pairs - pre,
                predeadline_with_overlap=pre - valid,
                predeadline_no_overlap=valid,
                predeadline_walk_sensitivity=walk_valid,
                early_slots=len(early), after_heading_slots=len(after_heading),
                fixed_nonoverlap_pairs=len(all_pairs), distinct_topic_fixed_pairs=len(pairs),
                ranges=bounds, section_screens=detail)


def build():
    x = load()
    sections, dated = build_groups(x)
    events, fixed = event_slots(x)
    timing = screen(x, dated, fixed)
    examples = dict(retreat=credit_route(x, (1, 14)), volunteer=credit_route(x, (1, 18, 7)),
                    associated=credit_route(x, (1, 13, 7), called_assignment=True),
                    conflict=credit_route(x, (14,), signature_conflict=True))
    return dict(sources=x, digest=FROZEN, sections=sections, events=events, timing=timing,
                admissions={k: classify(k) for k in ("first_year_degree", "degree_seeking_transfer",
                                                      "formal_cooperative_transfer",
                                                      "holy_cross_gateway_first_year", "unresolved")},
                conditional_examples=examples, status="reference_only", evidence_type="real_partial",
                available_seats=None, validated_assignments=None, holdout_eligible=False, **NONE)


def progress_rows():
    from .supplement import supplemental

    x = build()
    directory = supplemental()["teaching"]["directory_cards"]
    yield dict(school_id="nd.edu", term=x["sources"]["term"], scenario_id="public_moreau_constraints",
               run_id=x["sources"]["schema"], status="reference_only", evidence_type="real_partial",
               coverage=dict(printed_sections=x["sections"]["details"],
                             printed_meetings=x["sections"]["meetings"],
                             faculty_directory_cards=directory["faculty"],
                             peer_directory_cards=directory["peer_leaders"],
                             reported_faculty_and_staff=x["sources"]["section_faculty_staff_stated"],
                             listed_event_time_rows=x["events"]["listed_clocks"],
                             compared_section_event_pairs=x["timing"]["section_event_pairs"],
                             overlapping_section_event_pairs=x["timing"]["overlaps"],
                             fixed_event_slots=x["events"]["bounded_fixed"],
                             contested_section_labels=len(x["sections"]["disputed"])),
               blocker="no_individual_all_course_demand_section_limits_or_participant_allocations",
               artifact_path="university/provenance/notre_dame_moreau/README.md", **NONE)
