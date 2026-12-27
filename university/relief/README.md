# How many schedules can recover under a limit on edits?

[Read all 94 observations](FINDINGS.md) · [Check the original clock and plans](evidence.json) · [Compare the two populations](analysis.json)

This is a synthetic follow-up to the [published exercise](../confirmation/EXERCISE.md). Its [prior registration](../confirmation/frontier.json) fixes the 100 original people, 20 open sections, original lecture–lab links, past registrations and first-week teaching. All 21 registered incidents and the all-sites closure stay in the comparison. The previous results, including failures, remain unchanged. The extension does not establish a university acceptance result.

## Two ways to check the answer

[The planner](planner.py) enumerates every legal pair of remaining duties and every withdrawal, including an empty or partly open course. It checks the student's and instructor's transfer separately. The original cohorts are interchangeable only inside each fixed pair. The ten incumbents request the same three-credit course, share the same attendance history and can take only their own linked sections. Either both components can serve them all or no one can finish. A partly allocated cohort would be dominated at identical cost. An entrant cannot be assigned to a section already in progress.

The dynamic program processes one cohort at a time. Its state retains forbidden future options, reserve teaching minutes by date, total minutes, the distinct duty count, the number of edits and the number of entrants served. Different partial solutions can be combined only when all their remaining possibilities and resource use agree. In each state it maximizes previously intact students kept, injured people restored, then all people served. It next minimizes edits and unoccupied duties. Ties use course order followed by the lecture and lab option names, with withdrawal sorted first. Counts include all withdrawals, additions and reassignments.

[The separate upper bound](ceiling.py) enumerates subsets of cohorts to be served. It never picks a specific placement. Each forced hall or lab shift consumes one of two spare slots of the corresponding type. If transfer exceeds the 15-minute Monday gap, at least one component of a served pair must move. Even with no students, the instructor cannot stay on both original duties after such a delay. Every absent original instructor needs two replacements for a complete cohort. The shared reserve can hold at most three distinct sections. Relaxing other clashes can increase the ceiling. An audited schedule attaining it establishes a sharp bound for the stated objective.

The edit floor counts individually infeasible original duties. In a pair without another mandatory edit, a transfer violation adds one. For a chosen subset, retained unused original duties are unavoidable at this floor. Each new opening costs one more edit. An upper bound alone does not establish feasibility. Every positive count needs [an independently audited plan](outcomes.py), and unmatched objectives remain open.

## A separate late-start experiment

Only the six events with new requests receive this comparison. The original offering, lecture only, laboratory only and a linked pair with caps one through ten give 94 treatments across all events. The extra offerings are hypothetical. No room, staff member, hour or seat ceiling is added to the existing resource pools. Each new component must actually meet twice for 60 minutes after the cutoff. The reserve must cover four meetings to teach both new components. Tuesday and Wednesday must each use one of the spare room opportunities.

The original and capped optima and two conditional witnesses come from one search on each treatment, all within the same clock. The conditional witnesses require serving as many entrants as the offered pair allows. They measure the displacement such a requirement could cause and cannot replace the predeclared incumbent-first decision. With no entrants these conditional branches are inapplicable. No hard-valid capped plan is recorded when the edit ceiling is below the mandatory floor. All outcomes are development evidence.

## Reproduction

From the repository root with the development dependencies installed, use a fresh local output directory and archive filename.

~~~sh
python -m pytest -q university/relief/test_relief.py
python -m university.relief.experiment run --out output/replication/week-two
python -m university.relief.experiment archive --out output/replication/week-two --archive output/replication/week-two.json
python -m university.relief.experiment verify --archive output/replication/week-two.json --recalculate
python -m university.relief.experiment expand --archive output/replication/week-two.json --out output/replication/decoded
~~~

A start marker precedes each attempt. If interrupted, resume with the same run command. An incomplete marked trial remains unscored. The worker measures incident construction, plan generation, validation, bound checking and serialization with a shared 20-second clock. It also records the process high-water mark against 768 MiB, including earlier trials. Historical timings cannot be regenerated from different hardware. The separate verification command reconstructs the original population, incident, teaching history, affected set, candidate assignments and independent bounds. The optional recalculation compares the complete deterministic frontier by edit count.

The expanded folder includes the original input, the published timetable for rollback, the exact incident, the remaining-term data and delivered plans. The original plan becomes usable again only if the incident is withdrawn and the original input is restored. No command writes to a school's systems.
