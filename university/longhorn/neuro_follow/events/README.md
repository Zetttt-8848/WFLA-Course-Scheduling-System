# When an Austin signature course needs extra attendance

This prospective [development protocol](protocol.json) follows the [long-gap experiment](../RESULTS.md). It targets one 17-credit fall sample from the Neuroscience and Computer Science advising path. It asks how much of the original service can survive a stricter interpretation of teaching calendars, events and exams. **Every arm is a simulation.** Actual registration requests, seats, event admissions, accommodations and staff assignments remain unverified. Full-campus acceptance stays unknown.

In this study **P95 identifies an evidence source** about a [lecture series](../../../policies/AUSTIN_EVENTS.md). It says nothing about the 95th percentile or the project's separate 95% target. The registry field `student_load_p95` describes the nearest-rank 95th percentile of complete students' busiest classroom day in minutes. An empty group has no percentile.

## Who stays in the study

Use all 24 previous combinations of four evidence editions, two lab rotations and 0, 10 or 15 extra transfer minutes. Keep all nine combinations of N = 12, 48, 120 and the original uniform net quota q = 1, 8, 16 within each. Every stage includes all 12,960 repeated applicant positions. Of these, 4,248 held a complete assignment under v1b `all`. The other 8,712 still require all six original slots. These counts are repeated simulations on overlapping scenarios. They do not measure the number of people at UT Austin.

Keep every class, teacher and room period fixed. Any use of a registration consumes the same modeled quota as before. A student who loses a route remains in N. An originally unserved student assigned later counts as first service. A newly exposed incumbent who receives another complete path counts as recovered. Nobody else can lose a complete assignment. The row field `newly_unserved` counts losses **among previously unaffected incumbents**. The field `unresolved` counts affected people still waiting. Their sum is total lost service versus the old plan. The difference between the reported K and the old K equals first service minus that sum.

## Conservative screen and protected repair

* Keep the original P82–P93 admission checks. Hold numbers with explicit [P92 unresolved exam periods](../../../policies/austin_finals.py), P95 attendance or review obligations, [P97 calendar variations](../../../policies/AUSTIN_UGS_DATES.md) or [P98 exceptions](../../../policies/AUSTIN_EXCEPTIONS.md). Require each [P99 biology exam](../../../policies/AUSTIN_BIO_FLEX.md) at the registered home time. No discretionary move to another biology section is assumed.
* Grant zero **new** event admissions in the allocation model. The publicly known venue size does not establish a particular class's allocation. Actual event capacity remains unknown. Conservatively holding a number means more evidence is needed to use it in this exercise. Other unpublished examinations, accommodations, staff and external occupancy claims remain unresolved.
* Keep the original individual v1b `all` ceilings on long gaps, missed lunches, longest continuous stretch, minutes outside 09:00–17:00, building changes, class days, peak minutes and adjacent long meetings. Compare to the same individuals in v1 `first` separately. Protecting both baselines requires all sixteen inequalities. Classroom time alone cannot measure academic difficulty or wellbeing.

| Stage | Assignment rule |
| --- | --- |
| freeze | Hold affected routes. Keep all unaffected placements exactly. |
| ugs | Keep unaffected placements and the first five slots of each affected route. Try another admissible UGS option. |
| reselect | Consider all six original selection sets. Retain every unaffected completion and every applicable workload ceiling. |
| residual | Lock the reselected incumbent plan. Try original waiters in ordinal order on remaining disjoint routes with the same 270-minute peak and zero close long pairs. |

Keep incumbent blocks indivisible. Test all block orders and injective principal lecture mappings, locking concrete registration and room claims after each choice. Retain the previously verified proposal if no better one emerges. First maximize the number recovered. Among ties maximize the number protected against both baselines. Then minimize, in order, unrelated movement, switched registrations, excess long gaps over `first` and total long gaps. A locally preferred block may rule out useful later combinations. No global optimality follows from this search.

## Independent bounds

For each incumbent and protection standard, form the set of shared C S 312 lecture pools admitting any suitable single-person path. For each pool subset S, at most q times its size can be assigned from people whose entire support lies inside S. This includes empty support. Subtract the largest nonnegative deficit from incumbent demand to obtain an upper bound. To bound restoration, also subtract every unaffected person whose completion is guaranteed. Compare against an independently checked feasible construction. A gap between the two stays unresolved.

The first enumeration groups registration alternatives by classes, dates, buildings, principal pool and final. The second derives daily spans from the original calendar expansion, traverses the six subjects in another order and rebuilds exact workload histograms. Both single-person counts and support masks must agree. The upper bound ignores all inter-person resource conflicts outside CS. The separate P82–P93 bound removes later restrictions while keeping the earlier clocks. It can test how much could be gained even with unresolved duties ignored on those clocks. It cannot bound schedules that replace teaching periods or redefine attendance.

## Separate event sensitivity

Keep each old v1b `all` path fixed. For mandatory P95 cases only, test the four shared Hogg Memorial Auditorium (HMA) occurrences on September 29 and 30. Hold the first C S 312 exam even for a print-only identifier. Block adjacent and overlapping duties and apply the extra transfer allowance. Remove only a documented displaced student meeting. The room and teaching reservations remain held. Unresolved weekend cases retain no usable option in this exercise.

For each cohort, obtain a necessary supply bound by inspecting all 16 subsets of the four windows. Check a separate augmenting-path assignment at zero, the predecessor and the least common hypothetical quota for all applicants with some clock choice. Leave the full threshold blank if there is no demand or any applicant has no window. Also re-evaluate the eight personal guarantees for the proposed event. An evening attendance can add at least 60 minutes outside the daytime window even when the clock is clear. No sensitivity result changes a service record.

## Replication

Use one worker and one deterministic attempt with seed 291291. Preparation is limited to 180 seconds per panel. Ticket analysis, all four stages and placement checks share 60 seconds per cohort. The second independent enumeration is timed separately. Host high-water memory may reach 1,024 MiB. The first clock engine has an earlier 90% guard. Completed checkpoints can resume. A failed or interrupted panel keeps its marker and cannot be retried. An incomplete archive fails collection. A late result cannot qualify for even a conditional threshold.

Run the portable tests without any source projection.

~~~sh
python -m pytest -q university/longhorn/neuro_follow/events
~~~

For a new local replication set `WFLA_AUSTIN_PRINT`, `WFLA_AUSTIN_NOTES` and `WFLA_AUSTIN_HB` to the same authorized P82, P83 and P87 projections as in [v1b](../README.md). The checks pin all three hashes and the predecessor archives. Use a fresh private output folder. Set numerical library worker counts to one before launch.

~~~sh
python -m university.longhorn.neuro_follow.events run --folder output/local-texas/event-checkpoints --revision <full-code-commit>
python -m university.longhorn.neuro_follow.events collect --folder output/local-texas/event-checkpoints --archive output/local-texas/events.json
python -m university.longhorn.neuro_follow.events check --archive output/local-texas/events.json
python -m university.longhorn.neuro_follow.events verify --archive output/local-texas/events.json
~~~

The portable check reconstructs ordinals, overlap and capacity claims, affected identities, movement, personal protections, ticket matrices and cuts. The local verification also recreates every dated path and both clock enumerations from the pinned projections without the optimizer. The public archive contains anonymous route classes, group counts and timing records. Actual faculty welfare, real available places and course registration rights remain unknown.
