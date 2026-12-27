# Would a different initial timetable prevent the shortfall?

These are synthetic resource outages. Each alternative initial timetable must fully serve the original students and remain valid at the start of the event. Resources, cutoff and the people on the request ledger stay fixed. Every person unaffected by the outage keeps a complete registration. No approval, extra hours, extra classrooms or new staff are assumed.

## Necessary conditions across initial timetables

Let **U** count the union of people with any request or lock that could reach a class with one of the disrupted teachers or rooms after the cutoff. The calculation includes optional and alternative choices, aliases and unused positions. It ignores competing schedules. This makes U an upper bound on the number actually affected in any eligible timetable. The actual affected list remains fixed separately for each original receipt.

Let **L** be a floor on distinct people who must be incomplete after the outage. The [capacity cut](FACULTY-CUTS.md) gives two floors. Count uses the maximum number of classes each qualified teacher may take. Load also considers contact minutes, daily and weekly limits. The loss calculation subtracts potential overlaps across required classes.

For an initial enrollment of N complete people, let A of them be directly affected and let R of those recover. Protecting everyone else requires N − A + R complete people after the event. The cut allows at most N − L. Thus R ≤ A − L. For A > 0,

    R / A ≤ 1 − L / A ≤ 1 − L / U

A limit equal to 95% is inconclusive. A smaller upper limit rules out the recovery target under these assumptions. No rate applies at U = 0. If U < L, protection is itself impossible. The last column shows a necessary number of new losses among previously unaffected students if someone were to claim 95% recovery. Such losses are forbidden. The column gives no approval and no guarantee that even that trade could work.

| Students | Withdrawal pairs | Bound | U | L | Maximum overall | Protected rate ceiling | 95% excluded | Minimum forbidden losses for a 95% claim |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | --- | ---: |
| 800 | 1 | count | 300 | 0 | 800 | 300 / 300 | undetermined | 0 |
| 800 | 1 | load | 300 | 0 | 800 | 300 / 300 | undetermined | 0 |
| 800 | 2 | count | 600 | 150 | 650 | 450 / 600 | yes | 120 |
| 800 | 2 | load | 600 | 150 | 650 | 450 / 600 | yes | 120 |
| 4000 | 1 | count | 300 | 0 | 4000 | 300 / 300 | undetermined | 0 |
| 4000 | 1 | load | 300 | 0 | 4000 | 300 / 300 | undetermined | 0 |
| 4000 | 2 | count | 600 | 150 | 3850 | 450 / 600 | yes | 120 |
| 4000 | 2 | load | 600 | 150 | 3850 | 450 / 600 | yes | 120 |
| 10000 | 1 | count | 300 | 0 | 10000 | 300 / 300 | undetermined | 0 |
| 10000 | 1 | load | 300 | 0 | 10000 | 300 / 300 | undetermined | 0 |
| 10000 | 2 | count | 600 | 150 | 9850 | 450 / 600 | yes | 120 |
| 10000 | 2 | load | 600 | 150 | 9850 | 450 / 600 | yes | 120 |
| 50000 | 1 | count | 300 | 0 | 50000 | 300 / 300 | undetermined | 0 |
| 50000 | 1 | load | 300 | 0 | 50000 | 300 / 300 | undetermined | 0 |
| 50000 | 2 | count | 600 | 150 | 49850 | 450 / 600 | yes | 120 |
| 50000 | 2 | load | 600 | 150 | 49850 | 450 / 600 | yes | 120 |

## Original dispatch controls

Only this table uses the actual affected denominator of the archived timetable. The offline entry comes from the verified allocation. The 20-second column retains the original indexed service observation. A late witness never receives deadline credit. The ceiling column uses the load cut conditioned on the original affected count.

| N | Pairs | Original affected | Original K | Verified offline | By 20 seconds | Fixed ceiling |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 800 | 1 | 150 | 800 | 150 | 150 | 150 / 150 |
| 800 | 2 | 300 | 650 | 150 | 150 | 150 / 300 |
| 4000 | 1 | 150 | 4000 | 150 | 150 | 150 / 150 |
| 4000 | 2 | 300 | 3850 | 150 | 150 | 150 / 300 |
| 10000 | 1 | 150 | 10000 | 150 | 150 | 150 / 150 |
| 10000 | 2 | 300 | 9850 | 150 | 150 | 150 / 300 |
| 50000 | 1 | 150 | 50000 | 150 | 0 | 150 / 150 |
| 50000 | 2 | 300 | 49850 | 150 | 0 | 150 / 300 |

## Independent finite checks

Each micro system enumerates every candidate initial schedule. Every valid full schedule is tested with its own physical dispatch and every continuation. The unprotected and intact columns count valid continuations across those initial schedules. A nonzero count in the first does not imply a protective response.

| Case | Initial trials | Full valid | Continuation trials | Valid | Intact |
| --- | ---: | ---: | ---: | ---: | ---: |
| absence | 32 | 1 | 32 | 3 | 1 |
| mixed | 48 | 2 | 96 | 2 | 2 |
| co_taught | 32 | 1 | 32 | 3 | 1 |
| room | 48 | 2 | 96 | 30 | 6 |
| unrelated | 32 | 1 | 32 | 15 | 1 |
| alternative | 48 | 2 | 96 | 8 | 2 |
| alias | 32 | 1 | 32 | 3 | 1 |
| optional | 64 | 1 | 64 | 3 | 3 |
| exchangeable | 48 | 2 | 96 | 30 | 6 |
| sacrifice | 48 | 1 | 48 | 4 | 0 |
| finished | 32 | 1 | 32 | 12 | 1 |
| shared_room | 32 | 1 | 32 | 1 | 1 |

The exclusion applies only to the listed outages, authorities and fully served initial population. An incomplete starting allocation, a demand surge or another event type requires its own analysis. No result establishes acceptance at a real institution.

[Registration](advance-protocol.json) · [Results](advance-results.json) · [Original service](ONLINE.md) · [Teaching bounds](DUTIES.md)

```sh
python -m university.coordination.advance_study verify
python -m university.coordination.advance_study run --out tmp/dec27/coordination/new-advance
python -m university.coordination.advance_study export --out tmp/dec27/coordination/new-advance --archive tmp/dec27/coordination/advance.json --table tmp/dec27/coordination/advance.md
python -m university.coordination.advance_study verify --archive tmp/dec27/coordination/advance.json --table tmp/dec27/coordination/advance.md
```
