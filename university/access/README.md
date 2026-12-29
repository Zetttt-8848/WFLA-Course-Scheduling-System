# Filling remaining places without taking away a registration

Use this step after a valid joint timetable has been issued. It keeps each open or closed section, teacher, room, meeting date, quota and prior enrollment fixed. It can add a course with its required sections. Moving to a later lab or switching a previously approved course requires a separate repair. This is a local decision aid. Every result has `pass_95 = null`.

## Run the example

From the repository root with [development dependencies](../../requirements-dev.txt), use a new directory for each run.

~~~sh
python -m university.access demo --folder output/access/first
python -m university.access verify --folder output/access/first
python -m pytest -q university/access
~~~

In this **synthetic** example two course numbers share one 30-seat lecture and one required lab. Of five reserved lecture places, only two have eligible claimants. The second requested course is a 24-seat writing seminar. The initial allocation already includes 18 awards across 15 students. A lecture with a lab counts once. Each of the 34 people needs both courses.

| Student measure | Issued | After additions |
|---|---:|---:|
| All requirements met | 3 | 24 |
| Exactly one course | 12 | 3 |
| No course | 19 | 7 |
| Course awards including linked sections | 18 | 51 |

Twelve people receive a first course and 21 gain complete schedules. These counts can overlap. The seminar limits completions to 24. With that many completions only three more people can take the linked course, because 25 unrestricted lecture seats and two eligible reserved seats permit at most 27 registrants. The example reaches both bounds. Seven people still have nothing.

## Use authorized local data

Export the original [campus-1](../campus/README.md) document and its issued plan. Provide both originals for the strongest replay. Keep the resulting directory private. It contains both inputs, the membership list, individual assignments and detailed workload summaries. No school access is required for the demo.

~~~sh
python -m university.access extend --input input.json --prior plan.json --folder output/access/local-01
python -m university.access verify --input input.json --prior plan.json --folder output/access/local-01
~~~

The solver takes a single worker, seed 260901, a default 20-second elapsed budget and a 768 MiB process high-water limit. `--seconds` changes the elapsed budget for a separate local exercise. A 200,000-route limit bounds enumeration of returned routes. Elapsed time covers reading the in-memory reference, generating options, all solver stages, checking and producing the in-memory result. File access and the final re-read are separate. An overrun, an interrupted optimization and an optimal restricted search have distinct receipts. None is a formal trial.

- `index.json` contains canonical JSON digests. It detects changes and supplies no author signature. Keep original files independently.
- `input.json`, `prior.json` and `manifest.json` describe the frozen reference. Unresolved demand remains in the denominator. Only documented no-demand cases can leave it.
- `plan.json` contains every person's resulting registration. An empty assignment still has an entry.
- `report.json` compares people and overlapping groups before and after. `zero` counts people with no course, `one` counts exactly one even if sufficient, and `partial` counts nonempty incomplete assignments. Only complete assignments enter K. `zero_primary` is distinct from `zero`. Where no explicit ranking exists the campus protocol treats the first requested number of choices as primary. The report separately counts people affected by inference among alternatives.
- `receipt.json` records solver stages, bounds, memory and timing. Verification checks consistency, rebuilds the allocations and burden metrics from both schedules and compares the full output. It cannot establish historical runtime, independent provenance or global optimality of every possible timetable.

## What the optimizer protects

[The engine](engine.py) enumerates legal enrichments of a person's issued selections. Profiles can share one integer count only when their input attributes, previous enrollments, locks and affected status agree. Term histories use singletons. All profiles share one set of section capacities, external commitments, overlapping seat pools and protected places. A person with several eligibility labels can use only one seat in a section. Required components and atomic registrations move together.

By default no individual can incur additional adjacent high-intensity meetings, excess high-intensity meetings in a day, missed meal windows or long breaks across the term. Peak effort, total work, travel and other measures are reported separately. Receiving a first course may increase these. The fixed teaching calendar preserves the modeled teacher burden. Unmeasured headcount-dependent grading work can still change. The research API can compare this policy with `guard=False` on unchanged hard constraints. The CLI always uses all four protections.

Priorities apply in the following order. Each higher priority dominates all attainable changes below it.

1. Complete schedules, then completions in the preidentified affected group, graduating completions and required course units.
2. People with at least one course, then at least two, then at least one primary choice.
3. The lowest group completion fraction rounded down to basis points, then the number of groups with at least one completion and the number that meet the exact integer threshold. Campus, year, discipline, major, major by year and any directly affected group use the original membership. Overlap between groups never increases the population. These group criteria express a modeling choice and may leave several tied allocations.
4. Total course units, then primary awards.
5. Minimize the summed positive individual increases in the four guarded measures in the order above, then peak effort.

Each short block encodes integer scores in mixed radix. The next radix exceeds the full possible span of that score. Only proven optimal blocks are fixed before advancing. The [independent reader](review.py) audits the original and decoded plans separately, compares each exact issued set, recalculates the scores from person-level records and checks that the roster and teaching commitments agree. The reported fixed-grid optimum gives no bound on a timetable that allows new sections or exchanges.

A missing or invalid baseline cannot be repaired by this operation. For incident research `affected` must come from an independently reconstructed pre-event loss set. First access, new full schedules and restored schedules are different measures. This diagnostic cannot alter the original incident deadline or outcome.
