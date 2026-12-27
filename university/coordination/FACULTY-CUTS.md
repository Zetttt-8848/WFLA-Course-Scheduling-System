# What if instructors had been assigned differently in advance?

**Synthetic bound on original resources.** This test lets the staff who remain available plan all remaining classes anew. It charges no past teaching, ignores rooms, relaxes team size to one teacher and ignores timing and enrollment competition. A deficit under those generous assumptions applies to every more restrictive timetable for the stated course offers.

The archived control is the earlier, independently checked dispatch. Its affected IDs remain fixed to prevent a denominator change. A different historic schedule could expose different individuals. The comparison does not predict that alternative exposure.

## Capacity and distinct students

Each selected class in a feasible schedule needs an authorized teacher. For a set of classes S, all their possible teachers have a combined upper limit C. If D = |S| − C is positive, **at least D of those classes must be closed**. The argument does not say which particular ones. The archived matching reaches the maximum number of assignments in this relaxation. It may be physically impossible. Zero deficit is therefore inconclusive.

Count uses distinct-class caps. Load additionally uses optimistic lower estimates of the contact minutes of each class for each candidate instructor. For each time window separately, the shortest demands that fit a teacher's limit give a safe upper bound on the number of possible classes.

| N | Shocks | Bound | Classes in cut | Teachers | At least closed | Min. missed incidences | Pair allowance | At least unserved | Overall upper | Actual K | Affected upper | Restored offline | By 20 s |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 800 | 1 | count | 0 | 0 | 0 | 0 | 0 | 0 | 800 | 800 | 150 | 150 | 150 |
| 800 | 1 | load | 0 | 0 | 0 | 0 | 0 | 0 | 800 | 800 | 150 | 150 | 150 |
| 800 | 2 | count | 16 | 7 | 2 | 200 | 50 | 150 | 650 | 650 | 150 | 150 | 150 |
| 800 | 2 | load | 16 | 7 | 2 | 200 | 50 | 150 | 650 | 650 | 150 | 150 | 150 |
| 4000 | 1 | count | 0 | 0 | 0 | 0 | 0 | 0 | 4000 | 4000 | 150 | 150 | 150 |
| 4000 | 1 | load | 0 | 0 | 0 | 0 | 0 | 0 | 4000 | 4000 | 150 | 150 | 150 |
| 4000 | 2 | count | 16 | 7 | 2 | 200 | 50 | 150 | 3850 | 3850 | 150 | 150 | 150 |
| 4000 | 2 | load | 16 | 7 | 2 | 200 | 50 | 150 | 3850 | 3850 | 150 | 150 | 150 |
| 10000 | 1 | count | 0 | 0 | 0 | 0 | 0 | 0 | 10000 | 10000 | 150 | 150 | 150 |
| 10000 | 1 | load | 0 | 0 | 0 | 0 | 0 | 0 | 10000 | 10000 | 150 | 150 | 150 |
| 10000 | 2 | count | 16 | 7 | 2 | 200 | 50 | 150 | 9850 | 9850 | 150 | 150 | 150 |
| 10000 | 2 | load | 16 | 7 | 2 | 200 | 50 | 150 | 9850 | 9850 | 150 | 150 | 150 |
| 50000 | 1 | count | 0 | 0 | 0 | 0 | 0 | 0 | 50000 | 50000 | 150 | 150 | 0 |
| 50000 | 1 | load | 0 | 0 | 0 | 0 | 0 | 0 | 50000 | 50000 | 150 | 150 | 0 |
| 50000 | 2 | count | 16 | 7 | 2 | 200 | 50 | 150 | 49850 | 49850 | 150 | 150 | 0 |
| 50000 | 2 | load | 16 | 7 | 2 | 200 | 50 | 150 | 49850 | 49850 | 150 | 150 | 0 |

The global estimate counts only classes unavoidable from mandatory requests or locks. To bound the number of distinct people missing a required class, sum the D smallest class counts and subtract the largest D choose 2 pair intersections. This conservative inclusion-exclusion estimate remains valid for people in three or more classes. The calculation also keeps the largest of the D smallest counts and a lower bound from the maximum overlap per person. The conditional estimate excludes from possible closures any class indispensable to a protected, intact student.

An observed complete schedule attaining an upper limit makes that count sharp. The matching alone supplies no such schedule. Timing credit is shown unchanged from [the original dispatch](ONLINE.md). A dash marks an unavailable estimate.

## Independent finite checks

Checked 16609 small capacity graphs by enumerating every potential assignment, plus 2629 membership and closure counts against exact minimum unions. The redundant-class example has a positive deficit even though everyone can attend. Either of two interchangeable offerings can stay open. In the team example a single representative teacher understates the true labor cost.

| Example | Trials | Valid | Raw maximum | Count upper | Load upper | At least closed by load | Full-service grids |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| redundant | 108 | 17 | 3 | 3 | 3 | 1 | 2 |
| alternative | 48 | 18 | 3 | 3 | 3 | 0 | 1 |
| term | 32 | 7 | 2 | 3 | 2 | 1 | 0 |
| daily | 32 | 7 | 2 | 3 | 2 | 1 | 0 |
| weekly | 32 | 7 | 2 | 3 | 2 | 1 | 0 |
| variable | 48 | 17 | 3 | 3 | 3 | 0 | 1 |
| withdrawal | 32 | 3 | 1 | 1 | 1 | 1 | 0 |
| finished | 32 | 15 | 3 | 3 | 3 | 0 | 1 |
| lock | 32 | 2 | 2 | 2 | 2 | 1 | 0 |
| team | 32 | 7 | 2 | 3 | 3 | 0 | 0 |
| duplicate | 256 | 1 | 0 | 0 | 0 | 2 | 0 |

## Private diagnostic

Use a local, authorized, original campus-1 document. The optional event file may name withdrawn teachers in an absent list, the effective ISO date in cutoff and a fixed set of student IDs in affected. When omitted the bound uses the full original term and has no separate affected group. Classes with an option that could finish before a given cutoff are conservatively omitted. No public record is created automatically.

The console prints aggregate bounds. A private record contains the class and instructor identifiers required to check the assignment and the cut. Keep it outside public files.

```sh
python -m university.coordination.faculty_cut_cli --input private/campus.json --event private/event.json --record private/cut.json
python -m university.coordination.faculty_cut_cli --input private/campus.json --event private/event.json --record private/cut.json --verify
```

[Protocol](faculty-cut-protocol.json) · [Certificates](faculty-cut-results.json)

```sh
python -m university.coordination.faculty_cut_study verify
python -m university.coordination.faculty_cut_study run --out tmp/dec27/coordination/new-cuts
python -m university.coordination.faculty_cut_study export --out tmp/dec27/coordination/new-cuts --archive tmp/dec27/coordination/cuts.json --table tmp/dec27/coordination/cuts.md
python -m university.coordination.faculty_cut_study verify --archive tmp/dec27/coordination/cuts.json --table tmp/dec27/coordination/cuts.md
```
